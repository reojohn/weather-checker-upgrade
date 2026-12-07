from copy import deepcopy
from fastapi.testclient import TestClient
from app.main import app
from app.recommendations import Snapshot, recommend

BASE={'now_local':'2026-12-07T09:15:00','current':{'time':'2026-12-07T09:00','code':1,'temperature_c':25,'feels_like_c':26,'wind_kmh':10,'uv_index':2},'forecast':[{'date':'2026-12-07','code':1,'rain_probability':10,'uv_max':4,'sunrise':'2026-12-07T06:00','sunset':'2026-12-07T18:00'}],'hourly':[{'time':f'2026-12-07T{h:02}:00','temperature_c':25,'feels_like_c':26,'uv_index':2,'rain_probability':10,'precipitation_mm':0,'wind_kmh':10,'code':1,'is_day':1} for h in (9,10,11,12)],'aqi':40,'official_status':'available'}
def run(**changes):
    x=deepcopy(BASE); x.update(changes); return recommend(Snapshot.model_validate(x))

def test_window_uses_future_contiguous_full_hours():
    r=run(); assert r['window']=={'start':'2026-12-07T10:00','end':'2026-12-07T12:00'}
    assert r['status']=='favorable'; assert len(r['slots'])==3
    hours=deepcopy(BASE['hourly']); hours.pop(2)
    assert run(hourly=hours)['window'] is None

def test_warnings_override_and_regional_not_confirmed():
    for key in ('confirmed_warning','uncertain_warning','regional_watch'):
        r=run(**{key:True}); assert r['status']=='unfavorable' and r['window'] is None
    assert 'potentially relevant' in ' '.join(run(regional_watch=True)['precautions']).lower()

def test_missing_and_unknown_warning_coverage():
    r=run(aqi=None,official_status='unavailable'); assert r['status']=='uncertain'
    assert 'current US AQI' in r['missing'] and 'complete official warning coverage' in r['missing']
    hours=deepcopy(BASE['hourly']); hours[2].pop('uv_index'); assert run(hourly=hours)['window'] is None
    assert run(now_local='2026-12-07T15:00')['window'] is None

def test_storm_and_air_quality_suppress_window():
    c={**BASE['current'],'code':95}; r=run(current=c); assert r['window'] is None and r['status']=='unfavorable'
    assert '30 minutes' in ' '.join(r['precautions'])
    assert run(aqi=120)['window'] is None
    assert run(aqi=160)['status']=='unfavorable'
    day={**BASE['forecast'][0],'code':95}; assert run(forecast=[day])['window'] is None

def test_rain_heat_uv_and_sunset():
    c={**BASE['current'],'code':61,'temperature_c':34,'feels_like_c':38,'uv_index':8}
    r=run(current=c); assert 'waterproof' in r['advice'][0]['detail']; assert 'sunscreen' in r['advice'][1]['detail']; assert r['status']=='caution'
    day={**BASE['forecast'][0],'sunset':'2026-12-07T11:30'}; assert run(forecast=[day])['window'] is None

def test_api_contract_and_bounds():
    with TestClient(app) as client:
        r=client.post('/api/recommendations',json=BASE); assert r.status_code==200 and r.json()['window']
        assert client.post('/api/recommendations',json={**BASE,'hourly':BASE['hourly']*7}).status_code==422
        assert client.post('/api/recommendations',json={**BASE,'aqi':-1}).status_code==422
        assert client.options('/api/recommendations',headers={'Origin':'http://localhost:5173','Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type'}).status_code==200
