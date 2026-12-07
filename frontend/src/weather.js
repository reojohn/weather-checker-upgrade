export function temperature(value, unit) {return value == null ? '—' : `${Math.round(unit === 'F' ? value * 9 / 5 + 32 : value)}°${unit}`;}
export function condition(code) {
  if (code == null) return ['—','Unavailable'];
  if (code === 0) return ['☀','Clear'];
  if (code === 1) return ['🌤','Mostly clear'];
  if (code === 2) return ['⛅','Partly cloudy'];
  if (code === 3) return ['☁','Overcast'];
  if ([45,48].includes(code)) return ['🌫','Fog'];
  if ([51,53,55,56,57].includes(code)) return ['🌦','Drizzle'];
  if ([61,63,65,66,67,80,81,82].includes(code)) return ['🌧','Rain'];
  if ([71,73,75,77,85,86].includes(code)) return ['❄','Snow'];
  if ([95,96,99].includes(code)) return ['⛈','Thunderstorm'];
  return ['☁','Unknown conditions'];
}
export function tip(c) {if (!c) return 'Select a location to get weather guidance.'; if ([95,96,99].includes(c.code)) return 'Thunderstorms are possible. Seek shelter if thunder is heard.'; if ([51,53,55,56,57,61,63,65,66,67,80,81,82].includes(c.code)) return 'Consider bringing an umbrella.'; if (c.temperature_c != null && c.temperature_c >= 32) return 'Stay hydrated and limit prolonged heat exposure.'; if (c.wind_kmh != null && c.wind_kmh >= 35) return 'Be cautious in exposed outdoor areas.'; return 'Check local conditions before heading out.';}
export function dateLabel(date) {return new Intl.DateTimeFormat('en',{weekday:'short',month:'short',day:'numeric',timeZone:'UTC'}).format(new Date(date+'T00:00:00Z'));}
export async function api(path, signal) {const base=(import.meta.env?.VITE_API_BASE_URL || '').replace(/\/$/,'');const res=await fetch(base+path,{signal,headers:{Accept:'application/json'}}); const data=await res.json(); if(!res.ok) throw new Error(typeof data.detail==='string'?data.detail:'Request failed. Please try again.'); return data;}
