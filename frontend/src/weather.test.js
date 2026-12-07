import {test} from 'node:test';
import assert from 'node:assert/strict';
import {temperature,condition,tip,dateLabel} from './weather.js';
test('temperature conversion and missing data',()=>{assert.equal(temperature(0,'F'),'32°F');assert.equal(temperature(32,'C'),'32°C');assert.equal(temperature(null,'C'),'—');});
test('conditions are mapped without inventing unknown weather',()=>{assert.equal(condition(95)[1],'Thunderstorm');assert.equal(condition(null)[1],'Unavailable');assert.equal(condition(999)[1],'Unknown conditions');});
test('tips use Celsius consistently',()=>{assert.match(tip({code:0,temperature_c:33}),/hydrated/);assert.match(tip({code:95}),/Thunderstorms/);});
test('forecast date is not shifted by browser timezone',()=>{assert.match(dateLabel('2026-12-07'),/Mon/);});
