"""
模块职责：共享定义检索契约测试：请求边界、来源证据、降级/缓存/预算与安全 HTTPS 传输。
设计关联（DesignRef）：docs/architecture/api-contracts.md
实现状态：Current
被测代码：backend/qed_engine/services/retrieval.py、backend/qed_engine/api/retrieval.py
"""

import asyncio
import hashlib
import importlib
import json
from pathlib import Path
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
    parse_composite_term,
)
from qed_engine.services.taxonomy import TaxonomyIndex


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


def test_disabled_sources_are_never_dispatched() -> None:
    """2026-12-10 用户拍板停用四源（mathworld/planetmath/nlab/stanford-turing-machine）：
    即使术语命中 STANFORD_ALIASES 且领域匹配，也不得派发；解析器保留（见下一用例）。"""
    disabled = {"mathworld", "planetmath", "nlab", "stanford-turing-machine"}

    def respond(job: SourceJob) -> FetchResult:
        if job.source_id == "wikipedia-zh":
            return FetchResult(200, json.dumps({"query": {"pages": [{"title": "图灵机", "missing": True}]}}).encode())
        return FetchResult(404, b"")

    fetcher = _FakeFetcher(respond)
    result = _run(
        RetrievalService(fetcher).retrieve(
            DefinitionRequest(
                terms=["图灵机"],
                domain="计算机科学",
                language="zh",
            )
        )
    )
    assert all(job.source_id not in disabled for job, _ in fetcher.calls)
    assert all(e.source_id not in disabled for e in result.results[0].evidence)
    # 只允许维基腿出现（missing_page 会沿中文候选重试，故只断言集合）。
    assert {job.source_id for job, _ in fetcher.calls} == {"wikipedia-zh"}


def test_stanford_parser_remains_usable_after_dispatch_disabled() -> None:
    """停用只关派发入口：_parse_stanford 解析能力保留，直接调用仍产出完整证据字段。"""
    mod = importlib.import_module("qed_engine.services.retrieval")
    html = b"""<html><head><title>Turing Machine (Stanford Encyclopedia of Philosophy)</title>
    <meta name="citation_revision" content="2022-09-05"></head><body><nav><p>Navigation</p></nav>
    <div id="article"><h1>Turing Machine</h1><p>A Turing machine is an abstract machine.</p>
    <p>Later paragraph.</p></div></body></html>"""
    job = SourceJob(
        source_id="stanford-turing-machine",
        term="图灵机",
        language="en",
        url=mod.STANFORD_URL,
        parser="stanford",
        authority_code="A2",
    )
    evidence = mod._parse_stanford(job, html, "2026-12-10T00:00:00Z")
    assert evidence.institution == "Stanford University"
    assert evidence.excerpt == "A Turing machine is an abstract machine."
    assert evidence.language == "en"
    assert evidence.locator == "#article"
    assert evidence.revision == "2022-09-05"
    assert evidence.license == "unknown"


def test_partial_and_unavailable_distinguish_evidence_from_source_failure() -> None:
    # 四源停用后唯一可制造 partial 的路径是跨语交叉腿：中文腿出证 + 英文腿失败。
    def partial(job: SourceJob) -> FetchResult:
        if job.source_id == "wikipedia-zh":
            return FetchResult(200, _wiki_body(title="数学", extract="数学是研究数量、结构、变化与空间等概念的一门学科。", lang="zh"))
        return FetchResult(503, b"unavailable")

    result = _run(
        RetrievalService(_FakeFetcher(partial)).retrieve(
            DefinitionRequest(
                terms=["数学"],
                domain="数学",
                language="zh",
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
            return FetchResult(200, _wiki_body(title="Known", extract="Known is a term with a definition sentence."))
        if job.parser == "wikipedia":
            return FetchResult(200, json.dumps({"query": {"pages": [{"title": job.term, "missing": True}]}}).encode())
        return FetchResult(404, b"")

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

    # 固定 limit=1 让本用例只验证缓存语义；并行腿下首查调用数不再恒为 1，
    # 改为捕获首查后的调用数，只断言缓存命中不新增调用
    first = _run(
        service.retrieve(DefinitionRequest(terms=["Turing machine"], domain="history", language="en", limit=1))
    )
    calls_after_first = len(fetcher.calls)
    second = _run(
        service.retrieve(DefinitionRequest(terms=["Turing machine"], domain="history", language="en", limit=1))
    )
    assert first.cache_hit is False
    assert second.cache_hit is True
    assert len(fetcher.calls) == calls_after_first

    _run(service.retrieve(DefinitionRequest(terms=["Turing machine"], domain="history", language="en", limit=2)))
    assert len(fetcher.calls) > calls_after_first

    now[0] += 11
    expired = _run(
        service.retrieve(DefinitionRequest(terms=["Turing machine"], domain="history", language="en", limit=1))
    )
    assert expired.cache_hit is False

    missing = _FakeFetcher(
        lambda job: (
            FetchResult(
                200,
                json.dumps({"query": {"pages": [{"title": job.term, "missing": True}]}}).encode(),
            )
            if job.parser == "wikipedia"
            else FetchResult(404, b"")
        )
    )
    negative = RetrievalService(missing, negative_ttl=5)
    _run(negative.retrieve(DefinitionRequest(terms=["Unknown"])))
    calls_after_first = len(missing.calls)
    assert calls_after_first > 0
    cached_negative = _run(negative.retrieve(DefinitionRequest(terms=["Unknown"])))
    assert cached_negative.cache_hit is True
    assert len(missing.calls) == calls_after_first
    now[0] += 6
    assert _run(negative.retrieve(DefinitionRequest(terms=["Unknown"]))).cache_hit is False
    assert len(missing.calls) > calls_after_first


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
    # 每词至多 max_attempts 次（4 源），8 词不超过 8×4
    assert fetcher.calls <= 8 * service._max_attempts
    assert fetcher.calls >= 8
    assert peak <= service._max_concurrency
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
    """整批 token 预算耗尽时：先到的证据保留并重算 hash，后到的被标记丢弃。"""
    fetcher = _FakeFetcher(lambda job: FetchResult(200, _wiki_body(title=job.term, extract="x" * 1000)))
    service = RetrievalService(fetcher, max_excerpt_chars=100, max_batch_tokens=1)
    result = _run(service.retrieve(DefinitionRequest(terms=["One", "Two"])))

    first, second = result.results
    assert first.evidence, "预算内的首条证据应保留"
    evidence = first.evidence[0]
    assert len(evidence.excerpt) <= 100
    assert evidence.content_sha256 == hashlib.sha256(evidence.excerpt.encode()).hexdigest()
    assert second.evidence == []
    assert "batch_excerpt_budget_exhausted" in second.reasons
    assert second.status == "unavailable"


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
        # 2026-12-12 用户定案：组合词「领域（范围）」放宽到 4 条（领域 2 + 范围 2）
        assert client.post("/api/v1/retrieval/definitions", json={"terms": ["x"], "limit": 4}).status_code == 200
        assert client.post("/api/v1/retrieval/definitions", json={"terms": ["x"], "limit": 5}).status_code == 422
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


# ---------------------------------------------------------------------------
# 2026-12-02 渠道定稿 v3：多源、腿序、代理与新证据字段
# ---------------------------------------------------------------------------


def test_new_evidence_fields_are_present_with_defaults() -> None:
    """证据新增 granularity/via_proxy/evidence_role/term_normalized/authority_code。"""
    fetcher = _FakeFetcher(lambda job: FetchResult(200, _wiki_body()))
    result = _run(RetrievalService(fetcher).retrieve(DefinitionRequest(terms=["Turing machine"], language="en")))

    evidence = result.results[0].evidence[0]
    assert evidence.granularity == "self"
    assert evidence.via_proxy is False
    assert evidence.evidence_role == "external"
    assert evidence.term_normalized == "Turing machine"
    assert evidence.authority_code == "A4.5"


def test_authority_scale_is_ascending_a1_weakest_to_a5_strongest() -> None:
    """2026-12-12 用户裁决：权威阶梯从低到高 A1 → A5，A5 最强。

    旧口径 A1 最硬与裁决相反，已反转；本用例锁定排序方向，防止回退。
    """
    mod = importlib.import_module("qed_engine.services.retrieval")
    assert mod._authority_rank_value("A5") > mod._authority_rank_value("A4.5")
    assert mod._authority_rank_value("A4.5") > mod._authority_rank_value("A4")
    assert mod._authority_rank_value("A4") > mod._authority_rank_value("A3")
    assert mod._authority_rank_value("A3") > mod._authority_rank_value("A2")
    assert mod._authority_rank_value("A2") > mod._authority_rank_value("A1")
    # 未登记码按最弱处理
    assert mod._authority_rank_value("") < mod._authority_rank_value("A1")
    assert mod._authority_rank_value("ZZ") < mod._authority_rank_value("A1")


def test_a35_tier_sits_between_a4_and_a3_for_university_sources() -> None:
    """2026-12-14 用户裁决：MIT／Stanford／清华／术语在线单列 **A3.5**。

    理由（用户原话）：「其更全比专业学会 / 学科专用分类这项通用且够专业，我给 3.5 分」，
    故 A3.5 夹在 A4（中文百科/部委目录）与 A3（学科专用分类）之间。
    """
    mod = importlib.import_module("qed_engine.services.retrieval")
    assert mod._authority_rank_value("A4") > mod._authority_rank_value("A3.5")
    assert mod._authority_rank_value("A3.5") > mod._authority_rank_value("A3")
    assert mod.AUTHORITY_SCALE["A3.5"] == 3.5


def test_university_source_course_evidence_is_promoted_to_a45() -> None:
    """课程清单与先修关系：高校源提到 A4.5（用户 2026-12-14：「在这块其应该是 A4.5 分」）。

    只按用途提级，同一源在领域/方向用途上仍是 A3.5。
    """
    mod = importlib.import_module("qed_engine.services.retrieval")

    for role in ("course_list", "prerequisite"):
        assert mod.evidence_authority_code("mit-ocw", role, "A3.5") == "A4.5"
        assert mod.evidence_authority_code("tsinghua", role, "A3.5") == "A4.5"
        assert mod.evidence_authority_code("stanford", role, "A3.5") == "A4.5"

    # 领域/方向用途不提级，沿用源本身档位
    assert mod.evidence_authority_code("mit-ocw", "domain", "A3.5") == "A3.5"
    assert mod.evidence_authority_code("mit-ocw", "direction", "A3.5") == "A3.5"
    # 非高校源即使做课程清单也不提级
    assert mod.evidence_authority_code("wikipedia-en", "course_list", "A4.5") == "A4.5"
    assert mod.evidence_authority_code("douban", "course_list", "A1") == "A1"


def test_top_by_authority_keeps_strongest_first_under_reversed_scale() -> None:
    """反转后：A5 排最前、A1 排最后，未登记码排更后；同级保持原腿序。"""
    mod = importlib.import_module("qed_engine.services.retrieval")
    base = dict(
        term="x",
        title="x",
        language="zh",
        source_id="s",
        source_type="encyclopedia",
        institution="i",
        url="https://example.org/x",
        locator="",
        excerpt="证据正文足够长以避开短桩判定，这里只是排序用例的占位文字。",
        fetched_at="2026-12-12T00:00:00Z",
        revision="",
        content_sha256="0" * 64,
        license="unknown",
        matched_term="x",
        granularity="self",
        via_proxy=False,
        evidence_role="external",
        term_normalized="x",
    )
    weak = mod.DefinitionEvidence(**{**base, "source_id": "weak", "authority_code": "A1"})
    strong = mod.DefinitionEvidence(**{**base, "source_id": "strong", "authority_code": "A5"})
    unknown = mod.DefinitionEvidence(**{**base, "source_id": "unknown", "authority_code": ""})

    ordered = mod._top_by_authority([weak, unknown, strong], 3)
    assert [item.source_id for item in ordered] == ["strong", "weak", "unknown"]


def test_default_limit_is_three_and_ordering_prefers_chinese_authority() -> None:
    """默认 limit=3；中文请求时中文维基排在英文源之前（中文权威优先）。"""
    wiki_zh = _wiki_body(title="极限", extract="极限是数学分析中的基本概念，指变量无限趋近的某个确定值。", lang="zh")

    def respond(job: SourceJob) -> FetchResult:
        if job.parser == "wikipedia":
            return FetchResult(200, wiki_zh)
        return FetchResult(404, b"")

    result = _run(RetrievalService(_FakeFetcher(respond)).retrieve(DefinitionRequest(terms=["极限"])))
    assert result.results[0].evidence[0].source_id == "wikipedia-zh"
    assert result.results[0].evidence[0].language == "zh"


def test_planetmath_homepage_fallback_is_rejected_by_title_match() -> None:
    """PlanetMath 不存在的条目返回 200 + 首页（title=PlanetMath.org），解析器必须判 title_mismatch。
    2026-12-10 起派发已停用，解析器保留，故改为直调解析器验证。"""
    mod = importlib.import_module("qed_engine.services.retrieval")
    homepage = b"""<html><head><title>PlanetMath.org</title></head><body>
    <p>PlanetMath is a virtual community which aims to help make mathematical knowledge more accessible.</p>
    </body></html>"""
    job = SourceJob(
        source_id="planetmath",
        term="convergence",
        language="en",
        url="https://planetmath.org/convergence",
        parser="planetmath",
        authority_code="A3",
    )
    with pytest.raises(mod.SourceParseError) as excinfo:
        mod._parse_planetmath(job, homepage, "2026-12-10T00:00:00Z")
    assert excinfo.value.reason == "title_mismatch"


def test_nlab_uses_heading_anchor_not_first_paragraph() -> None:
    """nLab 正文不在首个 <p>（侧栏导航），解析器必须锚定 Idea/Definition 标题。
    2026-12-10 起派发已停用，解析器保留，故改为直调解析器验证。"""
    mod = importlib.import_module("qed_engine.services.retrieval")
    html = b"""<html><head><title>matrix in nLab</title></head><body>
    <div id="Content">
      <p>nLab matrix Skip the Navigation Links | Home Page | All Pages | Latest Revisions</p>
      <p>algebra , higher algebra , homological algebra</p>
      <h2>Idea</h2>
      <p>For natural numbers n and m and a set X , an n by m matrix of elements of X is a function from the Cartesian product to X .</p>
    </div></body></html>"""
    job = SourceJob(
        source_id="nlab",
        term="matrix",
        language="en",
        url="https://ncatlab.org/nlab/show/matrix",
        parser="nlab",
        authority_code="A2",
    )
    evidence = mod._parse_nlab(job, html, "2026-12-10T00:00:00Z", "matrix")
    assert evidence.locator == "#Idea"
    assert "nLab matrix Skip the Navigation" not in evidence.excerpt


def test_mathworld_empty_shell_follows_see_link() -> None:
    """MathWorld 空壳条目（200 但正文空）解析器必须沿 See 段报出兜底 slug（服务层据此换候选重试）。
    2026-12-10 起派发已停用，解析器保留，故改为直调解析器验证。"""
    mod = importlib.import_module("qed_engine.services.retrieval")
    shell = b"""<html><head><title>Mean Value Theorem -- from Wolfram MathWorld</title></head><body>
    <!-- Begin Content --><!-- End Content -->
    <h2>See</h2><p><a href="/Mean-ValueTheorem.html">Mean-Value Theorem</a></p>
    </body></html>"""
    real = b"""<html><head><title>Mean-Value Theorem -- from Wolfram MathWorld</title></head><body>
    <!-- Begin Content -->
    <p>The mean value theorem states that if f is continuous on the closed interval and differentiable on the open interval, then there exists a point where the derivative equals the average rate of change.</p>
    <!-- End Content --></body></html>"""
    job = SourceJob(
        source_id="mathworld",
        term="mean value theorem",
        language="en",
        url="https://mathworld.wolfram.com/MeanValueTheorem.html",
        parser="mathworld",
        authority_code="A3",
    )
    with pytest.raises(mod.SourceParseError) as excinfo:
        mod._parse_mathworld(job, shell, "2026-12-10T00:00:00Z", "Mean Value Theorem")
    assert "see=" in excinfo.value.reason
    evidence = mod._parse_mathworld(job, real, "2026-12-10T00:00:00Z", "Mean-ValueTheorem")
    assert "Mean-ValueTheorem" in evidence.url


def test_proxy_mode_bypasses_public_dns_pinning_and_marks_via_proxy() -> None:
    """代理模式：不建公网 IP 校验连接池，证据 via_proxy=True。"""

    async def scenario() -> None:
        fetcher = SecureHttpsFetcher(proxy="http://127.0.0.1:7897")
        assert fetcher.via_proxy is True
        await fetcher.aclose()

    _run(scenario())

    async def direct() -> None:
        fetcher = SecureHttpsFetcher()
        assert fetcher.via_proxy is False
        await fetcher.aclose()

    _run(direct())


def test_not_found_is_no_evidence_not_unavailable() -> None:
    """404 是「源没有这个条目」的正常结果，应归为 no_evidence 而非 unavailable。"""
    result = _run(
        RetrievalService(_FakeFetcher(lambda job: FetchResult(404, b""))).retrieve(
            DefinitionRequest(terms=["nonexistent term"])
        )
    )
    assert result.results[0].status == "no_evidence"
    assert result.status == "no_evidence"


def test_source_failure_still_marks_unavailable() -> None:
    """连接失败才是 unavailable。"""
    result = _run(
        RetrievalService(_FakeFetcher(lambda job: FetchError("transport_failed"))).retrieve(
            DefinitionRequest(terms=["anything"])
        )
    )
    assert result.results[0].status == "unavailable"


def test_fetcher_rejects_hosts_outside_whitelist() -> None:
    """新增来源仍在精确主机白名单内；任意主机一律 invalid_url。"""
    fetcher, _, calls = _secure_fetcher(_FakeResponse(200, b"{}"))
    for url in (
        "https://evil.example.org/x",
        "https://mathworld.wolfram.com.evil.org/Foo.html",
        "https://planetmath.org.evil.org/foo",
    ):
        with pytest.raises(FetchError, match="invalid_url"):
            _run(fetcher.fetch(SourceJob("mathworld", "X", "en", url, "mathworld"), timeout=1.0))
    assert calls == []


def test_fetcher_accepts_new_source_hosts() -> None:
    """三个新来源主机与其路径前缀均被接受。"""
    for parser, url in (
        ("mathworld", "https://mathworld.wolfram.com/Limit.html"),
        ("planetmath", "https://planetmath.org/limit"),
        ("nlab", "https://ncatlab.org/nlab/show/limit"),
    ):
        fetcher, _, calls = _secure_fetcher(_FakeResponse(200, b"{}"))
        result = _run(fetcher.fetch(SourceJob(parser, "limit", "en", url, parser), timeout=1.0))
        assert result.status_code == 200
        assert len(calls) == 1


# ---------------------------------------------------------------------------
# 2026-12-10 REQ-211：Round 2 跨语交叉、预算分层与并行取证
# 评估文档建议落地（用户裁决 2026-12-10）：
#   - 跨语 wiki 取证仅对 5 个登记术语启用（高等数学明确不登记：enwiki 无对应主条目，
#     enwiki-intro.json 实测 missing=True、extract 0 字符），未登记中文词保持单源；
#   - 每源超时分层：wiki 单腿 8s、mathworld 14s（Round-1 实测 en-wiki 5.4–6.3s、
#     zh-wiki 5–12s、mathworld 10.7–12.4s，旧 4.0s 英文权威腿预算必然超时）；
#   - 腿预算与整批 deadline 分离，多腿并行、共享同一尝试预算；
#   - 置信度只经证据排序（LEG_ORDER 合并）与 reasons 标记表达（W4，不改评分）：
#     单源 → single_source_evidence；摘录过薄 → <source>:weak_body_evidence。
# ---------------------------------------------------------------------------

# 弱正文阈值校准（2026-12-10，tmp/calibrate_stub_threshold.py 实测）：
# zhwiki intro 马哲 55 / 高数 74 字符，真 zh 正文 258–567 字符，en intro 824–2945 字符；
# 150 字符落在两组之间且两侧约 2 倍余量。
_WEAK_BODY_THRESHOLD = 150
_ZH_HEALTHY_EXTRACT = "数学是研究数量、结构、变化以及空间等概念的基础学科。" * 6  # 156 字符
_EN_HEALTHY_EXTRACT = (
    "Mathematics is the abstract science of number, quantity and space, "
    "developing the systematic use of symbols and deductive reasoning "
    "to model patterns and structures."
)  # 约 165 字符


def test_zh_to_en_wiki_terms_registration() -> None:
    """跨语 wiki 登记表：用户确认的 5 个术语；高等数学明确不登记。"""
    mod = importlib.import_module("qed_engine.services.retrieval")
    table = getattr(mod, "ZH_TO_EN_WIKI_TERMS", None)
    assert table is not None, "缺少 ZH_TO_EN_WIKI_TERMS 跨语 wiki 登记表"
    assert table == {
        "数学": "Mathematics",
        "物理学": "Physics",
        "天文学": "Astronomy",
        "哲学": "Philosophy",
        "马克思主义哲学": "Marxist philosophy",
    }
    # enwiki "Advanced mathematics" 实测 missing=True、extract 0 字符 → 高等数学保持单源
    assert "高等数学" not in table


def test_registered_zh_term_dispatches_en_wiki_cross_leg() -> None:
    """登记术语（数学）：zh-wiki 主证 + en-wiki 跨腿取证；不派发数学站点。"""
    assert len(_ZH_HEALTHY_EXTRACT) >= _WEAK_BODY_THRESHOLD
    assert len(_EN_HEALTHY_EXTRACT) >= _WEAK_BODY_THRESHOLD

    def respond(job: SourceJob) -> FetchResult:
        if job.source_id == "wikipedia-zh":
            return FetchResult(200, _wiki_body(title="数学", extract=_ZH_HEALTHY_EXTRACT, lang="zh"))
        if job.source_id == "wikipedia-en":
            return FetchResult(200, _wiki_body(title="Mathematics", extract=_EN_HEALTHY_EXTRACT, lang="en"))
        return FetchResult(404, b"")

    fetcher = _FakeFetcher(respond)
    result = _run(
        RetrievalService(fetcher).retrieve(
            DefinitionRequest(terms=["数学"], language="zh", limit=3)
        )
    )
    item = result.results[0]
    # 2026-12-12 权威阶梯反转后：en-wiki（A4.5）强于 zh-wiki（A4），故英文证据排在前面。
    # 这与用户 2026-12-11 裁决一致——「英文维基专业性与权威性高于中文维基，证据按更硬排序，
    # 最终生成再用中文」。
    assert [e.source_id for e in item.evidence] == ["wikipedia-en", "wikipedia-zh"]
    # en 腿 job 的 candidates 指向登记标题 Mathematics，URL 落在 en.wikipedia.org
    en_jobs = [job for job, _ in fetcher.calls if job.language == "en"]
    assert en_jobs, "登记术语应派发 en-wiki 跨腿 job"
    assert all(job.candidates == ("Mathematics",) for job in en_jobs)
    assert any("en.wikipedia.org" in job.url and "Mathematics" in job.url for job, _ in fetcher.calls)
    # 数学未登记 ZH_TO_EN_TERMS → 不得派发 mathworld/planetmath/nlab
    assert not any(job.source_id in ("mathworld", "planetmath", "nlab") for job, _ in fetcher.calls)
    # 双源证据 → 无 single_source 标记；两条摘录均 ≥ 阈值 → 无 weak_body 标记
    assert not any("single_source" in reason for reason in item.reasons)
    assert not any("weak_body" in reason for reason in item.reasons)
    assert item.status == "ok"


def test_unregistered_zh_term_stays_single_source_and_marked() -> None:
    """未登记术语（高等数学）：仅取 zh-wiki；reasons 追加 single_source_evidence。"""
    fetcher = _FakeFetcher(
        lambda job: (
            FetchResult(200, _wiki_body(title="高等数学", extract=_ZH_HEALTHY_EXTRACT, lang="zh"))
            if job.source_id == "wikipedia-zh"
            else FetchResult(404, b"")
        )
    )
    result = _run(
        RetrievalService(fetcher).retrieve(
            DefinitionRequest(terms=["高等数学"], language="zh", limit=3)
        )
    )
    item = result.results[0]
    assert [e.source_id for e in item.evidence] == ["wikipedia-zh"]
    assert all(job.source_id == "wikipedia-zh" for job, _ in fetcher.calls)
    # 单源证据 → 显式标记（W4：置信度只经排序与 reasons 表达，不改评分）
    assert any("single_source_evidence" in reason for reason in item.reasons)
    # 健康摘录（≥150 字符）→ 不得有 weak_body 标记
    assert not any("weak_body" in reason for reason in item.reasons)


def test_budget_tiers_cover_measured_latencies() -> None:
    """每源超时分层覆盖实测延迟；腿预算 ≥ 其 job 层级和；整批预算独立。"""
    mod = importlib.import_module("qed_engine.services.retrieval")
    tiers = getattr(mod, "SOURCE_TIMEOUT_TIERS", None)
    assert tiers is not None, "缺少 SOURCE_TIMEOUT_TIERS 每源超时分层"
    # 用户定案：wiki 单腿 8s；mathworld 14s（实测 10.7–12.4s）
    assert tiers["wikipedia"] == 8.0
    assert tiers["mathworld"] == 14.0
    budgets = mod.LEG_BUDGETS
    assert budgets[mod.LEG_ZH_AUTHORITY] >= 8.0
    assert budgets[mod.LEG_EN_AUTHORITY] >= 8.0 + 14.0 + 14.0  # wiki-en + mathworld + planetmath 串行和
    assert budgets[mod.LEG_ZH_SUPPLEMENT] >= 8.0
    assert budgets[mod.LEG_EN_SUPPLEMENT] >= 14.0 + 14.0  # nlab + stanford 串行和
    # 整批 deadline 与单腿预算分离（S2 冻结验收：整批不再因预算不足整体不可用）
    service = RetrievalService(_FakeFetcher(lambda job: FetchResult(404, b"")), cache_size=0)
    assert service._deadline_seconds >= 48.0


def test_legs_run_in_parallel() -> None:
    """多腿并行取证：互等门控——串行执行下 zh 腿等 en 腿启动必然超时。"""
    zh_started = asyncio.Event()
    en_started = asyncio.Event()
    called: list[str] = []

    class GateFetcher:
        async def fetch(self, job: SourceJob, *, timeout: float) -> FetchResult:
            called.append(job.source_id)
            if job.language == "zh":
                zh_started.set()
                await asyncio.wait_for(en_started.wait(), timeout=3.0)
            else:
                en_started.set()
                await asyncio.wait_for(zh_started.wait(), timeout=3.0)
            if job.source_id == "wikipedia-zh":
                return FetchResult(200, _wiki_body(title="极限", extract=_ZH_HEALTHY_EXTRACT, lang="zh"))
            return FetchResult(404, b"")

    service = RetrievalService(GateFetcher(), cache_size=0)
    try:
        # 「数学」登记于 ZH_TO_EN_WIKI_TERMS：跨语交叉腿派发 wikipedia-en，
        # 与 wikipedia-zh 同属两条权威腿，互等门控可证并行。
        result = _run(
            service.retrieve(
                DefinitionRequest(terms=["数学"], domain="数学", language="zh", limit=3)
            )
        )
    except TimeoutError:
        pytest.fail("腿未并行：串行执行下互等门控超时（zh 腿等待 en 腿启动）")
    # 两条腿都实际启动：zh-wiki 出证 + en-wiki 交叉腿启动（404 仅证明腿启动）
    assert "wikipedia-zh" in called
    assert "wikipedia-en" in called
    assert result.results[0].evidence
    assert result.results[0].evidence[0].source_id == "wikipedia-zh"


def test_shared_attempt_budget_caps_parallel_legs() -> None:
    """共享尝试预算：并行腿共用同一预算，总请求 ≤ max_attempts（防每腿快照回退）。"""
    fetcher = _FakeFetcher(lambda job: FetchResult(404, b""))
    service = RetrievalService(fetcher, max_attempts=4, cache_size=0)
    result = _run(
        service.retrieve(
            DefinitionRequest(terms=["极限"], domain="数学", language="zh", limit=3)
        )
    )
    assert 1 <= len(fetcher.calls) <= 4
    assert result.results[0].status == "no_evidence"


def test_weak_body_marker_flags_thin_extracts_only() -> None:
    """弱正文标记：摘录低于弱正文阈值得标记；健康正文不得；单源标记恒在。"""
    mod = importlib.import_module("qed_engine.services.retrieval")
    threshold = getattr(mod, "WEAK_BODY_EXTRACT_CHARS", None)
    assert threshold is not None, "缺少 WEAK_BODY_EXTRACT_CHARS 弱正文阈值"
    assert threshold == _WEAK_BODY_THRESHOLD  # 校准值 150（见节首注释）

    stub = "马克思主义哲学是指马克思主义体系中关于世界观和方法学的重要组成部分。"  # 34 字符 < 150
    healthy = "高等数学是数学分析的入门基础。" * 15  # 225 字符 ≥ 150
    assert len(stub) < threshold <= len(healthy)

    def service_for(extract: str) -> RetrievalService:
        return RetrievalService(
            _FakeFetcher(
                lambda job: (
                    FetchResult(200, _wiki_body(title="高等数学", extract=extract, lang="zh"))
                    if job.source_id == "wikipedia-zh"
                    else FetchResult(404, b"")
                )
            ),
            cache_size=0,
        )

    thin = _run(
        service_for(stub).retrieve(DefinitionRequest(terms=["高等数学"], language="zh", limit=3))
    )
    thin_item = thin.results[0]
    assert [e.source_id for e in thin_item.evidence] == ["wikipedia-zh"]
    assert any("wikipedia-zh:weak_body_evidence" in reason for reason in thin_item.reasons)
    assert any("single_source_evidence" in reason for reason in thin_item.reasons)

    full = _run(
        service_for(healthy).retrieve(DefinitionRequest(terms=["高等数学"], language="zh", limit=3))
    )
    full_item = full.results[0]
    assert [e.source_id for e in full_item.evidence] == ["wikipedia-zh"]
    assert not any("weak_body" in reason for reason in full_item.reasons)
    assert any("single_source_evidence" in reason for reason in full_item.reasons)


# ---------------------------------------------------------------------------
# 2026-12-12（REQ-213）：D4 本地分类表证据 + D5 组合词解析
# ---------------------------------------------------------------------------

_TAXONOMY_ROOT = Path(__file__).resolve().parents[1] / "dataset" / "raw" / "reference-taxonomies"


def _taxonomy_index():
    if not _TAXONOMY_ROOT.is_dir():
        pytest.skip("本地分类表目录不存在（dataset 数据根未就位）")
    return TaxonomyIndex.load(_TAXONOMY_ROOT)


def test_parse_composite_term_splits_domain_and_scope() -> None:
    assert parse_composite_term("数学（高等数学）") == ("数学", "高等数学")
    assert parse_composite_term("数学(高等数学)") == ("数学", "高等数学")
    assert parse_composite_term("数学") == ("数学", "")
    assert parse_composite_term("马克思主义哲学") == ("马克思主义哲学", "")
    # 嵌套括号不当作组合词（不猜）
    assert parse_composite_term("数学（高等（数学））") == ("数学（高等（数学））", "")


def test_limit_ceiling_allows_four_for_composite_terms() -> None:
    """用户定案：组合词放宽到 4 条（领域 2 + 范围 2），普通词仍默认 3。"""
    assert DefinitionRequest(terms=["数学（高等数学）"], limit=4).limit == 4
    assert DefinitionRequest(terms=["数学"]).limit == 3
    with pytest.raises(ValueError):
        DefinitionRequest(terms=["数学"], limit=5)


def test_local_taxonomy_evidence_is_used_for_domain_queries() -> None:
    """D4：领域查询追加本地分类表结构证据，来源为 local-<表名>，locator 带 #domain。

    2026-12-12 用户裁决修正：本地条目**无简介时简介为空**，领域证据不得拿下级条目
    冒充简介（原话「本地缺少简介，而你将子条目当作简介给我这是错误的，没有简介应该为空」）。
    """
    index = _taxonomy_index()
    fetcher = _FakeFetcher(
        lambda job: FetchResult(200, _wiki_body(title=job.term, extract=_ZH_HEALTHY_EXTRACT, lang="zh"))
    )
    service = RetrievalService(fetcher, cache_size=0, taxonomy=index)
    result = _run(service.retrieve(DefinitionRequest(terms=["数学"], language="zh")))

    item = result.results[0]
    local = [e for e in item.evidence if e.source_type == "local_taxonomy"]
    assert local, "领域查询应带本地分类表证据"
    evidence = local[0]
    assert evidence.source_id.startswith("local-")
    assert evidence.url.startswith("local://reference-taxonomies/")
    assert evidence.locator.endswith("#domain")
    # 领域证据只给条目与上级，不含下级条目；GB/T 数学原表无简介 → 无简介行
    assert "下级条目：" not in evidence.excerpt
    assert "简介：" not in evidence.excerpt
    assert "条目：110 数学" in evidence.excerpt
    assert any("local_source:" in reason for reason in item.reasons)


def test_local_course_list_evidence_carries_subentries_as_courses() -> None:
    """R1-a：下级条目单独作为课程清单证据，locator 带 #course_list。

    用户 2026-12-12 裁决：「下级条目这块我看了下适合做课程而非方向（因为太多了）」
    ——课程清单与领域简介是两条独立证据，不能混为一条。
    """
    index = _taxonomy_index()
    service = RetrievalService(_FakeFetcher(lambda job: FetchResult(404, b"")), cache_size=0, taxonomy=index)
    evidence = service._local_course_list_evidence("数学", max_children=30)

    assert evidence, "「数学」应有本地课程清单证据"
    item = evidence[0]
    assert item.locator.endswith("#course_list")
    assert "下级条目：" in item.excerpt
    # 课程清单只列名称与代码，不臆造简介
    assert "简介：" not in item.excerpt


def test_local_course_list_evidence_enters_response_as_fallback() -> None:
    """课程清单证据接入响应（2026-12-14 用户裁决「课程清单证据可以接入响应」）。

    没有外部课程证据时，本地课程清单作为兜底进入响应，locator 带 `#course_list`。
    """
    index = _taxonomy_index()
    fetcher = _FakeFetcher(
        lambda job: FetchResult(200, _wiki_body(title=job.term, extract=_ZH_HEALTHY_EXTRACT, lang="zh"))
    )
    service = RetrievalService(fetcher, cache_size=0, taxonomy=index)
    result = _run(service.retrieve(DefinitionRequest(terms=["数学"], language="zh")))

    item = result.results[0]
    course = [e for e in item.evidence if (e.locator or "").endswith("#course_list")]
    assert course, "无外部课程证据时，本地课程清单应作为兜底证据进响应"
    assert course[0].source_type == "local_taxonomy"
    assert "下级条目：" in course[0].excerpt
    assert any("local_source:" in reason and "#course_list" in reason for reason in item.reasons)


def test_external_course_evidence_suppresses_local_course_list() -> None:
    """有外部课程证据时不输出本地清单（用户裁决：课程清单优先外部顶尖高校）。"""
    mod = importlib.import_module("qed_engine.services.retrieval")
    base = dict(
        term="数学",
        title="数学",
        language="zh",
        source_type="course_catalog",
        institution="MIT OCW",
        url="https://ocw.mit.edu/courses/18-01sc",
        excerpt="课程清单占位正文。",
        fetched_at="2026-12-14T00:00:00Z",
        revision="",
        content_sha256="0" * 64,
        license="unknown",
        matched_term="数学",
    )
    external = mod.DefinitionEvidence(
        **{**base, "source_id": "mit-ocw", "locator": "18.01SC#course_list"}
    )
    local = mod.DefinitionEvidence(
        **{**base, "source_id": "local-gbt13745", "locator": "110#course_list"}
    )

    assert mod.has_external_course_evidence([external]) is True
    assert mod.has_external_course_evidence([local]) is False
    assert mod.has_external_course_evidence([local, external]) is True
    assert mod.has_external_course_evidence([]) is False
    # 领域用途的外部证据不算「课程证据」，不抑制本地清单
    domain_only = mod.DefinitionEvidence(
        **{**base, "source_id": "mit-ocw", "locator": "18.01SC#domain"}
    )
    assert mod.has_external_course_evidence([domain_only]) is False


def test_local_taxonomy_absent_leaves_retrieval_unchanged() -> None:
    """未注入索引（如数据根未就位）时行为不变：只出网络证据。"""
    fetcher = _FakeFetcher(
        lambda job: FetchResult(200, _wiki_body(title="数学", extract=_ZH_HEALTHY_EXTRACT, lang="zh"))
    )
    result = _run(RetrievalService(fetcher, cache_size=0).retrieve(DefinitionRequest(terms=["数学"])))
    assert all(e.source_type != "local_taxonomy" for e in result.results[0].evidence)


def test_composite_term_retrieves_both_parts() -> None:
    """D5：数学（高等数学）两段都查——数学证据 + 高等数学证据。"""
    index = _taxonomy_index()

    def respond(job: SourceJob) -> FetchResult:
        if job.source_id != "wikipedia-zh":
            return FetchResult(404, b"")
        title = "高等数学" if job.term == "高等数学" else "数学"
        return FetchResult(200, _wiki_body(title=title, extract=_ZH_HEALTHY_EXTRACT, lang="zh"))

    fetcher = _FakeFetcher(respond)
    service = RetrievalService(fetcher, cache_size=0, taxonomy=index)
    result = _run(
        service.retrieve(DefinitionRequest(terms=["数学（高等数学）"], language="zh", limit=4))
    )
    item = result.results[0]
    assert item.term == "数学（高等数学）"
    assert any("composite_term" in reason for reason in item.reasons)
    # 两段都实际检索过
    fetched_terms = {job.term for job, _ in fetcher.calls}
    assert {"数学", "高等数学"} <= fetched_terms
    # 数学在本地表中，高等数学不在 → 记录该事实
    assert any("scope_not_in_local_taxonomy" in reason for reason in item.reasons)
    assert len(item.evidence) <= 4


def test_composite_scope_that_is_a_local_direction_emits_local_evidence() -> None:
    """D5 前半：范围是本地划分的方向时，给本地证据说明「这是本地的划分」。"""
    index = _taxonomy_index()
    fetcher = _FakeFetcher(
        lambda job: FetchResult(200, _wiki_body(title=job.term, extract=_ZH_HEALTHY_EXTRACT, lang="zh"))
    )
    service = RetrievalService(fetcher, cache_size=0, taxonomy=index)
    result = _run(
        service.retrieve(DefinitionRequest(terms=["数学（代数学）"], language="zh", limit=4))
    )
    item = result.results[0]
    assert any("scope_is_local_direction:代数学" in reason for reason in item.reasons)
    direction = [e for e in item.evidence if e.locator.endswith("#direction")]
    assert direction, "本地方向应产出 #direction 证据"
    assert "本地划分" in direction[0].excerpt
    assert "11021" in direction[0].excerpt


def test_excerpt_caps_follow_language_ratio() -> None:
    """用户 1:4 口径：中文 1000 字、英文 4000 字；显式传值时统一生效。"""
    service = RetrievalService(_FakeFetcher(lambda job: FetchResult(404, b"")))
    assert service._excerpt_cap("zh") == 1000
    assert service._excerpt_cap("en") == 4000
    override = RetrievalService(_FakeFetcher(lambda job: FetchResult(404, b"")), max_excerpt_chars=777)
    assert override._excerpt_cap("zh") == 777
    assert override._excerpt_cap("en") == 777


# ---------------------------------------------------------------------------
# N1+N2（2026-12-16）：用途分流 + 高校课程目录源（MIT OCW / Stanford ExploreCourses）
# ---------------------------------------------------------------------------

def _ocw_course_html(desc: str = "This course covers real analysis.") -> bytes:
    return (
        '<html><head><title>Real Analysis | Mathematics | MIT OpenCourseWare</title></head>'
        '<body><h4>Course Description</h4>'
        f'<div id="expanded-description" class="description">{desc}</div>'
        "</body></html>"
    ).encode()


def _ocw_syllabus_html(prereq: str = "18.02 Multivariable Calculus") -> bytes:
    return (
        '<html><head><title>Syllabus | Real Analysis | MIT OpenCourseWare</title></head>'
        '<body><h3 id="prerequisites">Prerequisites</h3>'
        f"<p>{prereq}</p>"
        '<h3 id="course-description">Course Description</h3><p>desc</p></body></html>'
    ).encode()


def _ocw_sitemap_xml() -> bytes:
    return (
        b"<urlset>"
        b"<url><loc>https://ocw.mit.edu/courses/18-100a-real-analysis-fall-2020/sitemap.xml</loc></url>"
        b"<url><loc>https://ocw.mit.edu/courses/18-06-linear-algebra-spring-2010/sitemap.xml</loc></url>"
        b"<url><loc>https://ocw.mit.edu/courses/14-01-principles-of-microeconomics-fall-2023/sitemap.xml</loc></url>"
        b"</urlset>"
    )


def _stanford_xml(subject: str, code: str, title: str, desc: str) -> bytes:
    return (
        f"<courses><course><subject>{subject}</subject><code>{code}</code>"
        f"<title>{title}</title><description>{desc}</description></course></courses>"
    ).encode()


def test_purpose_course_intro_dispatches_only_university_sources() -> None:
    """N2：course_intro 用途只派高校课程目录源，不派维基、不派本地表。"""
    import qed_engine.services.retrieval as mod

    jobs = mod._jobs_for("数学分析", "", "zh", purpose="course_intro")
    parsers = {j.parser for j in jobs}
    assert parsers <= {"mit-ocw", "stanford-courses"}, parsers
    assert all(j.source_id in {"mit-ocw", "stanford"} for j in jobs)
    assert all(j.authority_code == "A4.5" for j in jobs)


def test_purpose_domain_keeps_wikipedia_and_ignores_course_sources() -> None:
    import qed_engine.services.retrieval as mod

    jobs = mod._jobs_for("数学分析", "", "zh", purpose="domain")
    assert any(j.parser == "wikipedia" for j in jobs)
    assert not any(j.parser in {"mit-ocw", "mit-ocw-syllabus", "mit-ocw-sitemap"} for j in jobs)


def test_course_intro_returns_two_university_sources() -> None:
    def respond(job: SourceJob) -> FetchResult:
        if job.source_id == "mit-ocw":
            return FetchResult(200, _ocw_course_html())
        return FetchResult(
            200,
            _stanford_xml("MATH", "171", "Fundamental Concepts of Analysis",
                          "A more advanced version of Math 115. Prerequisite: Math 51."),
        )

    fetcher = _FakeFetcher(respond)
    result = _run(
        RetrievalService(fetcher).retrieve(
            DefinitionRequest(terms=["数学分析"], language="zh", purpose="course_intro")
        )
    )
    item = result.results[0]
    assert item.status == "ok"
    ids = {e.source_id for e in item.evidence}
    assert ids == {"mit-ocw", "stanford"}
    assert all(e.authority_code == "A4.5" for e in item.evidence)
    assert all(e.locator == "#course-description" for e in item.evidence)
    assert not any(e.source_id.startswith("local-") for e in item.evidence)


def test_course_prerequisite_extracts_prereq_only() -> None:
    def respond(job: SourceJob) -> FetchResult:
        if job.source_id == "mit-ocw":
            return FetchResult(200, _ocw_syllabus_html())
        return FetchResult(
            200,
            _stanford_xml("MATH", "175", "Elementary Functional Analysis",
                          "Linear operators on Hilbert space. Prerequisite: Math 115 or 171."),
        )

    result = _run(
        RetrievalService(_FakeFetcher(respond)).retrieve(
            DefinitionRequest(terms=["泛函分析"], language="zh", purpose="prerequisite")
        )
    )
    item = result.results[0]
    assert {e.source_id for e in item.evidence} == {"mit-ocw", "stanford"}
    assert all(e.locator == "#prerequisites" for e in item.evidence)
    stan = [e for e in item.evidence if e.source_id == "stanford"][0]
    assert "Prerequisite" in stan.excerpt
    assert "Hilbert space" not in stan.excerpt


def test_course_list_returns_two_university_lists() -> None:
    def respond(job: SourceJob) -> FetchResult:
        if job.source_id == "mit-ocw":
            return FetchResult(200, _ocw_sitemap_xml())
        return FetchResult(
            200,
            _stanford_xml("MATH", "51", "Linear Algebra", "Matrices and vector spaces."),
        )

    result = _run(
        RetrievalService(_FakeFetcher(respond)).retrieve(
            DefinitionRequest(terms=["数学"], language="zh", purpose="course_list")
        )
    )
    item = result.results[0]
    assert {e.source_id for e in item.evidence} == {"mit-ocw", "stanford"}
    assert all(e.locator == "#course_list" for e in item.evidence)
    mit = [e for e in item.evidence if e.source_id == "mit-ocw"][0]
    assert "18.100A" in mit.excerpt and "18.06" in mit.excerpt


def test_purpose_changes_cache_key() -> None:
    """同一术语不同用途不能命中同一缓存。"""
    service = RetrievalService(_FakeFetcher(lambda job: FetchResult(404, b"")), cache_size=10)
    a = DefinitionRequest(terms=["数学分析"], purpose="domain")
    b = DefinitionRequest(terms=["数学分析"], purpose="course_intro")
    assert service._cache_key("数学分析", a) != service._cache_key("数学分析", b)


def test_course_intro_has_no_evidence_when_source_missing() -> None:
    """未登记课程（无 slug）→ 不派任何源，返回 no_evidence（不瞎猜）。"""
    result = _run(
        RetrievalService(_FakeFetcher(lambda job: FetchResult(404, b""))).retrieve(
            DefinitionRequest(terms=["不存在的课程"], language="zh", purpose="course_intro")
        )
    )
    item = result.results[0]
    assert item.evidence == []
    assert item.status == "no_evidence"
