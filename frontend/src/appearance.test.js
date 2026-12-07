import test from 'node:test';
import assert from 'node:assert/strict';
import {skyTheme,forecastPoints,forecastPath,uvPosition,measureForecastLayout} from './appearance.js';
test('weather themes map to weather code and day/night',()=>{assert.equal(skyTheme(0,1),'clear');assert.equal(skyTheme(2,1),'cloudy');assert.equal(skyTheme(95,1),'storm');assert.equal(skyTheme(71,1),'snow');assert.equal(skyTheme(0,0),'night');assert.equal(skyTheme(null,null),'cloudy');});
test('forecast points follow the actual temperatures and align to card centers',()=>{const p=forecastPoints([{high_c:30},{high_c:34},{high_c:28}]);assert.ok(p[1].y<p[0].y&&p[0].y<p[2].y);assert.equal(p[1].x,500);assert.match(forecastPath(p),/^M .* C /);});
test('missing highs create gaps, not invented values',()=>{const p=forecastPoints([{high_c:30},{high_c:null},{high_c:30}]);assert.equal(p[1],null);assert.equal(p[0].y,p[2].y);assert.equal((forecastPath(p).match(/M/g)||[]).length,2);assert.equal(forecastPath(forecastPoints([])),'');});

test('UV indicator follows category boundaries and clamps extremes',()=>{for(const [v,x] of [[0,0],[3,20],[6,40],[8,60],[11,80],[14,100],[25,100]])assert.equal(uvPosition(v),x);assert.equal(uvPosition(null),null);assert.equal(uvPosition(-1),null);assert.equal(uvPosition(NaN),null);});

test('measured plot geometry uses actual card centers including unequal gaps',()=>{
 const plot={getBoundingClientRect:()=>({left:100,width:1240,height:106})};
 const row={children:[{getBoundingClientRect:()=>({left:100,width:170})},{getBoundingClientRect:()=>({left:278,width:172})},{getBoundingClientRect:()=>({left:458,width:171})}]};
 const layout=measureForecastLayout(plot,row);
 assert.deepEqual(layout,{width:1240,height:106,centers:[85,264,443.5]});
 const p=forecastPoints([{high_c:34},{high_c:33.8},{high_c:34.1}],layout);
 assert.deepEqual(p.map(x=>x.x),layout.centers);
 assert.ok(p[2].y<p[0].y&&p[0].y<p[1].y);
 assert.ok(Math.max(...p.map(x=>x.y))-Math.min(...p.map(x=>x.y))<5);
});
test('layout handles a hidden plot and flat or missing temperatures',()=>{
 assert.equal(measureForecastLayout({getBoundingClientRect:()=>({width:0,height:0})},{children:[]}),null);
 const p=forecastPoints([{high_c:34},{high_c:null},{high_c:34}],{width:900,height:100,centers:[150,450,750]});
 assert.deepEqual(p,[{x:150,y:50},null,{x:750,y:50}]);
});
