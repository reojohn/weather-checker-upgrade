from datetime import datetime,timezone,timedelta
import httpx
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.advisories import parse_xml,feed_entries,select_alerts,alert_nodes,safe_url,FEED
NOW=datetime(2026,12,7,4,tzinfo=timezone.utc)
SENT='2026-12-07T03:00:00+00:00'
EXP='2026-12-07T06:00:00+00:00'
def cap(id='one',kind='Alert',status='Actual',scope='Public',expires=EXP,area='<polygon>14,120 14,122 16,122 16,120 14,120</polygon>',refs='',onset=''):
    return f'''<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><identifier>{id}</identifier><sender>pagasa</sender><sent>{SENT}</sent><status>{status}</status><msgType>{kind}</msgType><scope>{scope}</scope><references>{refs}</references><info><language>en</language><event>Test rain</event><headline>Fixture warning</headline><severity>Severe</severity><urgency>Expected</urgency><certainty>Likely</certainty><onset>{onset}</onset><expires>{expires}</expires><area><areaDesc>Test area</areaDesc>{area}</area><instruction>Fixture instructions</instruction></info></alert>'''
def node(**kw): return parse_xml(cap(**kw).encode())
def test_polygon_match_and_outside():
    assert select_alerts([node()],14.6,121,NOW)[0][0]['match']=='matched'
    assert select_alerts([node()],8,125,NOW)[0][0]['match']=='other_area'
def test_circle_and_uncertain():
    assert select_alerts([node(area='<circle>14.6,121 10</circle>')],14.6,121,NOW)[0][0]['match']=='matched'
    assert select_alerts([node(area='')],14.6,121,NOW)[0][0]['match']=='uncertain'
def test_expired_and_nonpublic_and_test():
    assert not select_alerts([node(expires=SENT),node(id='two',status='Test'),node(id='three',scope='Private')],14,121,NOW)[0]
def test_cancel_and_update():
    ref=f'pagasa,one,{SENT}'
    assert not select_alerts([node(),node(id='cancel',kind='Cancel',refs=ref)],14,121,NOW)[0]
    items,_=select_alerts([node(),node(id='update',kind='Update',refs=ref)],14,121,NOW)
    assert len(items)==1 and ':update:' in items[0]['id']
def test_missing_expiry_and_future_onset():
    items,partial=select_alerts([node(expires=''),node(id='future',onset='2026-12-07T05:00:00Z')],14,121,NOW)
    assert partial and {a['validity'] for a in items}=={'upcoming','unknown'}
def test_safe_feed_urls_and_xml():
    assert not safe_url('http://publicalert.pagasa.dost.gov.ph/x')
    assert not safe_url('https://evil.example/x')
    with pytest.raises(ValueError): parse_xml(b'<!DOCTYPE foo [<!ENTITY x "oops">]><foo>&x;</foo>')
    root=parse_xml(b'<rss><channel><item><link>https://publicalert.pagasa.dost.gov.ph/cap/a.xml</link></item><item><link>https://evil.example/a.xml</link></item></channel></rss>')
    _,links,partial=feed_entries(root);assert len(links)==1 and partial
    with pytest.raises(ValueError): feed_entries(parse_xml(b'<html/>'))
def test_endpoint_cache_and_unavailable(monkeypatch):
    calls=[]
    async def no_regional(client,now): return []
    monkeypatch.setattr('app.advisories.load_regional',no_regional)
    async def fake(client):
        calls.append(1)
        return [],False
    monkeypatch.setattr('app.advisories.load_feed',fake)
    with TestClient(app) as c:
        url='/api/advisories?lat=14.6&lon=121&country=Philippines'
        assert c.get(url).json()['status']=='available'
        assert c.get(url).json()['items']==[]
        assert len(calls)==1
        assert c.get('/api/advisories?lat=40&lon=-74&country=United%20States').json()['status']=='unsupported'
        assert c.get('/api/advisories?lat=99&lon=121').status_code==422
        async def fail(client): raise httpx.ConnectError('fixture failure')
        monkeypatch.setattr('app.advisories.load_feed',fail);app.state.advisory_cache=None
        assert c.get(url).json()['status']=='unavailable'
def test_feed_fetch_with_mock_transport(monkeypatch):
    import asyncio
    from app.advisories import load_feed
    path='https://publicalert.pagasa.dost.gov.ph/cap/test.xml'
    def respond(req):
        if str(req.url)==FEED: return httpx.Response(200,text=f'<rss><channel><item><link>{path}</link></item></channel></rss>')
        if str(req.url)==path: return httpx.Response(200,text=cap())
        return httpx.Response(404)
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            nodes,partial=await load_feed(client); assert len(nodes)==1 and not partial
    asyncio.run(run())
