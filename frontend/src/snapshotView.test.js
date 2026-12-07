import test from 'node:test';
import assert from 'node:assert/strict';
import {snapshotMetrics,snapshotTip} from './snapshotView.js';
test('snapshot preserves zeros and converts Celsius locally',()=>{
 const rows=snapshotMetrics({feels_like_c:30,humidity:0,wind_kmh:0,uv_index:0},{rain_probability:0},0,'F');
 assert.deepEqual(rows.map(r=>r[2]),['86°F','0%','0 km/h','0%','0','0']);
});
test('missing and invalid metrics do not appear as zero',()=>{
 assert.deepEqual(snapshotMetrics({feels_like_c:NaN},null,null,'C').map(r=>r[2]),Array(6).fill('—'));
});
test('smart tip prioritizes precautions from existing recommendation response',()=>{
 assert.deepEqual(snapshotTip({precautions:['Check official instructions.'],summary:'Other advice'},{code:0}),{label:'Smart tip',text:'Check official instructions.'});
 assert.equal(snapshotTip({precautions:[],summary:'Use caution'},null).text,'Use caution');
});
test('basic tip is clearly identified while recommendations are unavailable',()=>{
 assert.equal(snapshotTip(null,{code:95}).label,'Basic weather tip');
 assert.match(snapshotTip(null,null).text,/unavailable/);
});
