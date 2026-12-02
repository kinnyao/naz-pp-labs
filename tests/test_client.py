"""Тесты обращения к сервису метаданных (заготовка, без сети: respx)."""

import asyncio
from typing import Any

import httpx
import pytest
import respx

from src import client as service
from src.client import FOUND, fetch_work, parse_response
from src.criteria import Api

BASE = "http://service.test"
API = Api(
    base_url=BASE,
    mailto="test@example.org",
    timeout=1.0,
    attempts=3,
    backoff=0.0,  # в тестах повтор без задержки
    max_wait=0.0,
    concurrency=2,
)
WORK = {
    "DOI": "10.1/a",
    "title": ["Статья"],
    "issued": {"date-parts": [[2025]]},
}


def answer(code: int, **details: Any) -> httpx.Response:
    """Ответ сервиса с запросом (нужен для raise_for_status)."""
    request = httpx.Request("GET", f"{BASE}/works/10.1/a")
    return httpx.Response(code, request=request, **details)


def ok() -> httpx.Response:
    return answer(200, json={"status": "ok", "message": WORK})


def fetch(doi: str = "10.1/a") -> tuple[str, int]:
    with httpx.Client(base_url=BASE) as client:
        result = fetch_work(client, doi, API)
    return result.status, result.attempts


def test_parse_response_found() -> None:
    assert parse_response(ok()) == WORK


@respx.mock
def test_fetch_work_found() -> None:
    respx.get(f"{BASE}/works/10.1/a").mock(return_value=ok())
    assert fetch() == (FOUND, 1)


def test_missing_and_retryable() -> None:
    assert parse_response(answer(404)) is None
    for code in (429, 503):
        with pytest.raises(service.Retryable):
            parse_response(answer(code))


def test_delay() -> None:
    api = API.model_copy(update={"backoff": 0.5, "max_wait": 4.0})
    assert service.delay(api, None, 3) == 2
    assert service.delay(api, service.Retryable(429, 3), 1) == 3
    assert service.delay(api, service.Retryable(429, 10), 1) == 4


def test_transport_retries() -> None:
    calls = []

    def fail(req: httpx.Request) -> httpx.Response:
        calls.append(req)
        raise httpx.ConnectError("offline", request=req)

    with httpx.Client(transport=httpx.MockTransport(fail), base_url=BASE) as http:
        result = fetch_work(http, "a", API)
    assert (result.status, result.attempts, len(calls)) == (service.UNAVAILABLE, 3, 3)


def test_async_limit_and_order(monkeypatch: pytest.MonkeyPatch) -> None:
    active = peak = 0

    async def respond(req: httpx.Request) -> httpx.Response:
        nonlocal active, peak
        active += 1
        peak = max(active, peak)
        await asyncio.sleep(0.005)
        active -= 1
        if req.url.path.endswith("/a"):
            return httpx.Response(404)
        return httpx.Response(200, json={"message": WORK})

    def make_client(api: Api) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=api.base_url, transport=httpx.MockTransport(respond)
        )

    monkeypatch.setattr(service, "make_async_client", make_client)
    results = asyncio.run(service.fetch_all_async(["a", "b", "c", "d"], API))
    assert [r.doi for r in results] == ["a", "b", "c", "d"]
    assert peak == API.concurrency
