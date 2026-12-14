"""Limits of the public API.

The site has no login, so anybody can call these endpoints. A bad input must be
refused before the model runs, a slow run must not block the other requests, and
the caches must not grow without end.
"""

import asyncio
import threading

import httpx
import pytest
from fastapi.testclient import TestClient
from fastapi_cache import FastAPICache
from pydantic import SecretStr

from src.api import routes
from src.api.lever_keys import LEVER_KEYS
from src.config.settings import settings
from src.main import app
from src.utils.cache_backend import BoundedInMemoryBackend, create_redis_client
from src.utils.job_limiter import JobLimiter, TooManyJobs
from src.utils.json_body import gzip_json

RUN_MODEL = "/v1/run-model-clean-structure"


@pytest.fixture(autouse=True)
def empty_cache(monkeypatch):
    """Each test has its own memory cache and its own waiting line."""
    backend = BoundedInMemoryBackend(1024 * 1024)
    FastAPICache.reset()
    FastAPICache.init(backend, prefix="test")
    monkeypatch.setattr(routes, "jobs", JobLimiter(1, 1))
    yield backend
    FastAPICache.reset()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def no_model(monkeypatch):
    """Fail the test if a request reaches the model or the pickles."""

    def fail(*args, **kwargs):
        raise AssertionError("the model was called")

    for name in ("_run_model", "_read_lever_data", "_read_datamatrix"):
        monkeypatch.setattr(routes, name, fail)


def levers(level: int) -> str:
    return str(level) * len(LEVER_KEYS)


@pytest.mark.parametrize(
    "method, path",
    [
        ("GET", "/v1/run-model"),
        ("GET", "/debug-region"),
        ("GET", "/debug-sectors"),
        ("POST", "/reload-config"),
        ("GET", "/debug-cache"),
        ("GET", "/test-cache"),
        ("GET", "/redis-health"),
    ],
)
def test_removed_routes(client, method, path):
    assert client.request(method, path).status_code == 404


@pytest.mark.parametrize(
    "path, status_code",
    [
        (f"{RUN_MODEL}?levers=12", 400),
        (f"/v1/lever-data/{LEVER_KEYS[0]}?country=nope", 400),
        ("/v1/datamatrix/nope", 404),
    ],
)
def test_bad_input_is_refused(client, no_model, empty_cache, path, status_code):
    response = client.get(path)
    assert response.status_code == status_code
    assert response.json()["status"] == "error"
    assert "nope" not in response.text
    assert not empty_cache._store


def test_sector_of_another_profile_is_empty(client, no_model, empty_cache):
    """The frontend shows the tabs of every profile, they must not get an error."""
    response = client.get(f"{RUN_MODEL}?sector=nope")
    assert response.status_code == 200
    assert response.json() == {
        "status": "success",
        "sectors": [],
        "kpis": {},
        "data": {},
    }
    assert not empty_cache._store


@pytest.mark.parametrize(
    "path", ["lever_nope", f"{LEVER_KEYS[0]}?sector=nope"], ids=["lever", "sector"]
)
def test_unknown_lever_has_no_data(client, no_model, empty_cache, path):
    response = client.get(f"/v1/lever-data/{path}")
    assert response.status_code == 200
    assert response.json()["status"] == "unavailable"
    assert not empty_cache._store


def test_error_is_generic_and_not_cached(client, monkeypatch, empty_cache):
    def crash(*args):
        raise RuntimeError("/secret/path")

    monkeypatch.setattr(routes, "_run_model", crash)
    for _ in range(2):
        response = client.get(RUN_MODEL)
        assert response.status_code == 500
        assert "secret" not in response.text
    assert not empty_cache._store


@pytest.mark.skipif(not settings.ENABLE_CACHE, reason="the cache is off")
def test_same_run_comes_from_the_cache(client, monkeypatch):
    calls = []

    def fake_run(*args):
        calls.append(args)
        return gzip_json({"status": "success"})

    monkeypatch.setattr(routes, "_run_model", fake_run)
    # No levers means level 1 everywhere, and an empty sector means no sector
    for path in (RUN_MODEL, f"{RUN_MODEL}?levers={levers(1)}&sector="):
        assert client.get(path).json() == {"status": "success"}
    assert len(calls) == 1


@pytest.mark.parametrize("encoding", ["gzip", "identity"])
def test_body_with_and_without_gzip(client, monkeypatch, encoding):
    content = {"data": list(range(500_000))}
    monkeypatch.setattr(routes, "_run_model", lambda *args: gzip_json(content))
    response = client.get(RUN_MODEL, headers={"Accept-Encoding": encoding})
    assert response.json() == content
    assert response.headers.get("Content-Encoding", "identity") == encoding


def test_slow_run_does_not_block_and_full_line_gives_503(monkeypatch):
    release = threading.Event()

    def slow_run(*args):
        release.wait(10)
        return gzip_json({"status": "success"})

    monkeypatch.setattr(routes, "_run_model", slow_run)

    async def scenario():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as http:
            # One runs, one waits, and the third one is the same as the first
            runs = [
                asyncio.create_task(http.get(f"{RUN_MODEL}?levers={levers(level)}"))
                for level in (1, 2, 1)
            ]
            try:
                while len(routes.jobs._jobs) < 2:
                    await asyncio.sleep(0.01)
                health = await asyncio.wait_for(http.get("/health"), 2)
                refused = await asyncio.wait_for(
                    http.get(f"{RUN_MODEL}?levers={levers(3)}"), 2
                )
            finally:
                release.set()
            return health, refused, await asyncio.gather(*runs)

    health, refused, done = asyncio.run(scenario())
    assert health.status_code == 200
    assert refused.status_code == 503
    assert refused.headers["Retry-After"]
    assert [r.status_code for r in done] == [200, 200, 200]


def test_job_goes_on_when_the_visitor_leaves():
    release = threading.Event()
    limiter = JobLimiter(1, 0)

    async def scenario():
        visitor = asyncio.create_task(limiter.run(release.wait, 10))
        await asyncio.sleep(0.05)
        visitor.cancel()
        await asyncio.sleep(0)
        # The thread still works, so its place is still taken
        with pytest.raises(TooManyJobs):
            await limiter.run(str, 1)
        release.set()
        while limiter._jobs:
            await asyncio.sleep(0.01)
        assert await limiter.run(str, 1) == "1"

    asyncio.run(asyncio.wait_for(scenario(), 5))


def test_memory_cache_has_a_size_limit():
    async def scenario():
        backend = BoundedInMemoryBackend(100)
        for i in range(10):
            await backend.set(f"key{i}", b"x" * 40, 60)
        await backend.set("too big", b"x" * 101, 60)
        assert list(backend._store) == ["key8", "key9"]
        # An expired entry goes first, even if it is not the oldest
        await backend.set("key9", b"x" * 40, -10)
        await backend.set("key10", b"x" * 40, 60)
        assert list(backend._store) == ["key8", "key10"]

    asyncio.run(scenario())


@pytest.mark.parametrize(
    "password, sent", [(None, None), ("", None), ("p@ss/word#1", "p@ss/word#1")]
)
def test_redis_password(monkeypatch, password, sent):
    secret = None if password is None else SecretStr(password)
    monkeypatch.setattr(settings, "REDIS_PASSWORD", secret)
    options = create_redis_client().connection_pool.connection_kwargs
    assert options["password"] == sent
    assert "p@ss" not in repr(settings)
