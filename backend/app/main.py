"""Weather Checker phase 5 API. All provider access stays server-side."""
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from time import monotonic
from collections import OrderedDict
import asyncio
import math
import re
import httpx
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware
from .protection import RequestProtection, allowed_origins
from .cities import CITIES
from .advisories import router as advisory_router
from .recommendations import router as recommendation_router

FORECAST_URL = 'https://api.open-meteo.com/v1/forecast'
SEARCH_URL = 'https://geocoding-api.open-meteo.com/v1/search'
TTL = 600
CACHE_LIMIT = 256
CURRENT = 'temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m,is_day,wind_direction_10m,wind_gusts_10m,surface_pressure,pressure_msl,cloud_cover,precipitation'
HOURLY = 'visibility,uv_index,apparent_temperature,temperature_2m,relative_humidity_2m,weather_code,is_day,precipitation_probability,precipitation,wind_speed_10m,dew_point_2m'
AQ_URL = 'https://air-quality-api.open-meteo.com/v1/air-quality'
AQ_FIELDS = ('us_aqi','pm2_5','pm10','ozone','carbon_monoxide','nitrogen_dioxide','sulphur_dioxide')
RADAR_URL = 'https://api.rainviewer.com/public/weather-maps.json'
DAILY = 'weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset,precipitation_probability_max,uv_index_max,precipitation_sum,wind_speed_10m_max'

@asynccontextmanager
async def lifespan(app):
    async with httpx.AsyncClient(timeout=httpx.Timeout(12.0, connect=5.0), limits=httpx.Limits(max_connections=12)) as client:
        app.state.client = client
        app.state.cache = OrderedDict()
        app.state.lock = asyncio.Lock()
        app.state.inflight = {}
        app.state.advisory_lock = asyncio.Lock()
        app.state.advisory_cache = None
        app.state.regional_advisory_lock = asyncio.Lock()
        app.state.regional_advisory_cache = None
        try:
            yield
        finally:
            tasks = list(app.state.inflight.values())
            for task in tasks: task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

app = FastAPI(title='Weather Checker API', version='5.0.0', lifespan=lifespan)
app.include_router(advisory_router)
app.include_router(recommendation_router)
app.add_middleware(GZipMiddleware, minimum_size=1024)
app.add_middleware(RequestProtection)
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins(), allow_methods=['GET','POST'], allow_headers=['Accept','Content-Type'], expose_headers=['Retry-After'])

async def _fetch_and_store(state, key, url, params, batch):
    try:
        response = await state.client.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        if batch:
            if not isinstance(data, list): raise ValueError('Invalid batch payload')
        elif not isinstance(data, dict) or data.get('error'):
            raise ValueError('Invalid provider payload')
        received = datetime.now(timezone.utc).isoformat()
        async with state.lock:
            state.cache[key] = (monotonic(), data, received)
            state.cache.move_to_end(key)
            while len(state.cache) > CACHE_LIMIT: state.cache.popitem(last=False)
        return data, received
    except httpx.TimeoutException:
        raise HTTPException(504, 'Weather provider timed out. Try again.') from None
    except (httpx.HTTPError, ValueError):
        raise HTTPException(502, 'Weather provider unavailable. Try again shortly.') from None
    finally:
        async with state.lock:
            state.inflight.pop(key, None)


def _observe_task(task):
    # Consume exceptions if all browser callers have disconnected.
    if not task.cancelled(): task.exception()


async def fetch(request, url, params, *, batch=False, with_timestamp=False):
    state = request.app.state
    key = (url, batch, tuple(sorted(params.items())))
    ttl = 300 if url == RADAR_URL else 86400 if url == SEARCH_URL else TTL
    async with state.lock:
        found = state.cache.get(key)
        if found and monotonic() - found[0] < ttl:
            state.cache.move_to_end(key)
            return (found[1], found[2]) if with_timestamp else found[1]
        task = state.inflight.get(key)
        if task is None:
            if len(state.inflight) >= 32:
                raise HTTPException(503, 'Weather service busy. Try again shortly.')
            task = asyncio.create_task(_fetch_and_store(state, key, url, params, batch))
            task.add_done_callback(_observe_task)
            state.inflight[key] = task
    # A cancelled browser request must not cancel another caller's shared fetch.
    data, received = await asyncio.shield(task)
    return (data, received) if with_timestamp else data

@app.get('/api/health')
async def health():
    return {'status':'ok','service':'weather-checker','version':'5.0.0','release':'7.0.0','provider':'Open-Meteo'}

@app.get('/api/locations')
async def locations(request: Request, q: str = Query(min_length=2, max_length=100)):
    q = ' '.join(q.split())
    if len(q) < 2:
        raise HTTPException(422, 'Enter at least two characters.')
    data = await fetch(request, SEARCH_URL, {'name':q,'count':8,'language':'en','format':'json'})
    try:
        return {'results':[{'id':x['id'],'name':x['name'],'region':x.get('admin1') or '', 'province':x.get('admin2') or '', 'country':x.get('country',''), 'latitude':x['latitude'],'longitude':x['longitude']} for x in data.get('results',[])]}
    except (KeyError, TypeError):
        raise HTTPException(502, 'Location provider returned incomplete data.') from None

def optional_at(mapping, name, index):
    values = mapping.get(name)
    return values[index] if isinstance(values, list) and index < len(values) else None

@app.get('/api/weather')
async def weather(request: Request, lat: float = Query(ge=-90,le=90), lon: float = Query(ge=-180,le=180)):
    data, retrieved_at = await fetch(request, FORECAST_URL, {'latitude':round(lat,4),'longitude':round(lon,4),'current':CURRENT,'daily':DAILY,'hourly':HOURLY,'timezone':'auto','forecast_days':7,'temperature_unit':'celsius','wind_speed_unit':'kmh'}, with_timestamp=True)
    try:
        current = data['current']; daily = data['daily']; hourly = data['hourly']
        hour = current['time'][:13]+':00'
        visibility = None
        uv = None
        dew = None
        if hour in hourly['time']:
            v = optional_at(hourly, 'visibility', hourly['time'].index(hour))
            visibility = v / 1000 if v is not None else None
            uv = optional_at(hourly, 'uv_index', hourly['time'].index(hour))
            dew = optional_at(hourly, 'dew_point_2m', hourly['time'].index(hour))
        forecast = [{'date':day,'code':daily['weather_code'][i],'high_c':daily['temperature_2m_max'][i],'low_c':daily['temperature_2m_min'][i],'sunrise':daily['sunrise'][i],'sunset':daily['sunset'][i],'rain_probability':daily['precipitation_probability_max'][i],'uv_max':optional_at(daily, 'uv_index_max', i),'precipitation_mm':optional_at(daily,'precipitation_sum',i),'wind_max_kmh':optional_at(daily,'wind_speed_10m_max',i)} for i,day in enumerate(daily['time'])]
        if not forecast:
            raise ValueError('Empty forecast')
        hours = hourly_forecast(hourly, hour)
        return {'hourly':hours,'provider':'Open-Meteo','timezone':data['timezone'],'utc_offset_seconds':data['utc_offset_seconds'],'current':{'time':current['time'],'temperature_c':current['temperature_2m'],'feels_like_c':current['apparent_temperature'],'humidity':current['relative_humidity_2m'],'wind_kmh':current['wind_speed_10m'],'code':current['weather_code'],'is_day':current['is_day'],'visibility_km':visibility,'uv_index':uv,'uv_time':hour if uv is not None else None,'dew_point_c':dew,'wind_direction_deg':current.get('wind_direction_10m'),'wind_gust_kmh':current.get('wind_gusts_10m'),'surface_pressure_hpa':current.get('surface_pressure'),'sea_level_pressure_hpa':current.get('pressure_msl'),'cloud_cover':current.get('cloud_cover'),'precipitation_mm':current.get('precipitation')},'forecast':forecast,'alerts':{'status':'unsupported','items':[]},'retrieved_at':retrieved_at}
    except (KeyError, TypeError, ValueError, IndexError):
        raise HTTPException(502, 'Weather provider returned incomplete data.') from None


@app.get('/api/cities')
async def city_previews(request: Request, group: str = Query(pattern='^(primary|more)$')):
    """One bounded provider batch per group; no arbitrary batch coordinates."""
    cities = CITIES[:6] if group == 'primary' else CITIES[6:]
    params = {'latitude':','.join(str(c[1]) for c in cities),
              'longitude':','.join(str(c[2]) for c in cities),
              'current':'temperature_2m,weather_code,is_day', 'timezone':'Asia/Manila',
              'forecast_days':1,'temperature_unit':'celsius'}
    data = await fetch(request, FORECAST_URL, params, batch=True)
    if len(data) != len(cities):
        raise HTTPException(502, 'City weather provider returned an incomplete batch.')
    rows = []
    for index, (name, lat, lon) in enumerate(cities):
        item = data[index]
        # The provider returns locations in request order; location_id, if supplied,
        # must agree. Avoid assigning weather to the wrong city.
        row = {'name':name,'latitude':lat,'longitude':lon,'country':'Philippines'}
        try:
            if item.get('error') or item.get('location_id', index) != index:
                raise ValueError('Invalid city payload')
            current = item['current']
            temp, code = current['temperature_2m'], current['weather_code']
            if not isinstance(temp, (int,float)) or not isinstance(code, int):
                raise ValueError('Missing city conditions')
            row.update(status='ok',temperature_c=temp,code=code,is_day=current.get('is_day'),time=current['time'])
        except (KeyError, TypeError, ValueError, AttributeError):
            row.update(status='unavailable')
        rows.append(row)
    return {'provider':'Open-Meteo','group':group,'cities':rows}


def numeric(value):
    return value if isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) else None


def hourly_forecast(hourly, hour):
    fields = {'feels_like_c':'apparent_temperature','uv_index':'uv_index','temperature_c':'temperature_2m','humidity':'relative_humidity_2m','code':'weather_code','is_day':'is_day','rain_probability':'precipitation_probability','precipitation_mm':'precipitation','wind_kmh':'wind_speed_10m','dew_point_c':'dew_point_2m'}
    times = hourly.get('time', [])
    if not isinstance(times,list):
        return []
    rows = []
    for i,t in enumerate(times):
        if isinstance(t,str) and t >= hour:
            rows.append({'time':t, **{key:numeric(optional_at(hourly,field,i)) for key,field in fields.items()}})
            if len(rows)==24:
                break
    return rows


@app.get('/api/air-quality')
async def air_quality(request: Request, lat: float = Query(ge=-90,le=90), lon: float = Query(ge=-180,le=180)):
    data = await fetch(request,AQ_URL,{'latitude':round(lat,4),'longitude':round(lon,4),'current':','.join(AQ_FIELDS),'timezone':'auto'})
    current = data.get('current')
    if not isinstance(current,dict) or not isinstance(current.get('time'),str):
        raise HTTPException(502,'Air quality provider returned incomplete data.')
    return {'provider':'Open-Meteo / CAMS','timezone':data.get('timezone'),'time':current['time'],'values':{key:numeric(current.get(key)) for key in AQ_FIELDS}}


@app.get('/api/radar')
async def radar(request: Request):
    data = await fetch(request,RADAR_URL,{})
    if data.get('host') != 'https://tilecache.rainviewer.com':
        raise HTTPException(502,'Radar provider returned an unsupported tile host.')
    radar_data = data.get('radar')
    raw = radar_data.get('past',[]) if isinstance(radar_data,dict) else []
    if not isinstance(raw,list):
        raise HTTPException(502,'Radar timeline unavailable.')
    frames = []
    for f in raw:
        if not isinstance(f,dict): continue
        t,p = f.get('time'),f.get('path')
        if isinstance(t,int) and t>0 and isinstance(p,str) and re.fullmatch(r'/v2/radar/\d+',p):
            frames.append({'time':t,'path':p})
    frames = sorted({f['time']:f for f in frames}.values(),key=lambda f:f['time'])[-13:]
    if not frames:
        raise HTTPException(502,'No recent radar frames available.')
    return {'provider':'RainViewer','host':data['host'],'frames':frames,'generated':data.get('generated')}
