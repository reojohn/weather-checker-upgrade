"""Conservative text relevance, not an authoritative geographic coverage test.
Known catalog city associations describe geographic vicinity, not legal province
membership (several highly urbanized cities are administratively independent).
No new reverse-geocoding service or additional upstream requests are used.
"""
import re
import unicodedata
from .cities import CITIES

# Corresponds to the existing Philippine city catalog. Also usable for older
# saved places that predate administrative metadata. Coordinate check prevents
# applying associations to a different municipality with the same name.
CONTEXT = {
 'Manila': ('', 'Metro Manila'), 'Cebu': ('Cebu', 'Central Visayas'),
 'Davao': ('', 'Davao Region'), 'Baguio': ('Benguet', 'Cordillera Administrative Region'),
 'Iloilo': ('Iloilo', 'Western Visayas'), 'Cagayan de Oro': ('Misamis Oriental', 'Northern Mindanao'),
 'Zamboanga City': ('', 'Zamboanga Peninsula'), 'Taguig': ('', 'Metro Manila'),
 'Makati': ('', 'Metro Manila'), 'Pasig': ('', 'Metro Manila'),
 'Antipolo': ('Rizal', 'CALABARZON'), 'Bacolod': ('Negros Occidental', 'Negros Island Region'),
 'General Santos': ('South Cotabato', 'SOCCSKSARGEN'), 'Angeles City': ('Pampanga', 'Central Luzon'),
 'Lipa': ('Batangas', 'CALABARZON'), 'Caloocan': ('', 'Metro Manila'),
 'Las Piñas': ('', 'Metro Manila'), 'Muntinlupa': ('', 'Metro Manila'),
 'Quezon City': ('', 'Metro Manila'), 'Marikina': ('', 'Metro Manila'),
 'Parañaque': ('', 'Metro Manila'),
}
REGION_ALIASES = [
 ('Metro Manila','National Capital Region','NCR','Greater Metro Manila Area','Greater Metro Manila'),
 ('Cordillera Administrative Region','Cordillera','CAR'), ('Ilocos Region','Region I'),
 ('Cagayan Valley','Region II'), ('Central Luzon','Region III'), ('CALABARZON','Region IV-A'),
 ('MIMAROPA','Region IV-B'), ('Bicol Region','Region V'), ('Western Visayas','Region VI'),
 ('Central Visayas','Region VII'), ('Eastern Visayas','Region VIII'),
 ('Zamboanga Peninsula','Region IX'), ('Northern Mindanao','Region X'),
 ('Davao Region','Region XI'), ('SOCCSKSARGEN','Region XII'), ('Caraga','Region XIII'),
 ('Bangsamoro Autonomous Region in Muslim Mindanao','BARMM'), ('Negros Island Region','NIR'),
]

def norm(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text.casefold()) if c.isalnum())

def city_aliases(name):
    name=name.strip()
    if not name or norm(name) in ('currentlocation','unknown') or name.casefold().startswith('near '):
        return set()
    base=re.sub(r'^city of\s+|\s+city$', '', name, flags=re.I).strip()
    # Do not turn Quezon City into Quezon (a different province), or Davao
    # City into a bare ambiguous province/region label. These are special below.
    aliases={norm(name),norm(base+' City'),norm('City of '+base)}
    if norm(base) not in {'quezon','davao','zamboanga'}:
        aliases.add(norm(base))
    if norm(base) in {'quezon','davao','zamboanga'}:
        aliases.discard(norm(base))
    return aliases-{''}

def region_aliases(name):
    n=norm(name)
    for group in REGION_ALIASES:
        aliases={norm(x) for x in group}
        if n in aliases: return aliases
    # Unknown region names may be used only as an exact listed area.
    return {n} if n else set()

def context(name,lat=None,lon=None,region='',province=''):
    city=city_aliases(name)
    for catalog_name,y,x in CITIES:
        if city & city_aliases(catalog_name) and lat is not None and lon is not None and abs(lat-y)<=.12 and abs(lon-x)<=.12:
            known_province,known_region=CONTEXT[catalog_name]
            # Catalog association is geographic, not a verified warning boundary.
            province=province or known_province
            region=region or known_region
            break
    # Provider may return 'Province of X' or 'X Province'. Do not guess a
    # province from a region name, a nearby GPS label, or a PAGASA office name.
    p=re.sub(r'^province of\s+|\s+province$', '', province.strip(), flags=re.I)
    provincial={norm(p)}-{''}
    if not city: provincial=set();region=''
    return city,provincial,region_aliases(region)

def listed_areas(text):
    # Match complete list entries, not substrings: Davao del Sur is not Davao
    # City; Quezon Province is not Quezon City. Hashtags and compact spelling
    # are normalized. Qualifiers such as 'parts of' remain unrecognized.
    return {norm(re.sub(r'^province of\s+|\s+province$', '', x.strip().lstrip('#'), flags=re.I))
            for x in re.split(r'[,;()\n]|\s+and\s+|\s*&\s*',text,flags=re.I)}-{''}

def relevance(area, aliases):
    listed=listed_areas(area)
    for label, group in zip(('city','province','region'),aliases):
        if listed & group: return label
    return 'none'
