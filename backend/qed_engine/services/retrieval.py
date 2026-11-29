"""
模块职责：共享可信术语定义检索（固定来源、有界 HTTPS、证据聚合与进程内缓存）。
设计关联（DesignRef）：docs/architecture/api-contracts.md
实现状态：Current
关联测试：tests/test_retrieval.py
"""

from __future__ import annotations

import asyncio
import hashlib
import ipaddress
import json
import socket
import ssl
from collections import OrderedDict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from html.parser import HTMLParser
from time import monotonic
from typing import Literal
from urllib.parse import quote, urlencode, urlsplit

import anyio
import httpcore
from httpcore._backends.anyio import AnyIOStream
from pydantic import BaseModel, ConfigDict, Field, field_validator

SOURCE_POLICY_VERSION = "w1-2026-11-25"
MAX_BODY_BYTES = 1024 * 1024
STANFORD_URL = "https://plato.stanford.edu/entries/turing-machine/"
STANFORD_ALIASES = {"图灵机", "turing machine", "turing machines"}


class DefinitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    terms: list[str] = Field(min_length=1, max_length=8)
    domain: str = Field(default="", max_length=120)
    language: Literal["zh", "en"] = "zh"
    limit: int = Field(default=1, ge=1, le=3)

    @field_validator("terms")
    @classmethod
    def clean_terms(cls, value: list[str]) -> list[str]:
        terms = [term.strip() for term in value]
        if any(not term or len(term) > 120 for term in terms):
            raise ValueError("terms 每项必须为非空字符串且不超过 120 字符")
        return terms

    @field_validator("domain")
    @classmethod
    def clean_domain(cls, value: str) -> str:
        return value.strip()


class DefinitionEvidence(BaseModel):
    source_id: str
    title: str
    url: str
    institution: str
    source_type: str
    excerpt: str
    locator: str
    language: str
    fetched_at: str
    revision: str
    content_sha256: str
    license: str
    matched_term: str


class DefinitionResult(BaseModel):
    term: str
    status: Literal["ok", "partial", "no_evidence", "unavailable"]
    evidence: list[DefinitionEvidence]
    reasons: list[str]
    cache_hit: bool = False


class RetrievalResponse(BaseModel):
    status: Literal["ok", "partial", "no_evidence", "unavailable"]
    results: list[DefinitionResult]
    elapsed_ms: int
    cache_hit: bool


@dataclass(frozen=True)
class SourceJob:
    source_id: str
    term: str
    language: str
    url: str
    parser: str


@dataclass(frozen=True)
class FetchResult:
    status_code: int
    body: bytes


class FetchError(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class SourceParseError(Exception):
    def __init__(self, reason: str, *, unavailable: bool = False):
        super().__init__(reason)
        self.reason = reason
        self.unavailable = unavailable


def _excerpt_hash(excerpt: str) -> str:
    return hashlib.sha256(excerpt.encode("utf-8")).hexdigest()


def _evidence(
    *,
    source_id: str,
    title: str,
    url: str,
    institution: str,
    source_type: str,
    excerpt: str,
    locator: str,
    language: str,
    fetched_at: str,
    revision: str,
    matched_term: str,
) -> DefinitionEvidence:
    return DefinitionEvidence(
        source_id=source_id,
        title=title,
        url=url,
        institution=institution,
        source_type=source_type,
        excerpt=excerpt,
        locator=locator,
        language=language,
        fetched_at=fetched_at,
        revision=revision,
        content_sha256=_excerpt_hash(excerpt),
        license="unknown",
        matched_term=matched_term,
    )


def _wikipedia_url(term: str, language: str) -> str:
    query = urlencode(
        {
            "action": "query",
            "format": "json",
            "formatversion": "2",
            "redirects": "1",
            "prop": "extracts|info|pageprops|revisions",
            "inprop": "url",
            "rvprop": "ids|timestamp",
            "rvlimit": "1",
            "exintro": "1",
            "explaintext": "1",
            "titles": term,
        }
    )
    return f"https://{language}.wikipedia.org/w/api.php?{query}"


def _parse_wikipedia(job: SourceJob, body: bytes, fetched_at: str) -> DefinitionEvidence:
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SourceParseError("invalid_json", unavailable=True) from exc
    if not isinstance(payload, dict):
        raise SourceParseError("invalid_response", unavailable=True)
    if "error" in payload:
        raise SourceParseError("api_error", unavailable=True)
    pages = payload.get("query", {}).get("pages") if isinstance(payload.get("query"), dict) else None
    if not isinstance(pages, list) or not pages or not isinstance(pages[0], dict):
        raise SourceParseError("invalid_response", unavailable=True)
    page = pages[0]
    if page.get("missing") is True:
        raise SourceParseError("missing_page")
    if "disambiguation" in (page.get("pageprops") or {}):
        raise SourceParseError("disambiguation")
    title = page.get("title")
    excerpt = page.get("extract")
    if not isinstance(title, str) or not title.strip():
        raise SourceParseError("invalid_response", unavailable=True)
    if not isinstance(excerpt, str) or not excerpt.strip():
        raise SourceParseError("empty_extract")
    revisions = page.get("revisions")
    revision = "unknown"
    if isinstance(revisions, list) and revisions and isinstance(revisions[0], dict):
        revision = str(revisions[0].get("revid", "unknown"))
    canonical = page.get("fullurl")
    if not isinstance(canonical, str) or not canonical:
        canonical = f"https://{job.language}.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}"
    return _evidence(
        source_id=job.source_id,
        title=title.strip(),
        url=canonical,
        institution="Wikimedia Foundation",
        source_type="encyclopedia",
        excerpt=excerpt.strip(),
        locator="#Introduction",
        language=job.language,
        fetched_at=fetched_at,
        revision=revision,
        matched_term=job.term,
    )


class _StanfordParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.in_title = False
        self.revision = "unknown"
        self.article_depth = 0
        self.blocked_depth = 0
        self.paragraph_depth = 0
        self.paragraph_parts: list[str] = []
        self.first_paragraph = ""
        self.has_article = False

    def handle_starttag(self, tag: str, attrs) -> None:
        attributes = dict(attrs)
        if tag == "title":
            self.in_title = True
        if tag == "meta" and attributes.get("name", "").casefold() in {
            "citation_revision",
            "citation_date",
            "dc.date",
            "revision",
        }:
            self.revision = attributes.get("content") or "unknown"
        if tag in {"script", "style", "nav"}:
            self.blocked_depth += 1
        if tag == "div" and attributes.get("id") in {"article", "main-content"}:
            if not self.has_article:
                self.article_depth = 1
                self.has_article = True
            else:
                self.article_depth += 1
        elif self.has_article:
            self.article_depth += 1
        if tag == "p" and self.has_article and not self.blocked_depth and not self.first_paragraph:
            self.paragraph_depth = 1
            self.paragraph_parts = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        if tag in {"script", "style", "nav"} and self.blocked_depth:
            self.blocked_depth -= 1
        if tag == "p" and self.paragraph_depth:
            self.first_paragraph = " ".join("".join(self.paragraph_parts).split())
            self.paragraph_depth = 0
            self.paragraph_parts = []
        if self.has_article:
            self.article_depth = max(0, self.article_depth - 1)

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.paragraph_depth:
            self.paragraph_parts.append(data)


def _parse_stanford(job: SourceJob, body: bytes, fetched_at: str) -> DefinitionEvidence:
    try:
        html = body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceParseError("invalid_html", unavailable=True) from exc
    parser = _StanfordParser()
    parser.feed(html)
    title = " ".join("".join(parser.title_parts).split())
    excerpt = parser.first_paragraph
    if not excerpt:
        raise SourceParseError("empty_extract")
    return _evidence(
        source_id=job.source_id,
        title=title or "Turing Machine",
        url=STANFORD_URL,
        institution="Stanford University",
        source_type="academic_encyclopedia",
        excerpt=excerpt,
        locator="#article",
        language="en",
        fetched_at=fetched_at,
        revision=parser.revision,
        matched_term=job.term,
    )


def _parse_source(job: SourceJob, body: bytes, fetched_at: str) -> DefinitionEvidence:
    if job.parser == "wikipedia":
        return _parse_wikipedia(job, body, fetched_at)
    if job.parser == "stanford":
        return _parse_stanford(job, body, fetched_at)
    raise SourceParseError("unsupported_source", unavailable=True)


async def _resolve_host(host: str) -> tuple[str, ...]:
    loop = asyncio.get_running_loop()
    records = await loop.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    return tuple(dict.fromkeys(record[4][0] for record in records))


class _PinnedNetworkBackend(httpcore.AsyncNetworkBackend):
    def __init__(
        self,
        *,
        resolver: Callable[[str], Awaitable[tuple[str, ...]]],
        connector: Callable[[str, int], Awaitable[anyio.abc.ByteStream]],
    ):
        self._resolver = resolver
        self._connector = connector

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options=None,
    ) -> httpcore.AsyncNetworkStream:
        try:
            addresses = await self._resolver(host)
        except (OSError, ValueError) as exc:
            raise FetchError("dns_failed") from exc
        if not addresses:
            raise FetchError("dns_failed")
        for value in addresses:
            try:
                if "%" in value:
                    raise ValueError
                address = ipaddress.ip_address(value)
            except ValueError as exc:
                raise FetchError("unsafe_address") from exc
            if not address.is_global:
                raise FetchError("unsafe_address")
        stream = await self._connector(addresses[0], port)
        return AnyIOStream(stream)


def _response_header(headers: list[tuple[bytes, bytes]], name: str, default: str | None = None) -> str | None:
    expected = name.casefold().encode("ascii")
    for key, value in headers:
        if key.lower() == expected:
            return value.decode("latin-1")
    return default


class SecureHttpsFetcher:
    def __init__(
        self,
        *,
        resolver: Callable[[str], Awaitable[tuple[str, ...]]] | None = None,
        connector: Callable[[str, int], Awaitable[anyio.abc.ByteStream]] | None = None,
        ssl_context: ssl.SSLContext | None = None,
        request: Callable[..., Awaitable[httpcore.Response]] | None = None,
    ):
        self._pool: httpcore.AsyncConnectionPool | None = None
        if request is None:
            backend = _PinnedNetworkBackend(
                resolver=resolver or _resolve_host,
                connector=connector or anyio.connect_tcp,
            )
            self._pool = httpcore.AsyncConnectionPool(
                ssl_context=ssl_context or ssl.create_default_context(),
                network_backend=backend,
                max_connections=2,
                retries=0,
            )
        self._request = request

    async def aclose(self) -> None:
        if self._pool is not None:
            await self._pool.aclose()

    async def fetch(self, job: SourceJob, *, timeout: float) -> FetchResult:
        try:
            parsed = urlsplit(job.url)
            port = parsed.port
        except ValueError as exc:
            raise FetchError("invalid_url") from exc
        expected_host = f"{job.language}.wikipedia.org" if job.parser == "wikipedia" else "plato.stanford.edu"
        expected_path = "/w/api.php" if job.parser == "wikipedia" else "/entries/turing-machine/"
        if (
            parsed.scheme != "https"
            or port not in (None, 443)
            or parsed.hostname != expected_host
            or parsed.path != expected_path
            or parsed.username is not None
            or parsed.password is not None
            or parsed.fragment
            or timeout <= 0
        ):
            raise FetchError("invalid_url")
        try:
            async with asyncio.timeout(timeout):
                headers = [
                    (b"Host", parsed.netloc.encode("ascii")),
                    (b"User-Agent", b"QED-Engine/0.1 shared-definition-retrieval"),
                    (b"Accept", b"application/json" if job.parser == "wikipedia" else b"text/html"),
                    (b"Accept-Encoding", b"identity"),
                    (b"Connection", b"close"),
                ]
                extensions = {"timeout": {"connect": timeout, "read": timeout, "write": timeout, "pool": timeout}}
                if self._request is None:
                    assert self._pool is not None
                    response = await self._pool.handle_async_request(
                        httpcore.Request("GET", job.url, headers=headers, extensions=extensions)
                    )
                else:
                    response = await self._request("GET", job.url, headers=headers, content=None, extensions=extensions)
                try:
                    if response.status != 200:
                        return FetchResult(response.status, b"")
                    encoding = (_response_header(response.headers, "Content-Encoding") or "identity").casefold()
                    if encoding != "identity":
                        raise FetchError("compression_rejected")
                    length = _response_header(response.headers, "Content-Length")
                    if length is not None and int(length) > MAX_BODY_BYTES:
                        raise FetchError("response_too_large")
                    chunks: list[bytes] = []
                    size = 0
                    async for chunk in response.aiter_stream():
                        size += len(chunk)
                        if size > MAX_BODY_BYTES:
                            raise FetchError("response_too_large")
                        chunks.append(chunk)
                    return FetchResult(response.status, b"".join(chunks))
                finally:
                    await response.aclose()
        except TimeoutError as exc:
            raise FetchError("deadline_exceeded") from exc
        except FetchError:
            raise
        except (httpcore.NetworkError, httpcore.ProtocolError, httpcore.TimeoutException, OSError, ValueError) as exc:
            raise FetchError("transport_failed") from exc


def _domain_matches_stanford(domain: str, language: str) -> bool:
    value = domain.strip().casefold()
    if not value:
        return True
    if language == "zh":
        return any(token in value for token in ("计算机", "理论计算机", "数学"))
    return any(token in value for token in ("computer science", "theoretical computer", "mathematics", "math"))


def _jobs_for(term: str, domain: str, language: str) -> list[SourceJob]:
    jobs = [
        SourceJob(
            source_id=f"wikipedia-{language}",
            term=term,
            language=language,
            url=_wikipedia_url(term, language),
            parser="wikipedia",
        )
    ]
    if term.casefold() in STANFORD_ALIASES and _domain_matches_stanford(domain, language):
        jobs.append(
            SourceJob(
                source_id="stanford-turing-machine",
                term=term,
                language="en",
                url=STANFORD_URL,
                parser="stanford",
            )
        )
    return jobs


def _result_status(
    evidence: list[DefinitionEvidence], failed: bool
) -> Literal[
    "ok",
    "partial",
    "no_evidence",
    "unavailable",
]:
    if evidence:
        return "partial" if failed else "ok"
    return "unavailable" if failed else "no_evidence"


@dataclass(frozen=True)
class _CacheEntry:
    result: DefinitionResult
    stored_at: float


class RetrievalService:
    def __init__(
        self,
        fetcher: SecureHttpsFetcher,
        *,
        clock: Callable[[], float] | None = None,
        wall_clock: Callable[[], datetime] | None = None,
        cache_size: int = 1000,
        positive_ttl: float = 24 * 60 * 60,
        negative_ttl: float = 5 * 60,
        deadline_seconds: float = 10.0,
        max_attempts: int = 8,
        max_concurrency: int = 2,
        max_excerpt_chars: int = 1200,
        max_batch_chars: int = 16000,
    ):
        self._fetcher = fetcher
        self._clock = clock or monotonic
        self._wall_clock = wall_clock or (lambda: datetime.now(UTC))
        self._cache_size = cache_size
        self._positive_ttl = positive_ttl
        self._negative_ttl = negative_ttl
        self._deadline_seconds = deadline_seconds
        self._max_attempts = max_attempts
        self._max_concurrency = max_concurrency
        self._max_excerpt_chars = max_excerpt_chars
        self._max_batch_chars = max_batch_chars
        self._cache: OrderedDict[tuple, _CacheEntry] = OrderedDict()

    def _timestamp(self) -> str:
        value = self._wall_clock()
        if value.tzinfo is None:
            value = value.replace(tzinfo=UTC)
        return value.astimezone(UTC).isoformat().replace("+00:00", "Z")

    def _cache_key(self, term: str, request: DefinitionRequest) -> tuple:
        return (
            " ".join(term.split()).casefold(),
            " ".join(request.domain.split()).casefold(),
            request.language,
            request.limit,
            SOURCE_POLICY_VERSION,
        )

    def _cache_get(self, key: tuple, term: str) -> DefinitionResult | None:
        entry = self._cache.get(key)
        if entry is None:
            return None
        ttl = self._positive_ttl if entry.result.evidence else self._negative_ttl
        if self._clock() - entry.stored_at >= ttl:
            del self._cache[key]
            return None
        self._cache.move_to_end(key)
        return entry.result.model_copy(update={"term": term, "cache_hit": True}, deep=True)

    def _cache_put(self, key: tuple, result: DefinitionResult) -> None:
        if self._cache_size <= 0:
            return
        self._cache[key] = _CacheEntry(result.model_copy(deep=True), self._clock())
        self._cache.move_to_end(key)
        while len(self._cache) > self._cache_size:
            self._cache.popitem(last=False)

    async def _fetch_one(self, job: SourceJob, deadline: float) -> tuple[DefinitionEvidence | None, str | None, bool]:
        try:
            timeout = max(0.001, deadline - self._clock())
            raw = await self._fetcher.fetch(job, timeout=timeout)
            if len(raw.body) > MAX_BODY_BYTES:
                return None, f"{job.source_id}:response_too_large", True
            if raw.status_code != 200:
                return None, f"{job.source_id}:http_{raw.status_code}", True
            evidence = _parse_source(job, raw.body, self._timestamp())
            evidence.excerpt = evidence.excerpt[: self._max_excerpt_chars]
            evidence.content_sha256 = _excerpt_hash(evidence.excerpt)
            return evidence, None, False
        except FetchError as exc:
            return None, f"{job.source_id}:{exc.reason}", True
        except SourceParseError as exc:
            return None, f"{job.source_id}:{exc.reason}", exc.unavailable

    async def _fetch_jobs(
        self,
        jobs: list[SourceJob],
        *,
        deadline: float,
        attempts_left: int,
    ) -> tuple[list[DefinitionEvidence], list[str], bool, int]:
        selected = jobs[:attempts_left]
        reasons = [f"{jobs[len(selected)].source_id}:attempt_budget_exhausted"] if len(selected) < len(jobs) else []
        failed = bool(reasons)
        if not selected:
            return [], reasons, failed, 0
        semaphore = asyncio.Semaphore(self._max_concurrency)

        async def run(job: SourceJob):
            async with semaphore:
                return await self._fetch_one(job, deadline)

        tasks = [asyncio.create_task(run(job)) for job in selected]
        done, pending = await asyncio.wait(tasks, timeout=max(0.0, deadline - self._clock()))
        for task in pending:
            task.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)
        evidence: list[DefinitionEvidence] = []
        for job, task in zip(selected, tasks, strict=True):
            if task not in done:
                reasons.append(f"{job.source_id}:deadline_exceeded")
                failed = True
                continue
            item, reason, item_failed = task.result()
            if reason:
                reasons.append(reason)
            failed = failed or item_failed
            if item is not None:
                evidence.append(item)
        return evidence, reasons, failed, len(selected)

    async def _retrieve_term(
        self,
        term: str,
        request: DefinitionRequest,
        *,
        deadline: float,
        attempts_left: int,
    ) -> tuple[DefinitionResult, int]:
        jobs = _jobs_for(term, request.domain, request.language)
        evidence, reasons, failed, used = await self._fetch_jobs(
            jobs,
            deadline=deadline,
            attempts_left=attempts_left,
        )
        evidence = evidence[: request.limit]
        return DefinitionResult(
            term=term,
            status=_result_status(evidence, failed),
            evidence=evidence,
            reasons=reasons,
        ), used

    def _apply_batch_budget(self, results: list[DefinitionResult]) -> list[DefinitionResult]:
        remaining = self._max_batch_chars
        trimmed: list[DefinitionResult] = []
        for result in results:
            item = result.model_copy(deep=True)
            kept = []
            removed = False
            for evidence in item.evidence:
                if remaining <= 0:
                    removed = True
                    continue
                excerpt = evidence.excerpt[:remaining]
                if not excerpt:
                    removed = True
                    continue
                evidence.excerpt = excerpt
                evidence.content_sha256 = _excerpt_hash(excerpt)
                remaining -= len(excerpt)
                kept.append(evidence)
            if removed:
                item.reasons.append("batch_excerpt_budget_exhausted")
                item.status = "partial" if kept else "unavailable"
            item.evidence = kept
            trimmed.append(item)
        return trimmed

    async def retrieve(self, request: DefinitionRequest) -> RetrievalResponse:
        started = self._clock()
        deadline = started + self._deadline_seconds
        attempts_left = self._max_attempts
        results: list[DefinitionResult] = []
        for term in request.terms:
            key = self._cache_key(term, request)
            cached = self._cache_get(key, term)
            if cached is not None:
                results.append(cached)
                continue
            result, used = await self._retrieve_term(
                term,
                request,
                deadline=deadline,
                attempts_left=attempts_left,
            )
            attempts_left -= used
            self._cache_put(key, result)
            results.append(result)
        results = self._apply_batch_budget(results)
        has_evidence = any(item.evidence for item in results)
        if has_evidence:
            status = "ok" if all(item.status == "ok" for item in results) else "partial"
        else:
            status = "unavailable" if any(item.status == "unavailable" for item in results) else "no_evidence"
        return RetrievalResponse(
            status=status,
            results=results,
            elapsed_ms=max(0, round((self._clock() - started) * 1000)),
            cache_hit=all(item.cache_hit for item in results),
        )
