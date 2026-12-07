"""Deterministic planning guidance, not an official warning or safety assessment.
Inputs are the dashboard snapshot; this endpoint never fetches providers or stores data.
"""
from datetime import datetime, timedelta
from typing import Literal, Annotated
from fastapi import APIRouter
from pydantic import BaseModel, Field, ConfigDict

router = APIRouter()
Number = Annotated[float, Field(allow_inf_nan=False, ge=-200, le=10000)]
Wall = Annotated[str, Field(max_length=19, pattern=r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?$')]
class Conditions(BaseModel):
    model_config = ConfigDict(extra='ignore')
    time: Wall
    temperature_c: Number | None = None
    feels_like_c: Number | None = None
    code: int | None = None
    is_day: Literal[0,1] | None = None
    wind_kmh: Number | None = None
    wind_gust_kmh: Number | None = None
    rain_probability: Number | None = None
    precipitation_mm: Number | None = None
    uv_index: Number | None = None
    visibility_km: Number | None = None
class Daily(BaseModel):
    date: Annotated[str, Field(max_length=10, pattern=r'^\d{4}-\d{2}-\d{2}$')]
    code: int | None = None
    sunrise: Wall | None = None
    sunset: Wall | None = None
    rain_probability: Number | None = None
    uv_max: Number | None = None
class Snapshot(BaseModel):
    current: Conditions
    hourly: list[Conditions] = Field(default_factory=list,max_length=24)
    forecast: list[Daily] = Field(default_factory=list,max_length=7)
    now_local: Wall
    aqi: Annotated[float, Field(ge=0,le=10000,allow_inf_nan=False)] | None = None
    official_status: Literal['available','partial','unavailable','loading','unsupported'] = 'unavailable'
    confirmed_warning: bool = False
    uncertain_warning: bool = False
    regional_watch: bool = False

STORM={95,96,99}; RAIN={51,53,55,56,57,61,63,65,66,67,80,81,82}; SNOW={71,73,75,77,85,86}; FOG={45,48}; CLEAR={0,1,2,3}
KNOWN=STORM|RAIN|SNOW|FOG|CLEAR

def wall(value):
    try:
        parsed=datetime.fromisoformat(value)
        return parsed if 1900<=parsed.year<=2100 else None
    except (ValueError,TypeError): return None

def bounded(value,lo,hi):
    return value if value is not None and lo<=value<=hi else None

def ge(v,n): return v is not None and v>=n

def item(icon,title,detail,reason): return dict(icon=icon,title=title,detail=detail,reason=reason)

def recommend(s: Snapshot):
    c=s.current; now=wall(s.now_local); observed=wall(c.time)
    day=next((d for d in s.forecast if now and d.date==now.date().isoformat()),None)
    t=bounded(c.temperature_c,-90,65); feels=bounded(c.feels_like_c,-100,80)
    wind=bounded(c.wind_kmh,0,400); gust=bounded(c.wind_gust_kmh,0,500)
    uv=bounded(c.uv_index,0,50); peak=bounded(day.uv_max,0,50) if day else None
    rain=bounded(day.rain_probability,0,100) if day else None
    aq=s.aqi; storm=c.code in STORM or bool(day and day.code in STORM)
    wet=c.code in RAIN or ge(rain,50) or ge(c.precipitation_mm,.1)
    cold=t is not None and t<=10; hot=ge(feels,32) or ge(t,32)
    windy=ge(wind,35) or ge(gust,50); snow=c.code in SNOW; fog=c.code in FOG or (bounded(c.visibility_km,0,1000) is not None and c.visibility_km<1)
    stale=not now or not observed or abs((now-observed).total_seconds())>7200
    official=s.confirmed_warning or s.uncertain_warning or s.regional_watch
    caution=[]; advice=[]
    if s.confirmed_warning: caution.append('A current official warning covers the selected location. Read and follow the official instructions before making plans.')
    if s.uncertain_warning: caution.append('An official entry may be relevant but its timing or coverage is unconfirmed. Check the original bulletin before making plans.')
    if s.regional_watch: caution.append('A potentially relevant regional thunderstorm watch exists. Check the published areas; postpone exposed outdoor activities if storms threaten.')
    if storm: caution.append('Thunderstorms appear in current conditions or today’s forecast. If you hear thunder, seek a substantial building or enclosed metal-topped vehicle; wait at least 30 minutes after the last thunder.')
    if wet or storm: caution.append('Never walk or drive through floodwater. Check local road and flood information.')
    if hot: caution.append('Take shade and cooling breaks, drink water regularly and reduce strenuous activity during the heat.')
    if ge(aq,151): caution.append('Current modeled US AQI is unhealthy or worse. Reduce outdoor exertion; follow local air quality advice.')
    elif ge(aq,101): caution.append('Current modeled US AQI is unhealthy for sensitive groups or worse. Sensitive groups should reduce prolonged or heavy outdoor exertion.')
    elif ge(aq,51): caution.append('Current modeled US AQI is moderate. Unusually sensitive people may need to reduce prolonged outdoor exertion.')
    if windy: caution.append('Elevated modeled winds or gusts. Avoid exposed areas and secure loose objects if safe to do so.')
    if snow: caution.append('Snow or freezing conditions may affect paths and roads. Check local travel information.')
    if fog: caution.append('Low visibility is possible. Slow down when traveling and check local conditions.')
    if stale: caution.append('Current model time is missing, invalid or more than two hours from the selected location’s clock. Refresh before making plans.')
    if cold or snow: clothing='Wear warm layers and a weather-resistant outer layer.'; clothing_reason='Cold or snowy model conditions.'
    elif hot: clothing='Choose lightweight, breathable clothing.'; clothing_reason='Elevated temperature or apparent temperature.'
    elif t is None: clothing='Check the temperature before choosing clothing.'; clothing_reason='Temperature unavailable.'
    else: clothing='Dress for the temperature; bring a light layer if needed.'; clothing_reason='Current modeled temperature.'
    if wet or storm: clothing+=' Consider waterproof footwear.'
    advice.append(item('shirt','What to wear',clothing,clothing_reason))
    essentials=['water bottle']
    if (uv is not None and uv>=3) or ge(peak,3): essentials.extend(['sunscreen','hat','sunglasses'])
    if wet and not storm: essentials.extend(['umbrella or rain jacket','water-resistant bag'])
    elif storm: essentials.append('rain jacket for necessary travel; shelter takes priority')
    if cold or snow: essentials.append('warm outer layer')
    advice.append(item('bag','What to bring',', '.join(essentials).capitalize()+'.','Based on available temperature, UV and rain data.'))
    if ge(uv,3) or ge(peak,3): sun='Use shade, protective clothing, sunglasses and sunscreen. Limit direct exposure during higher UV hours.'
    elif uv is None and peak is None: sun='Check the UV index before prolonged outdoor activity.'
    else: sun='Keep sun protection in mind for prolonged exposure.'
    advice.append(item('sun','Sun protection',sun,'Current UV / today’s forecast peak.'))
    advice.append(item('drop','Stay comfortable','Drink water and take frequent cooling breaks.' if hot else 'Bring water and adjust activity to your comfort.','Apparent temperature and current conditions.'))
    missing=[]
    for name,value in [('temperature',t),('apparent temperature',feels),('wind',wind),('UV',uv),('rain probability',rain),('current US AQI',aq)]:
        if value is None: missing.append(name)
    if c.code not in KNOWN: missing.append('weather condition')
    if s.official_status!='available': missing.append('complete official warning coverage')
    # No reassuring label when material weather fields or official coverage are missing.
    critical=official or storm or ge(aq,151) or ge(feels,40) or ge(t,40) or snow or ge(wind,50) or ge(gust,65)
    concern=wet or hot or windy or ge(uv,6) or ge(aq,51) or cold or fog or ge(peak,8)
    if critical: status='unfavorable'; desc='Consider postponing exposed activity and check official guidance.'
    elif stale or missing: status='uncertain'; desc='Some important conditions or warning coverage cannot be verified.'
    elif concern: status='caution'; desc='Adjust timing, exposure and preparation to the modeled conditions.'
    else: status='favorable'; desc='Available model conditions are relatively favorable; verify local conditions first.'
    activity=[]
    for icon,title,extra in [('walk','Walking','Choose a sheltered or shaded route.'),('bike','Cycling','Check road conditions and avoid exposed routes.'),('exercise','Outdoor exercise','Reduce intensity or move indoors when conditions warrant.')]:
        local_status,local_desc=status,desc
        if not critical and icon=='exercise' and (ge(feels,35) or ge(t,35) or ge(aq,101) or ge(uv,8)):
            local_status='unfavorable'; local_desc='Consider indoor exercise or postponing strenuous activity.'
        elif not critical and icon=='bike' and (fog or windy or wet):
            local_status='caution' if status!='uncertain' else 'uncertain'; local_desc='Wet surfaces, wind or visibility may make cycling less suitable.'
        activity.append(dict(icon=icon,title=title,status=local_status,detail=local_desc+' '+extra))
    laundry_bad=official or storm or wet or snow or windy
    laundry_status='unfavorable' if laundry_bad else 'uncertain' if stale or rain is None or c.code not in KNOWN or wind is None or s.official_status!='available' else 'caution' if rain>=30 else 'favorable'
    activity.append(dict(icon='shirt',title='Laundry drying',status=laundry_status,detail='Use an indoor or covered drying area.' if laundry_bad else 'Check upcoming rain and wind before leaving laundry outside.'))
    travel_status='unfavorable' if official or storm or snow or ge(wind,50) else 'uncertain' if stale or c.code not in KNOWN or rain is None or wind is None or s.official_status!='available' else 'caution' if wet or fog or windy else 'favorable'
    activity.append(dict(icon='travel',title='Travel & commuting',status=travel_status,detail='Check official road, flood and transport updates. Avoid flooded roads. Weather data does not establish route safety.'))
    activity.append(dict(icon='home',title='Indoor alternatives',status='alternative',detail='Consider indoor activities in a suitable building, subject to official instructions.'))
    # Two contiguous FULL forecast hours, daytime only; do not extrapolate missing values.
    candidates=[]; slots=[]
    block=official or c.code in STORM or ge(aq,101) or stale or s.official_status=='loading'
    days={d.date:d for d in s.forecast}
    for h in s.hourly:
        when=wall(h.time); end=when+timedelta(hours=1) if when else None
        if not when or not now or when<now or when.minute or when.second: continue
        d=days.get(when.date().isoformat()); rise=wall(d.sunrise) if d else None; sunset=wall(d.sunset) if d else None
        ht=bounded(h.temperature_c,-90,65); hf=bounded(h.feels_like_c,-100,80); hu=bounded(h.uv_index,0,50); hr=bounded(h.rain_probability,0,100); hw=bounded(h.wind_kmh,0,400); hp=bounded(h.precipitation_mm,0,1000)
        complete=all(v is not None for v in (ht,hf,hu,hr,hw,hp)) and h.code in KNOWN and h.is_day is not None
        if not complete or not rise or not sunset or not d or d.code not in KNOWN: level='unknown'
        elif h.is_day==0 or when<rise or end>sunset: level='night'
        elif block or d.code in STORM or h.code not in CLEAR or not (12<=ht<=30 and 12<=hf<=31 and hu<3 and hr<=25 and hw<25 and hp==0): level='caution'
        else: level='lower'
        slots.append(dict(time=h.time,status=level))
        if level=='lower': candidates.append((when,hf,hu,hr,hw))
    windows=[]
    for a,b in zip(candidates,candidates[1:]):
        if b[0]-a[0]!=timedelta(hours=1): continue
        score=sum(x[2]*2+x[3]/10+x[4]/10+abs(x[1]-24)/3 for x in (a,b))
        windows.append((score,a[0],b[0]+timedelta(hours=1)))
    best=min(windows) if windows else None
    if block: window_note='No window suggested while a warning, relevant watch, thunderstorm, elevated AQI, pending warning check or stale data requires extra caution.'
    elif best: window_note='A lower-exposure weather-only window based on two consecutive modeled daylight hours. Future air quality and future official warnings are not evaluated.'
    else: window_note='No two-hour daylight window met the app’s conservative criteria, or necessary readings were missing.'
    return {'status':status,'summary':desc,'advice':advice,'precautions':caution,'activities':activity,'missing':missing,'slots':slots,'window':{'start':best[1].isoformat(timespec='minutes'),'end':best[2].isoformat(timespec='minutes')} if best else None,'window_note':window_note,'official_status':s.official_status,'evaluated_at':s.now_local,'weather_time':c.time}

@router.post('/api/recommendations')
async def recommendations(snapshot: Snapshot):
    return recommend(snapshot)
