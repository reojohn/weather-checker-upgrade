import React from 'react';
import Icon from './Icon.jsx';
import WeatherIcon from './WeatherIcon.jsx';
import {temperature,condition} from '../weather.js';
import {snapshotMetrics,snapshotTip} from '../snapshotView.js';
import {officialSummary} from '../advisoryView.js';
import './WeatherSnapshot.css';

export default function WeatherSnapshot({place,current,day,unit,busy,recommendations,official,onRecommendations,onAdvisories}){
 const metrics=snapshotMetrics(current,day,recommendations.snapshot?.aqi,unit);
 const advice=snapshotTip(recommendations.result,current);
 const status=officialSummary(official||{status:'unavailable',items:[]});
 return <section id="weather-snapshot" className="panel weather-snapshot" aria-label="Weather snapshot">
  <div className="section-head"><div><p className="eyebrow">AT A GLANCE</p><h2>Weather snapshot</h2></div><span className="section-icon"><Icon name="overview"/></span></div>
  <div className="snapshot-current"><div className="snapshot-location"><Icon name="pin" size={16}/><div><b>{place.name}</b><small>{place.country||'Selected coordinates'}</small></div></div><div className="snapshot-temperature">{current?.code!=null&&<WeatherIcon code={current.code} isDay={current.is_day} size={43}/>}<div><strong>{Number.isFinite(current?.temperature_c)?temperature(current.temperature_c,unit):'—'}</strong><small>{busy?'Updating…':condition(current?.code)[1]}</small></div></div></div>
  <div className="snapshot-metrics">{metrics.map(([icon,label,value])=><div key={label} className="snapshot-metric"><span><Icon name={icon} size={14}/>{label}</span><b>{value}</b></div>)}</div>
  <div className="snapshot-tip"><div><Icon name="sparkles" size={16}/><b>{advice.label}</b><button type="button" onClick={onRecommendations} aria-label="Open full smart recommendations">View guidance <Icon name="arrow" size={13}/></button></div><p>{advice.text}</p></div>
  <button className="snapshot-warning" type="button" onClick={onAdvisories}><Icon name="alert" size={17}/><span>{status}</span><Icon name="arrow" size={14}/></button>
 </section>;
}
