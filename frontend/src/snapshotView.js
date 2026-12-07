import {temperature,tip} from './weather.js';
export function snapshotNumber(value,suffix=''){
 return Number.isFinite(value)?`${Math.round(value*10)/10}${suffix}`:'—';
}
export function snapshotMetrics(current,day,aqi,unit){
 return [
 ['thermo','Feels like',Number.isFinite(current?.feels_like_c)?temperature(current.feels_like_c,unit):'—'],
 ['drop','Humidity',snapshotNumber(current?.humidity,'%')],
 ['wind','Wind',snapshotNumber(current?.wind_kmh,' km/h')],
 ['cloud','Rain today',snapshotNumber(day?.rain_probability,'%')],
 ['sun','UV now',snapshotNumber(current?.uv_index)],
 ['wind','US AQI',snapshotNumber(aqi)]
 ];
}
export function snapshotTip(result,current){
 if(result){
  const first=result.precautions?.find(x=>typeof x==='string'&&x.trim());
  if(first)return {label:'Smart tip',text:first};
  if(result.summary)return {label:'Smart tip',text:result.summary};
 }
 return {label:'Basic weather tip',text:current?tip(current):'Weather guidance is unavailable until readings load.'};
}
