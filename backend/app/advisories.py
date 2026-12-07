"""Read the WMO-registered PAGASA CAP feed. Never infer safety from silence."""
import asyncio
from datetime import datetime, timezone
from time import monotonic
from urllib.parse import urljoin, urlsplit
import math
import xml.etree.ElementTree as ET
import httpx
from fastapi import APIRouter, Query, Request
from .regional_advisories import load_regional, regional_result

router = APIRouter()
FEED = 'https://publicalert.pagasa.dost.gov.ph/feeds/'
HOST = 'publicalert.pagasa.dost.gov.ph'
CAP = 'urn:oasis:names:tc:emergency:cap:1.2'
MAX_BYTES = 2_000_000
MAX_LINKS = 40

def local(tag):
    return tag.rsplit('}', 1)[-1]

def children(node, name):
    return [x for x in node if local(x.tag) == name]

def value(node, name):
    return next((''.join(x.itertext()).strip() for x in children(node, name)), '')

def stamp(s):
    try:
        t = datetime.fromisoformat(s.replace('Z', '+00:00'))
        return t.astimezone(timezone.utc) if t.tzinfo else None
    except (ValueError, AttributeError):
        return None

def safe_url(raw, base=FEED):
    try:
        u = urlsplit(urljoin(base, raw))
        if u.scheme == 'https' and u.hostname == HOST and not u.username and not u.password and u.port in (None,443):
            return u.geturl()
    except ValueError:
        pass
    return None

def parse_xml(raw):
    # Reject DTD/entity declarations, including non-UTF8 encodings, before parsing.
    text = raw.decode('utf-8-sig')
    if len(raw) > MAX_BYTES or '\x00' in text or '<!DOCTYPE' in text.upper() or '<!ENTITY' in text.upper():
        raise ValueError('Unsupported XML')
    return ET.fromstring(text)

async def download(client, url):
    if not safe_url(url):
        raise ValueError('Untrusted CAP URL')
    async with client.stream('GET', url, follow_redirects=False, headers={'Accept':'application/xml, application/rss+xml, application/atom+xml, text/xml', 'User-Agent':'WeatherChecker/5.5 (public CAP reader)'}) as response:
        response.raise_for_status()
        buf = bytearray()
        async for chunk in response.aiter_bytes():
            buf.extend(chunk)
            if len(buf)>MAX_BYTES:
                raise ValueError('CAP document too large')
        return parse_xml(bytes(buf))

def alert_nodes(root):
    return [x for x in root.iter() if x.tag in (f'{{{CAP}}}alert','{urn:oasis:names:tc:emergency:cap:1.1}alert')]

def feed_entries(root):
    embedded = alert_nodes(root)
    if embedded and local(root.tag)=='alert':
        return embedded, [], False
    if local(root.tag) not in ('rss','feed','RDF'):
        raise ValueError('Unexpected feed format')
    if local(root.tag)=='rss' and not children(root,'channel'):
        raise ValueError('Missing RSS channel')
    links = []; partial = False
    for item in (x for x in root.iter() if local(x.tag) in ('item','entry')):
        if alert_nodes(item):
            continue
        options=[]
        for x in item:
            if local(x.tag) in ('link','enclosure'):
                raw=x.get('href') or x.get('url') or (x.text or '').strip()
                if raw and x.get('rel','alternate') in ('alternate','enclosure','related'):
                    url=safe_url(raw)
                    if url: options.append((0 if 'cap' in x.get('type','') or url.lower().endswith('.xml') else 1,url))
        if options: links.append(min(options)[1])
        else: partial=True
    links=list(dict.fromkeys(links))
    return embedded,links[:MAX_LINKS],partial or len(links)>MAX_LINKS

async def load_feed(client):
    root=await download(client,FEED)
    nodes,links,partial=feed_entries(root)
    sem=asyncio.Semaphore(6)
    async def one(url):
        async with sem:
            try:
                result=alert_nodes(await download(client,url))
                return result or None
            except (httpx.HTTPError,ValueError,ET.ParseError):
                return None
    tasks=[asyncio.create_task(one(url)) for url in links]
    if tasks:
        try:
            done,pending=await asyncio.wait(tasks,timeout=12)
            for task in done:
                result=task.result()
                if result: nodes.extend(result)
                else: partial=True
            partial=partial or bool(pending)
        finally:
            for task in tasks:
                if not task.done(): task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)
    return nodes,partial

def coords(s):
    a,b=map(float,s.split(','))
    if not (-90<=a<=90 and -180<=b<=180): raise ValueError('Invalid coordinates')
    return a,b

def polygon_contains(points,lat,lon):
    inside=False
    for (y1,x1),(y2,x2) in zip(points,points[1:]+points[:1]):
        cross=(lon-x1)*(y2-y1)-(lat-y1)*(x2-x1)
        if abs(cross)<1e-9 and min(x1,x2)<=lon<=max(x1,x2) and min(y1,y2)<=lat<=max(y1,y2): return True
        if (y1>lat)!=(y2>lat) and lon<(x2-x1)*(lat-y1)/(y2-y1)+x1: inside=not inside
    return inside

def circle_contains(center,radius,lat,lon):
    a,b=map(math.radians,center); c,d=map(math.radians,(lat,lon))
    h=math.sin((c-a)/2)**2+math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2
    return 12742*math.asin(math.sqrt(min(1,max(0,h))))<=radius

def match_areas(areas,lat,lon):
    uncertain=not areas
    for area in areas:
        shapes=children(area,'polygon')+children(area,'circle')
        if not shapes: uncertain=True
        for shape in shapes:
            try:
                raw=(shape.text or '').split()
                if local(shape.tag)=='polygon':
                    pts=[coords(p) for p in raw]
                    if len(pts)<4 or pts[0]!=pts[-1]: raise ValueError('Invalid polygon')
                    if polygon_contains(pts[:-1],lat,lon): return 'matched'
                else:
                    if len(raw)!=2: raise ValueError('Invalid circle')
                    radius=float(raw[1]);
                    if not math.isfinite(radius) or radius<0: raise ValueError('Invalid radius')
                    if circle_contains(coords(raw[0]),radius,lat,lon): return 'matched'
            except (ValueError,OverflowError): uncertain=True
    return 'uncertain' if uncertain else 'other_area'

def select_alerts(nodes,lat,lon,now):
    # CAP updates/cancellations reference sender, identifier and sent timestamp.
    records={}; partial=False
    for n in nodes:
        if value(n,'status')!='Actual' or value(n,'scope')!='Public': continue
        kind=value(n,'msgType')
        if kind not in ('Alert','Update','Cancel'): continue
        key=(value(n,'sender'),value(n,'identifier'),value(n,'sent'))
        sent=stamp(key[2])
        if not all(key) or sent is None or sent>now:
            partial=True; continue
        records[key]=n
    superseded=set()
    for n in records.values():
        if value(n,'msgType') in ('Update','Cancel'):
            for ref in value(n,'references').split():
                fields=tuple(ref.split(','))
                if len(fields)==3 and fields[0]==value(n,'sender'): superseded.add(fields)
                else: partial=True
    items=[]
    for key,n in records.items():
        if key in superseded or value(n,'msgType')=='Cancel': continue
        infos=children(n,'info')
        english=[i for i in infos if not value(i,'language') or value(i,'language').lower().startswith('en')]
        if not infos: partial=True
        for index,info in enumerate(english or infos):
            expires=stamp(value(info,'expires'))
            start=stamp(value(info,'effective')) or stamp(key[2]); onset=stamp(value(info,'onset'))
            if expires and expires<=now: continue
            validity='unknown' if not expires or not start else 'upcoming' if max(start,onset or start)>now else 'current'
            if validity=='unknown': partial=True
            areas=children(info,'area'); match=match_areas(areas,lat,lon)
            items.append({'id':f'{key[0]}:{key[1]}:{key[2]}:{index}','event':value(info,'event'),'headline':value(info,'headline') or value(info,'event') or 'PAGASA bulletin','severity':value(info,'severity'),'urgency':value(info,'urgency'),'certainty':value(info,'certainty'),'sent':key[2],'expires':value(info,'expires'),'effective':value(info,'effective'),'onset':value(info,'onset'),'validity':validity,'match':match,'areas':[value(a,'areaDesc') for a in areas if value(a,'areaDesc')],'description':value(info,'description'),'instruction':value(info,'instruction')})
    items.sort(key=lambda a: (a['match']!='matched',a['validity']!='current',{'Extreme':0,'Severe':1,'Moderate':2,'Minor':3}.get(a['severity'],4),a['headline']))
    return items,partial

async def _cached_cap(state):
    async with state.advisory_lock:
        cached=state.advisory_cache
        if cached is None or monotonic()-cached[0] >= (300 if cached[1] is not None else 60):
            try:
                nodes,partial=await asyncio.wait_for(load_feed(state.client),timeout=26)
            except (httpx.HTTPError,ValueError,ET.ParseError,asyncio.TimeoutError):
                nodes,partial=None,True
            cached=(monotonic(),nodes,partial,datetime.now(timezone.utc).isoformat())
            state.advisory_cache=cached
    return cached


async def _cached_regional(state):
    async with state.regional_advisory_lock:
        cached=state.regional_advisory_cache
        if cached is None or monotonic()-cached[0]>=300:
            pages=await load_regional(state.client,datetime.now(timezone.utc))
            cached=(monotonic(),pages,datetime.now(timezone.utc).isoformat())
            state.regional_advisory_cache=cached
    return cached


@router.get('/api/advisories')
async def advisories(request:Request,lat:float=Query(ge=-90,le=90),lon:float=Query(ge=-180,le=180),country:str=Query('',max_length=100),timezone_name:str=Query('',max_length=100),place_name:str=Query('',max_length=100),region:str=Query('',max_length=100),province:str=Query('',max_length=100)):
    result={'source':'PAGASA','feed':FEED,'items':[],'checked_at':None}
    if country.casefold() not in ('philippines','ph','') or (not country and timezone_name!='Asia/Manila'):
        return {**result,'status':'unsupported'}
    state=request.app.state
    # The feeds are independent. A CAP timeout should not delay beginning the regional lookup.
    cap_cache, regional_cache = await asyncio.gather(_cached_cap(state), _cached_regional(state))
    _,nodes,partial,checked=cap_cache
    now=datetime.now(timezone.utc)
    items,parse_partial=select_alerts(nodes,lat,lon,now) if nodes is not None else ([],True)
    status='unavailable' if nodes is None else 'partial' if partial or parse_partial else 'available'
    result={**result,'status':status,'checked_at':checked,'items':items}
    _,pages,checked=regional_cache
    result['fallback']=regional_result(pages,checked,datetime.now(timezone.utc),place_name,lat,lon,region,province)
    return result
