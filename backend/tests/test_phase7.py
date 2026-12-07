import asyncio
from types import SimpleNamespace
import httpx
from fastapi.testclient import TestClient
from app.main import app, lifespan, fetch, FORECAST_URL
from app.protection import RequestProtection, allowed_origins
from test_api import SAMPLE


def test_concurrent_provider_calls_and_cancelled_consumer():
    async def scenario():
        async with lifespan(app):
            calls=[]; started=asyncio.Event(); release=asyncio.Event()
            async def fake(url,params):
                calls.append(params); started.set(); await release.wait()
                return httpx.Response(200,json=SAMPLE,request=httpx.Request('GET',url))
            app.state.client.get=fake
            req=SimpleNamespace(app=app)
            first=asyncio.create_task(fetch(req,FORECAST_URL,{'latitude':1},with_timestamp=True))
            await started.wait()
            others=[asyncio.create_task(fetch(req,FORECAST_URL,{'latitude':1},with_timestamp=True)) for _ in range(9)]
            await asyncio.sleep(0); first.cancel()
            await asyncio.gather(first,return_exceptions=True); release.set()
            replies=await asyncio.gather(*others)
            assert len(calls)==1 and all(r==replies[0] for r in replies)
            assert await fetch(req,FORECAST_URL,{'latitude':1},with_timestamp=True)==replies[0]
            assert not app.state.inflight
    asyncio.run(scenario())


def test_cache_timestamp_is_original_provider_retrieval():
    async def fake(url,params):
        return httpx.Response(200,json=SAMPLE,request=httpx.Request('GET',url))
    with TestClient(app) as client:
        app.state.client.get=fake
        a=client.get('/api/weather?lat=1&lon=2').json()
        b=client.get('/api/weather?lat=1&lon=2').json()
        assert a['retrieved_at']==b['retrieved_at']
        assert client.get('/api/health').json()['release']=='7.0.0'


def test_api_headers_and_body_limit():
    with TestClient(app) as client:
        r=client.get('/api/health')
        assert r.headers['cache-control']=='no-store'
        assert r.headers['x-content-type-options']=='nosniff'
        assert r.headers['x-frame-options']=='DENY'
        r=client.post('/api/recommendations',content=b'x'*65537,headers={'Content-Type':'application/json'})
        assert r.status_code==413
        r=client.post('/api/recommendations',content=iter([b'x'*40000,b'y'*40000]),headers={'Content-Type':'application/json'})
        assert r.status_code==413


def test_rate_limit_and_bounded_state():
    gate=RequestProtection(None,requests_per_minute=2,global_per_minute=4,max_clients=2)
    assert gate.allow('a',0) and gate.allow('a',1) and not gate.allow('a',2)
    assert gate.allow('b',3) and gate.allow('c',4) and not gate.allow('d',5)
    assert len(gate.clients)==2
    assert gate.allow('a',60)


def test_http_rate_limit_with_retry_after():
    from starlette.applications import Starlette
    from starlette.routing import Route
    from starlette.responses import JSONResponse
    async def ok(req): return JSONResponse({'ok':True})
    mini=Starlette(routes=[Route('/api/weather',ok)])
    mini.add_middleware(RequestProtection,requests_per_minute=1)
    with TestClient(mini) as c:
        assert c.get('/api/weather').status_code==200
        r=c.get('/api/weather');assert r.status_code==429 and r.headers['retry-after']


def test_cors_explicit_only(monkeypatch):
    import pytest
    monkeypatch.setenv('WC_ALLOWED_ORIGINS','https://weather.example.com')
    assert 'https://weather.example.com' in allowed_origins()
    monkeypatch.setenv('WC_ALLOWED_ORIGINS','*')
    with pytest.raises(ValueError):allowed_origins()
    with TestClient(app) as client:
        r=client.get('/api/health',headers={'Origin':'https://untrusted.example'})
        assert 'access-control-allow-origin' not in r.headers
        r=client.get('/api/health',headers={'Origin':'http://127.0.0.1:5173'})
        assert r.headers['access-control-allow-origin']=='http://127.0.0.1:5173'
