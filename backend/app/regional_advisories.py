"""Conservative fallback for dated PAGASA regional thunderstorm outlooks.

HTML is not a complete alert feed. Never infer an all-clear or geographic
coverage from its silence. Only extract the explicitly timed text format
observed on the official regional pages; unknown formats stay link-only.
"""
import asyncio
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
import re
from hashlib import sha256
import httpx
from .advisory_locations import context, relevance

REGIONS = {
    'nlprsd': 'Northern Luzon', 'ncrprsd': 'National Capital Region',
    'slprsd': 'Southern Luzon', 'visprsd': 'Visayas', 'minprsd': 'Mindanao',
}
BASE = 'https://pagasa.dost.gov.ph/regional-forecast/'
PANAHON = 'https://panahon.gov.ph/'
PHT = timezone(timedelta(hours=8))
LIMIT = 2_000_000

class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip = 0
    def handle_starttag(self, tag, attrs):
        if tag in ('script','style','template','noscript'):
            self.skip += 1
        if not self.skip and tag in ('p','div','br','h1','h2','h3','h4','h5','h6','li','tr','td','section','article'):
            self.parts.append(' ')
    def handle_endtag(self, tag):
        if tag in ('script','style','template','noscript'):
            self.skip = max(0,self.skip-1)
        if not self.skip and tag in ('p','div','h1','h2','h3','h4','h5','h6','li','tr','td','section','article'):
            self.parts.append(' ')
    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)

# Observed public-page format: title, division tag, issued time, and a
# MORE/LESS LIKELY outlook with an explicitly stated number of hours.
# Keep this deliberately narrow: do not pick up menus, forecasts, old demo
# alerts, or unrelated timestamps farther down a page.
NOTICE = re.compile(
    r'\bThunderstorm\s+(Watch|Information)\s+#([A-Z_]+)\s+'
    r'Issued\s+at\s*:?\s*(\d{1,2}:\d{2}\s*[AP]M)\s*,?\s*'
    r'(\d{1,2})\s+([A-Za-z]+)\s*,?\s*(\d{4})\s+'
    r'(Thunderstorm\s+is\s+(MORE|LESS)\s+LIKELY\s+to\s+develop\s+over\s+'
    r'(.{1,1600}?)\s+within\s+(\d{1,2})\s+hours?\s*\.)', re.I)

def parse_regional_html(raw, code, now):
    if code not in REGIONS or len(raw)>LIMIT:
        raise ValueError('Unsupported regional page')
    parser = VisibleText()
    parser.feed(raw.decode('utf-8-sig'))
    text = ' '.join(''.join(parser.parts).split())
    # Verify page identity via actual regional content, not merely menu text.
    if 'Regional Forecast Issued At' not in text or 'Thunderstorm Warning' not in text:
        raise ValueError('Regional page format not recognized')
    notices = []
    for m in NOTICE.finditer(text):
        kind, tag, time, day, month, year, description, likelihood, area, hours = m.groups()
        if tag.replace('_','').lower()!=code or (kind.lower()=='watch')!=(likelihood.lower()=='more'):
            continue
        try:
            issued=datetime.strptime(f'{day} {month} {year} {time.upper()}', '%d %B %Y %I:%M %p').replace(tzinfo=PHT)
        except ValueError:
            continue
        hours=int(hours)
        if not 1<=hours<=24:
            continue
        end=issued+timedelta(hours=hours)
        if not issued<=now<end:
            continue
        # Preserve original named areas and notice wording; no severity guessed.
        # Outlook end is calculated from published wording, not official expiry.
        key=sha256(f'{code}|{issued.isoformat()}|{description}'.encode()).hexdigest()[:24]
        notices.append({'id':key,'source':'PAGASA regional page','region':REGIONS[code],
            'url':BASE+code,'headline':'Thunderstorm '+kind.title(),
            'issued_at':issued.isoformat(),'outlook_end':end.isoformat(),
            'description':description,'published_areas':area,'type':kind.lower()})
    return list({n['id']:n for n in notices}.values())

async def read_region(client,code,now):
    url=BASE+code
    try:
        async with client.stream('GET',url,follow_redirects=False,timeout=httpx.Timeout(7.0,connect=4.0),headers={'Accept':'text/html','User-Agent':'WeatherChecker/5.6 (regional bulletin reader)'}) as response:
            response.raise_for_status()
            if 'text/html' not in response.headers.get('content-type','').lower():
                raise ValueError('Not HTML')
            buf=bytearray()
            async for chunk in response.aiter_bytes():
                buf.extend(chunk)
                if len(buf)>LIMIT:
                    raise ValueError('Regional page too large')
        items=parse_regional_html(bytes(buf),code,now)
        return {'region':REGIONS[code],'url':url,'status':'read','items':items}
    except (httpx.HTTPError,ValueError,UnicodeError):
        return {'region':REGIONS[code],'url':url,'status':'unavailable','items':[]}

async def load_regional(client,now):
    # Five fixed, public source URLs only. No user-supplied URLs or redirects.
    async def bounded(code):
        try:
            return await asyncio.wait_for(read_region(client,code,now),timeout=9)
        except asyncio.TimeoutError:
            return {'region':REGIONS[code],'url':BASE+code,'status':'unavailable','items':[]}
    return await asyncio.gather(*(bounded(code) for code in REGIONS))

def regional_result(pages,checked_at,now,place_name='',lat=None,lon=None,region='',province=''):
    # Recheck expiry on every response; global cache stores source text only.
    aliases=context(place_name,lat,lon,region,province)
    items=[]
    for page in pages:
        for item in page['items']:
            if datetime.fromisoformat(item['issued_at'])<=now<datetime.fromisoformat(item['outlook_end']):
                match=relevance(item['published_areas'],aliases)
                items.append({**item,'name_mentioned':match=='city','relevance':match})
    order={'city':0,'province':1,'region':2,'none':3}
    items.sort(key=lambda x:(order[x['relevance']],x['type']!='watch',x['region'],x['id']))
    read=sum(p['status']=='read' for p in pages)
    return {'status':'partial' if 0<read<len(pages) else 'read' if read else 'unavailable',
            'checked_at':checked_at,'sources':[{'region':p['region'],'url':p['url'],'status':p['status']} for p in pages],
            'items':items,'local_count':sum(x['relevance']!='none' for x in items),
            'panahon':{'status':'link_only','url':PANAHON}}
