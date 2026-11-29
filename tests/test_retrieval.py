"""
模块职责：共享定义检索契约测试：请求边界、来源证据、降级/缓存/预算与安全 HTTPS 传输。
设计关联（DesignRef）：docs/architecture/api-contracts.md
实现状态：Current
被测代码：backend/qed_engine/services/retrieval.py、backend/qed_engine/api/retrieval.py
"""

import asyncio
import hashlib
import json
from time import monotonic

import httpcore
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from qed_engine.api.retrieval import create_retrieval_router
from qed_engine.services.retrieval import (
    DefinitionRequest,
    FetchError,
    FetchResult,
    RetrievalService,
    SecureHttpsFetcher,
    SourceJob,
    _PinnedNetworkBackend,
)


def _wiki_body(
    title: str = "Turing machine",
    extract: str = "A Turing machine is a mathematical model of computation.",
    *,
    revid: int = 123,
    lang: str = "en",
    missing: bool = False,
    disambiguation: bool = False,
) -> bytes:
    page = {
        "pageid": 42,
        "title": title,
        "fullurl": f"https://{lang}.wikipedia.org/wiki/{title.replace(' ', '_')}",
        "extract": extract,
        "revisions": [{"revid": revid, "timestamp": "2026-11-01T00:00:00Z"}],
    }
    if missing:
        page = {"title": title, "missing": True}
    if disambiguation:
        page["pageprops"] = {"disambiguation": ""}
    return json.dumps({"query": {"pages": [page]}}).encode()


class _FakeFetcher:
    def __init__(self, responder):
        self.responder = responder
        self.calls = []

    async def fetch(self, job: SourceJob, *, timeout: float) -> FetchResult:
        self.calls.append((job, timeout))
        value = self.responder(job)
        if isinstance(value, Exception):
            raise value
        return value


def _run(coro):
    return asyncio.run(coro)


def test_wikipedia_evidence_has_canonical_source_and_excerpt_hash() -> None:
    fetcher = _FakeFetcher(lambda job: FetchResult(200, _wiki_body()))
    result = _run(RetrievalService(fetcher).retrieve(DefinitionRequest(terms=["Turing machine"], language="en")))

    assert result.status == "ok"
    assert result.cache_hit is False
    item = result.results[0]
    assert item.status == "ok"
    evidence = item.evidence[0]
    assert evidence.source_id == "wikipedia-en"
    assert evidence.url == "https://en.wikipedia.org/wiki/Turing_machine"
    assert evidence.revision == "123"
    assert evidence.language == "en"
    assert evidence.content_sha256 == hashlib.sha256(evidence.excerpt.encode()).hexdigest()
    assert evidence.matched_term == "Turing machine"


@pytest.mark.parametrize(
    ("body", "reason", "expected"),
    [
        (json.dumps({"error": {"code": "badtitle"}}).encode(), "api_error", "unavailable"),
        (json.dumps({"query": {"pages": [{"title": "X", "missing": True}]}}).encode(), "missing_page", "no_evidence"),
        (_wiki_body(disambiguation=True), "disambiguation", "no_evidence"),
        (_wiki_body(extract="  "), "empty_extract", "no_evidence"),
        (b"not-json", "invalid_json", "unavailable"),
    ],
)
def test_wikipedia_missing_or_unusable_pages_return_explicit_status(body: bytes, reason: str, expected: str) -> None:
    fetcher = _FakeFetcher(lambda job: FetchResult(200, body))
    result = _run(RetrievalService(fetcher).retrieve(DefinitionRequest(terms=["Unknown"])))

    assert result.status == expected
    assert result.results[0].evidence == []
    assert reason in result.results[0].reasons[0]


def test_stanford_alias_is_used_only_for_matching_domain() -> None:
    html = b"""<html><head><title>Turing Machine (Stanford Encyclopedia of Philosophy)</title>
    <meta name="citation_revision" content="2022-09-05"></head><body><nav><p>Navigation</p></nav>
    <div id="article"><h1>Turing Machine</h1><p>A Turing machine is an abstract machine.</p>
    <p>Later paragraph.</p></div></body></html>"""

    def respond(job: SourceJob) -> FetchResult:
        if job.source_id == "wikipedia-zh":
            return FetchResult(200, json.dumps({"query": {"pages": [{"title": "图灵机", "missing": True}]}}).encode())
        return FetchResult(200, html)

    service = RetrievalService(_FakeFetcher(respond))
    matched = _run(
        service.retrieve(
            DefinitionRequest(
                terms=["图灵机"],
                domain="计算机科学",
                language="zh",
            )
        )
    )
    evidence = matched.results[0].evidence[0]
    assert evidence.source_id == "stanford-turing-machine"
    assert evidence.institution == "Stanford University"
    assert evidence.excerpt == "A Turing machine is an abstract machine."
    assert evidence.language == "en"
    assert evidence.locator == "#article"
    assert evidence.revision == "2022-09-05"
    assert evidence.license == "unknown"

    other_fetcher = _FakeFetcher(respond)
    other = _run(
        RetrievalService(other_fetcher).retrieve(
            DefinitionRequest(
                terms=["图灵机"],
                domain="历史学",
                language="zh",
            )
        )
    )
    assert all(job.source_id != "stanford-turing-machine" for job, _ in other_fetcher.calls)
    assert all(e.source_id != "stanford-turing-machine" for e in other.results[0].evidence)


def test_partial_and_unavailable_distinguish_evidence_from_source_failure() -> None:
    def partial(job: SourceJob) -> FetchResult:
        if job.source_id.startswith("wikipedia"):
            return FetchResult(200, _wiki_body())
        return FetchResult(503, b"unavailable")

    result = _run(
        RetrievalService(_FakeFetcher(partial)).retrieve(
            DefinitionRequest(
                terms=["Turing machine"],
                domain="computer science",
                language="en",
            )
        )
    )
    assert result.status == "partial"
    assert len(result.results[0].evidence) == 1
    assert "http_503" in result.results[0].reasons[0]

    failed = _run(
        RetrievalService(_FakeFetcher(lambda job: FetchResult(503, b""))).retrieve(
            DefinitionRequest(terms=["Unknown"]),
        )
    )
    assert failed.status == "unavailable"
    assert failed.results[0].status == "unavailable"


def test_batch_keeps_missing_terms_and_aggregates_status() -> None:
    def respond(job: SourceJob) -> FetchResult:
        if job.term == "Known":
            return FetchResult(200, _wiki_body(title="Known", extract="Known definition."))
        return FetchResult(200, json.dumps({"query": {"pages": [{"title": job.term, "missing": True}]}}).encode())

    result = _run(
        RetrievalService(_FakeFetcher(respond)).retrieve(
            DefinitionRequest(
                terms=["Known", "Unknown"],
            )
        )
    )
    assert result.status == "partial"
    assert [item.term for item in result.results] == ["Known", "Unknown"]
    assert [item.status for item in result.results] == ["ok", "no_evidence"]


def test_positive_and_negative_cache_use_separate_keys_and_ttl(monkeypatch) -> None:
    now = [100.0]
    monkeypatch.setattr("qed_engine.services.retrieval.monotonic", lambda: now[0])
    fetcher = _FakeFetcher(lambda job: FetchResult(200, _wiki_body()))
    service = RetrievalService(fetcher, positive_ttl=10, negative_ttl=5)

    first = _run(service.retrieve(DefinitionRequest(terms=["Turing machine"], domain="history", language="en")))
    second = _run(service.retrieve(DefinitionRequest(terms=["Turing machine"], domain="history", language="en")))
    assert first.cache_hit is False
    assert second.cache_hit is True
    assert len(fetcher.calls) == 1

    _run(service.retrieve(DefinitionRequest(terms=["Turing machine"], domain="history", language="en", limit=2)))
    assert len(fetcher.calls) == 2

    now[0] += 11
    expired = _run(service.retrieve(DefinitionRequest(terms=["Turing machine"], domain="history", language="en")))
    assert expired.cache_hit is False
    assert len(fetcher.calls) == 3

    missing = _FakeFetcher(
        lambda job: FetchResult(
            200,
            json.dumps({"query": {"pages": [{"title": job.term, "missing": True}]}}).encode(),
        )
    )
    negative = RetrievalService(missing, negative_ttl=5)
    _run(negative.retrieve(DefinitionRequest(terms=["Unknown"])))
    cached_negative = _run(negative.retrieve(DefinitionRequest(terms=["Unknown"])))
    assert cached_negative.cache_hit is True
    assert len(missing.calls) == 1
    now[0] += 6
    assert _run(negative.retrieve(DefinitionRequest(terms=["Unknown"]))).cache_hit is False
    assert len(missing.calls) == 2


def test_attempt_budget_and_concurrency_are_enforced() -> None:
    active = 0
    peak = 0

    async def slow(job: SourceJob, *, timeout: float) -> FetchResult:
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.01)
        active -= 1
        return FetchResult(404, b"")

    class SlowFetcher:
        calls = 0

        async def fetch(self, job: SourceJob, *, timeout: float) -> FetchResult:
            self.calls += 1
            return await slow(job, timeout=timeout)

    fetcher = SlowFetcher()
    service = RetrievalService(fetcher, cache_size=0)
    result = _run(
        service.retrieve(
            DefinitionRequest(
                terms=["Turing machine"] * 8,
                domain="computer science",
            )
        )
    )
    assert fetcher.calls == 8
    assert peak <= 2
    assert len(result.results) == 8


def test_global_deadline_marks_unfinished_sources() -> None:
    async def slow(job: SourceJob, *, timeout: float) -> FetchResult:
        await asyncio.sleep(0.05)
        return FetchResult(200, _wiki_body())

    class SlowFetcher:
        async def fetch(self, job: SourceJob, *, timeout: float) -> FetchResult:
            return await slow(job, timeout=timeout)

    result = _run(
        RetrievalService(SlowFetcher(), deadline_seconds=0.01).retrieve(
            DefinitionRequest(terms=["Turing machine"], domain="computer science"),
        )
    )
    assert result.status == "unavailable"
    assert result.elapsed_ms < 1000
    assert all("deadline_exceeded" in reason for reason in result.results[0].reasons)


def test_excerpt_budget_recomputes_hash_after_trimming() -> None:
    fetcher = _FakeFetcher(lambda job: FetchResult(200, _wiki_body(title=job.term, extract="x" * 1000)))
    service = RetrievalService(fetcher, max_excerpt_chars=100, max_batch_chars=150)
    result = _run(service.retrieve(DefinitionRequest(terms=["One", "Two"])))

    excerpts = [item.evidence[0].excerpt for item in result.results]
    assert [len(value) for value in excerpts] == [100, 50]
    for item in result.results:
        evidence = item.evidence[0]
        assert evidence.content_sha256 == hashlib.sha256(evidence.excerpt.encode()).hexdigest()


def test_route_validates_request_and_returns_contract_without_production_app() -> None:
    fetcher = _FakeFetcher(lambda job: FetchResult(200, _wiki_body()))
    app = FastAPI()
    app.include_router(create_retrieval_router(RetrievalService(fetcher)))
    with TestClient(app) as client:
        ok = client.post("/api/v1/retrieval/definitions", json={"terms": ["Turing machine"]})
        assert ok.status_code == 200
        assert set(ok.json()) == {"status", "results", "elapsed_ms", "cache_hit"}
        assert client.post("/api/v1/retrieval/definitions", json={"terms": []}).status_code == 422
        assert (
            client.post(
                "/api/v1/retrieval/definitions", json={"terms": ["x"], "url": "https://example.org"}
            ).status_code
            == 422
        )
        assert client.post("/api/v1/retrieval/definitions", json={"terms": ["x"], "language": "fr"}).status_code == 422
        assert client.post("/api/v1/retrieval/definitions", json={"terms": ["x"], "limit": 4}).status_code == 422
        assert client.post("/api/v1/retrieval/definitions", json={"terms": ["x" * 121]}).status_code == 422
        assert (
            client.post("/api/v1/retrieval/definitions", json={"terms": [str(i) for i in range(9)]}).status_code == 422
        )


def test_secure_transport_is_cancellable_without_blocking_event_loop() -> None:
    async def scenario() -> None:
        ticks = 0
        first_tick = asyncio.Event()

        async def ticker() -> None:
            nonlocal ticks
            while True:
                await asyncio.sleep(0.002)
                ticks += 1
                first_tick.set()

        async def request(method, url, *, headers, content, extensions):
            await asyncio.sleep(0.05)
            raise AssertionError("deadline should cancel before a response")

        fetcher = SecureHttpsFetcher(request=request)
        task = asyncio.create_task(ticker())
        await first_tick.wait()
        started = monotonic()
        try:
            with pytest.raises(FetchError, match="deadline_exceeded"):
                await fetcher.fetch(
                    SourceJob("wikipedia-en", "X", "en", "https://en.wikipedia.org/w/api.php", "wikipedia"),
                    timeout=0.01,
                )
            assert monotonic() - started < 0.04
            assert ticks >= 2
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    _run(scenario())


class _FakeResponse:
    def __init__(self, status: int, body: bytes, headers: dict[str, str] | None = None):
        self.status = status
        self.body = body
        self.headers = [(key.encode(), value.encode()) for key, value in (headers or {}).items()]
        self.closed = False

    async def aiter_stream(self):
        yield self.body

    async def aclose(self) -> None:
        self.closed = True


class _FakeByteStream:
    async def receive(self, max_bytes: int) -> bytes:
        return b""

    async def send(self, data: bytes) -> None:
        pass

    async def aclose(self) -> None:
        pass


def _secure_fetcher(response: _FakeResponse):
    calls = []

    async def request(method, url, *, headers, content, extensions):
        calls.append((method, url, dict(headers), extensions))
        return response

    return SecureHttpsFetcher(request=request), response, calls


def test_pinned_backend_connects_public_ip_for_original_host() -> None:
    async def scenario() -> None:
        connections = []

        async def resolver(host):
            assert host == "en.wikipedia.org"
            return ("93.184.216.34",)

        async def connector(host, port):
            connections.append((host, port))
            return _FakeByteStream()

        backend = _PinnedNetworkBackend(resolver=resolver, connector=connector)
        stream = await backend.connect_tcp("en.wikipedia.org", 443, timeout=2.0)
        assert connections == [("93.184.216.34", 443)]
        await stream.aclose()

    _run(scenario())


@pytest.mark.parametrize("ips", [("127.0.0.1",), ("10.0.0.1",), ("169.254.169.254",), ("93.184.216.34", "192.168.1.1")])
def test_secure_fetcher_rejects_any_non_global_dns_result(ips) -> None:
    async def scenario() -> None:
        connections = []

        async def resolver(host):
            return ips

        async def connector(host, port):
            connections.append((host, port))
            return _FakeByteStream()

        backend = _PinnedNetworkBackend(resolver=resolver, connector=connector)
        with pytest.raises(FetchError, match="unsafe_address"):
            await backend.connect_tcp("en.wikipedia.org", 443)
        assert connections == []

    _run(scenario())


def test_secure_fetcher_uses_unconsumed_response_stream(monkeypatch) -> None:
    response = _FakeResponse(200, b"{}")
    requests = []

    class FakePool:
        def __init__(self, **kwargs):
            pass

        async def request(self, *args, **kwargs):
            raise AssertionError("high-level request eagerly consumes the response stream")

        async def handle_async_request(self, request):
            requests.append(request)
            return response

        async def aclose(self) -> None:
            pass

    monkeypatch.setattr(httpcore, "AsyncConnectionPool", FakePool)
    fetcher = SecureHttpsFetcher()
    job = SourceJob("wikipedia-en", "X", "en", "https://en.wikipedia.org/w/api.php", "wikipedia")

    assert _run(fetcher.fetch(job, timeout=2.0)) == FetchResult(200, b"{}")
    assert len(requests) == 1
    assert requests[0].method == b"GET"
    assert (b"Accept-Encoding", b"identity") in requests[0].headers
    _run(fetcher.aclose())


def test_secure_fetcher_preserves_host_and_disables_compression() -> None:
    response = _FakeResponse(200, b"{}")
    fetcher, _, calls = _secure_fetcher(response)
    job = SourceJob("wikipedia-en", "X", "en", "https://en.wikipedia.org/w/api.php?x=1", "wikipedia")
    result = _run(fetcher.fetch(job, timeout=2.0))

    assert result == FetchResult(200, b"{}")
    assert len(calls) == 1
    method, url, headers, extensions = calls[0]
    assert method == "GET"
    assert url == job.url
    assert headers[b"Host"] == b"en.wikipedia.org"
    assert headers[b"Accept-Encoding"] == b"identity"
    assert extensions["timeout"]["read"] == 2.0
    assert response.closed is True


def test_secure_fetcher_rejects_userinfo_non_443_and_compression() -> None:
    for url in [
        "https://user:pass@en.wikipedia.org/w/api.php",
        "https://en.wikipedia.org:444/w/api.php",
        "http://en.wikipedia.org/w/api.php",
    ]:
        fetcher, _, calls = _secure_fetcher(_FakeResponse(200, b"{}"))
        with pytest.raises(FetchError, match="invalid_url"):
            _run(fetcher.fetch(SourceJob("wikipedia-en", "X", "en", url, "wikipedia"), timeout=1.0))
        assert calls == []

    response = _FakeResponse(200, b"gzip", {"Content-Encoding": "gzip"})
    fetcher, _, _ = _secure_fetcher(response)
    with pytest.raises(FetchError, match="compression_rejected"):
        _run(
            fetcher.fetch(
                SourceJob("wikipedia-en", "X", "en", "https://en.wikipedia.org/w/api.php", "wikipedia"), timeout=1.0
            )
        )
    assert response.closed is True


def test_secure_fetcher_maps_httpcore_connection_errors() -> None:
    async def request(method, url, *, headers, content, extensions):
        raise httpcore.ConnectError("offline")

    fetcher = SecureHttpsFetcher(request=request)
    with pytest.raises(FetchError, match="transport_failed"):
        _run(
            fetcher.fetch(
                SourceJob("wikipedia-en", "X", "en", "https://en.wikipedia.org/w/api.php", "wikipedia"), timeout=1.0
            )
        )


def test_secure_fetcher_does_not_follow_redirect_and_rejects_oversized_body() -> None:
    response = _FakeResponse(302, b"", {"Location": "https://example.org"})
    fetcher, _, calls = _secure_fetcher(response)
    result = _run(
        fetcher.fetch(
            SourceJob("wikipedia-en", "X", "en", "https://en.wikipedia.org/w/api.php", "wikipedia"), timeout=1.0
        )
    )
    assert result == FetchResult(302, b"")
    assert len(calls) == 1
    assert response.closed is True

    oversized = b"x" * (1024 * 1024 + 1)
    for headers in ({"Content-Length": str(len(oversized))}, {}):
        response = _FakeResponse(200, oversized, headers)
        fetcher, _, _ = _secure_fetcher(response)
        with pytest.raises(FetchError, match="response_too_large"):
            _run(
                fetcher.fetch(
                    SourceJob("wikipedia-en", "X", "en", "https://en.wikipedia.org/w/api.php", "wikipedia"), timeout=1.0
                )
            )
        assert response.closed is True
