from datetime import datetime, timezone, timedelta
import asyncio
import httpx
from fastapi.testclient import TestClient
from app.main import app
from app.regional_advisories import parse_regional_html, regional_result, load_regional, REGIONS, BASE

NOW=datetime(2026,12,7,4,tzinfo=timezone.utc)
def html(body):
    return ('<html><div>Regional Forecast Issued At: 05:00 AM</div><div>Thunderstorm Warning 1</div>'+body+'</html>').encode()
def watch(date='07 December 2026', hour='10:00 AM', kind='Watch', likelihood='MORE', tag='MINPRSD'):
    return f'<div>Thunderstorm {kind} #{tag}</div><p>Issued at: {hour}, {date}</p><p>Thunderstorm is {likelihood} LIKELY to develop over #DavaoCity, #MisamisOriental within 12 hours.</p>'
def test_watch_and_name_mention():
    items=parse_regional_html(html(watch()),'minprsd',NOW)
    assert len(items)==1 and items[0]['type']=='watch'
    pages=[{'region':'Mindanao','url':BASE+'minprsd','status':'read','items':items}]
    result=regional_result(pages,NOW.isoformat(),NOW,'Davao City')
    assert result['items'][0]['name_mentioned'] is True
    assert regional_result(pages,'',NOW,'Cagayan de Oro')['items'][0]['name_mentioned'] is False
    assert not regional_result(pages,'',NOW+timedelta(hours=12))['items']
def test_stale_future_wrong_region_and_hidden_script():
    assert not parse_regional_html(html(watch(date='06 December 2026')),'minprsd',NOW)
    assert not parse_regional_html(html(watch(hour='10:00 PM')),'minprsd',NOW)
    assert not parse_regional_html(html(watch(tag='VISPRSD')),'minprsd',NOW)
    assert not parse_regional_html(html('<script>'+watch()+'</script>'),'minprsd',NOW)
def test_information_not_watch_and_no_fake_expiry():
    entries=parse_regional_html(html(watch(kind='Information',likelihood='LESS')),'minprsd',NOW)
    assert entries[0]['type']=='information' and 'severity' not in entries[0] and 'expires' not in entries[0]
    assert not parse_regional_html(html(watch().replace('within 12 hours.','soon.')),'minprsd',NOW)
def test_load_partial_and_bad_content():
    def respond(req):
        if str(req.url)==BASE+'minprsd': return httpx.Response(200,content=html(watch()),headers={'Content-Type':'text/html'})
        return httpx.Response(503)
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as c:
            pages=await load_regional(c,NOW)
            r=regional_result(pages,'',NOW)
            assert len(pages)==5 and r['status']=='partial' and len(r['items'])==1
    asyncio.run(run())
def test_endpoint_fallback_and_cache(monkeypatch):
    calls=[]
    async def fail(client): raise httpx.ConnectError('fixture')
    async def regional(client,now):
        calls.append(1)
        return [{'region':'Mindanao','url':BASE+'minprsd','status':'read','items':[]}]
    monkeypatch.setattr('app.advisories.load_feed',fail)
    monkeypatch.setattr('app.advisories.load_regional',regional)
    with TestClient(app) as c:
        url='/api/advisories?lat=8&lon=125&country=Philippines&place_name=Davao'
        result=c.get(url).json(); assert result['status']=='unavailable' and result['fallback']['status']=='read'
        assert result['fallback']['panahon']['status']=='link_only'
        assert c.get(url).status_code==200 and len(calls)==1
        assert 'fallback' not in c.get('/api/advisories?lat=40&lon=-74&country=United%20States').json()
