import httpx
from fastapi.testclient import TestClient
from app.main import app

SAMPLE={'timezone':'Asia/Manila','utc_offset_seconds':28800,'current':{'time':'2026-12-07T10:15','temperature_2m':29,'apparent_temperature':33,'relative_humidity_2m':80,'wind_speed_10m':12,'weather_code':2,'is_day':1},'hourly':{'time':['2026-12-07T10:00'],'visibility':[10000]},'daily':{'time':['2026-12-07'],'weather_code':[2],'temperature_2m_max':[31],'temperature_2m_min':[25],'sunrise':['2026-12-07T06:00'],'sunset':['2026-12-07T17:30'],'precipitation_probability_max':[20]}}

def test_health_and_validation():
    with TestClient(app) as c:
        assert c.get('/api/health').json()['status']=='ok'
        assert c.get('/api/weather?lat=91&lon=120').status_code==422
        assert c.get('/api/locations?q=%20%20').status_code==422

def test_weather_and_cache():
    calls=[]
    async def fake(url,params):
        calls.append(params)
        return httpx.Response(200,json=SAMPLE,request=httpx.Request('GET',url))
    with TestClient(app) as c:
        app.state.client.get=fake
        for _ in range(2):
            r=c.get('/api/weather?lat=14.5995&lon=120.9842'); assert r.status_code==200
            d=r.json(); assert d['current']['visibility_km']==10; assert d['alerts']['status']=='unsupported'; assert d['forecast'][0]['date']=='2026-12-07'; assert d['timezone']=='Asia/Manila'
        assert len(calls)==1
        assert calls[0]['temperature_unit']=='celsius'

def test_location_search_and_no_matches():
    async def fake(url,params):
        payload={'results':[{'id':1,'name':'Manila','latitude':14.6,'longitude':120.98,'country':'Philippines'}]} if params['name']=='Manila' else {}
        return httpx.Response(200,json=payload,request=httpx.Request('GET',url))
    with TestClient(app) as c:
        app.state.client.get=fake
        assert c.get('/api/locations?q=Manila').json()['results'][0]['name']=='Manila'
        assert c.get('/api/locations?q=Unknown').json()=={'results':[]}

def test_provider_failure_and_timeout():
    async def failure(url,params):
        return httpx.Response(429,json={},request=httpx.Request('GET',url))
    async def timeout(url,params):
        raise httpx.ReadTimeout('timeout')
    with TestClient(app) as c:
        app.state.client.get=failure
        assert c.get('/api/weather?lat=1&lon=2').status_code==502
        app.state.client.get=timeout
        assert c.get('/api/weather?lat=1&lon=2').status_code==504

def test_incomplete_weather_not_fake_data():
    async def fake(url,params):
        return httpx.Response(200,json={},request=httpx.Request('GET',url))
    with TestClient(app) as c:
        app.state.client.get=fake
        assert c.get('/api/weather?lat=1&lon=2').status_code==502


def test_uv_fields_and_missing_values():
    from copy import deepcopy
    sample = deepcopy(SAMPLE)
    sample['hourly']['uv_index'] = [5.7]
    sample['daily']['uv_index_max'] = [9.1]
    async def fake(url, params):
        assert 'uv_index' in params['hourly']
        assert 'uv_index_max' in params['daily']
        return httpx.Response(200,json=sample,request=httpx.Request('GET',url))
    with TestClient(app) as c:
        app.state.client.get = fake
        d = c.get('/api/weather?lat=14&lon=120').json()
        assert d['current']['uv_index'] == 5.7
        assert d['current']['uv_time'] == '2026-12-07T10:00'
        assert d['forecast'][0]['uv_max'] == 9.1
        sample['hourly']['uv_index'] = []
        sample['daily']['uv_index_max'] = []
        d = c.get('/api/weather?lat=15&lon=120').json()
        assert d['current']['uv_index'] is None
        assert d['forecast'][0]['uv_max'] is None


def test_city_groups_cache_and_selection():
    from app.cities import CITIES
    calls = []
    async def fake(url, params):
        calls.append(params)
        n = len(params['latitude'].split(','))
        return httpx.Response(200,json=[{'location_id':i,'current':{'temperature_2m':25+i/10,'weather_code':2,'is_day':1,'time':'2026-12-07T10:15'}} for i in range(n)],request=httpx.Request('GET',url))
    with TestClient(app) as c:
        app.state.client.get = fake
        for group,expected in [('primary',CITIES[:6]),('more',CITIES[6:])]:
            for _ in range(2):
                r=c.get('/api/cities?group='+group); assert r.status_code==200
                rows=r.json()['cities']; assert [x['name'] for x in rows]==[x[0] for x in expected]
                assert all(x['status']=='ok' for x in rows)
        assert len(calls)==2
        assert c.get('/api/cities?group=all').status_code==422


def test_city_partial_failure_and_mismatched_batch():
    async def fake(url, params):
        n=len(params['latitude'].split(','))
        rows=[{'current':{'temperature_2m':29,'weather_code':0,'time':'2026-12-07T10:00'}} for _ in range(n)]
        rows[0]={'error':True}
        rows[1]['location_id']=99
        if n==15: rows.pop()
        return httpx.Response(200,json=rows,request=httpx.Request('GET',url))
    with TestClient(app) as c:
        app.state.client.get=fake
        d=c.get('/api/cities?group=primary').json()['cities']
        assert [x['status'] for x in d[:3]]==['unavailable','unavailable','ok']
        assert 'temperature_c' not in d[0]
        assert c.get('/api/cities?group=more').status_code==502


def test_phase5_hourly_and_metrics():
    import copy
    from datetime import datetime,timedelta
    sample=copy.deepcopy(SAMPLE)
    start=datetime(2026,12,7,0)
    sample['hourly']={'time':[(start+timedelta(hours=i)).isoformat(timespec='minutes') for i in range(48)],'temperature_2m':list(range(48)),'dew_point_2m':[23]*48,'precipitation_probability':[70]*48}
    sample['current']['wind_direction_10m']=180
    sample['current']['surface_pressure']=1005
    sample['daily']['precipitation_sum']=[12]
    async def fake(url,params):
        assert params['forecast_days']==7
        return httpx.Response(200,json=sample,request=httpx.Request('GET',url))
    with TestClient(app) as c:
        app.state.client.get=fake
        d=c.get('/api/weather?lat=1&lon=2').json()
        assert len(d['hourly'])==24 and d['hourly'][0]['time']=='2026-12-07T10:00'
        assert d['hourly'][0]['temperature_c']==10 and d['hourly'][0]['humidity'] is None
        assert d['current']['dew_point_c']==23 and d['current']['surface_pressure_hpa']==1005
        assert d['forecast'][0]['precipitation_mm']==12


def test_phase5_air_quality_independent_cache_and_missing():
    calls=[]
    async def fake(url,params):
        calls.append(url)
        return httpx.Response(200,json={'timezone':'Asia/Manila','current':{'time':'2026-12-07T10:00','us_aqi':52,'pm2_5':12.5,'pm10':None}},request=httpx.Request('GET',url))
    with TestClient(app) as c:
        app.state.client.get=fake
        for _ in range(2):
            d=c.get('/api/air-quality?lat=1&lon=2').json();assert d['values']['us_aqi']==52 and d['values']['pm10'] is None and d['values']['ozone'] is None
        assert len(calls)==1 and 'air-quality' in calls[0]
        assert c.get('/api/air-quality?lat=100&lon=2').status_code==422


def test_phase5_radar_safe_frames_and_no_nowcast():
    async def fake(url,params):
        return httpx.Response(200,json={'host':'https://tilecache.rainviewer.com','radar':{'past':[{'time':20,'path':'/v2/radar/20'},{'time':10,'path':'/v2/radar/10'},{'time':30,'path':'//unsafe'}],'nowcast':[{'time':40,'path':'/v2/radar/40'}]}},request=httpx.Request('GET',url))
    with TestClient(app) as c:
        app.state.client.get=fake
        d=c.get('/api/radar').json();assert [f['time'] for f in d['frames']]==[10,20]


def test_phase5_radar_invalid_host_and_aqi_failure():
    async def fake(url,params):
        return httpx.Response(200,json={'host':'https://other.invalid'},request=httpx.Request('GET',url))
    with TestClient(app) as c:
        app.state.client.get=fake
        assert c.get('/api/radar').status_code==502
        assert c.get('/api/air-quality?lat=1&lon=2').status_code==502
