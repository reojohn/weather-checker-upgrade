from datetime import datetime, timezone, timedelta
from app.advisory_locations import context, relevance
from app.regional_advisories import regional_result, BASE


def match(area,name,lat=None,lon=None,region='',province=''):
    return relevance(area,context(name,lat,lon,region,province))


def test_catalog_city_and_regional_associations():
    assert match('Greater Metro Manila Area(Metro Manila, Bulacan, Rizal, Laguna and Cavite)','Manila',14.5995,120.9842)=='region'
    assert match('#DavaoOccidental, #DavaoDelSur, #DavaoCity','Davao',7.1907,125.4553)=='city'
    assert match('#MisamisOccidental, #MisamisOriental and #Camiguin','Cagayan de Oro',8.4542,124.6319)=='province'
    assert match('#Cebu, #Bohol','Cebu',10.3157,123.8854) in ('city','province')
    assert match('#Benguet','Baguio',16.4023,120.596)=='province'
    assert match('#AgusanDelSur','Sibagat',region='Caraga',province='Province of Agusan del Sur')=='province'
    assert match('Region XIII','Sibagat',region='Caraga')=='region'


def test_avoid_substring_and_unrelated_region_matches():
    assert match('#DavaoDelSur','Davao',7.1907,125.4553)=='none'
    assert match('#Quezon','Quezon City',14.676,121.0437)=='none'
    assert match('#Cagayan','Cagayan de Oro',8.4542,124.6319)=='none'
    assert match('#MisamisOriental','Current location',8.45,124.63,province='Misamis Oriental')=='none'
    assert match('#MisamisOriental','Near Cagayan de Oro',8.45,124.63)=='none'
    assert match('#MisamisOriental','Cagayan de Oro',15,121)=='none'
    assert match('#Palawan','Cebu',10.3157,123.8854)=='none'
    assert match('#DavaoCity','Davao City')=='city'
    assert match('#LasPinas','Las Piñas')=='city'


def test_cached_items_are_ranked_and_filtered_per_location():
    now=datetime.now(timezone.utc)
    def item(i,area):
        return {'id':i,'published_areas':area,'region':'Mindanao','type':'watch','issued_at':(now-timedelta(hours=1)).isoformat(),'outlook_end':(now+timedelta(hours=1)).isoformat()}
    pages=[{'region':'Mindanao','url':BASE+'minprsd','status':'read','items':[item('1','#DavaoCity'),item('2','#MisamisOriental')]}]
    a=regional_result(pages,now.isoformat(),now,'Davao',7.1907,125.4553)
    b=regional_result(pages,now.isoformat(),now,'Cagayan de Oro',8.4542,124.6319)
    assert a['local_count']==b['local_count']==1
    assert a['items'][0]['id']=='1' and b['items'][0]['id']=='2'
    assert len(a['items'])==len(b['items'])==2
    assert 'relevance' not in pages[0]['items'][0]
    assert regional_result(pages,'',now+timedelta(hours=2),'Davao')['local_count']==0


def test_endpoint_keeps_nationwide_data_and_recomputes_matches(monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    from app.advisories import parse_xml
    now=datetime.now(timezone.utc)
    issued=(now-timedelta(hours=1)).isoformat(); end=(now+timedelta(hours=2)).isoformat()
    node=parse_xml(f'''<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><identifier>fixture</identifier><sender>pagasa</sender><sent>{issued}</sent><status>Actual</status><msgType>Alert</msgType><scope>Public</scope><info><event>Fixture warning</event><expires>{end}</expires><area><polygon>14,120 14,122 16,122 16,120 14,120</polygon></area></info></alert>'''.encode())
    calls=[]
    async def cap(client): return [node],False
    async def regional(client,now):
        calls.append(1)
        def item(i,area): return {'id':i,'published_areas':area,'region':'Fixture','type':'watch','issued_at':issued,'outlook_end':end}
        return [{'region':'Fixture','url':BASE+'minprsd','status':'read','items':[item('a','Metro Manila'),item('b','#DavaoCity')]}]
    monkeypatch.setattr('app.advisories.load_feed',cap)
    monkeypatch.setattr('app.advisories.load_regional',regional)
    with TestClient(app) as client:
        a=client.get('/api/advisories',params={'lat':14.5995,'lon':120.9842,'country':'Philippines','place_name':'Manila'}).json()
        b=client.get('/api/advisories',params={'lat':7.1907,'lon':125.4553,'country':'Philippines','place_name':'Davao'}).json()
        assert a['items'][0]['match']=='matched' and b['items'][0]['match']=='other_area'
        assert a['fallback']['items'][0]['id']=='a' and b['fallback']['items'][0]['id']=='b'
        assert len(a['fallback']['items'])==len(b['fallback']['items'])==2 and len(calls)==1
