import test from 'node:test';
import assert from 'node:assert/strict';
import {localRegional,visibleRegional,officialSummary,officialHeroTitle} from './advisoryView.js';
import {cleanPlace} from './advanced.js';
const payload={status:'unavailable',items:[],fallback:{items:[{id:'city',relevance:'city'},{id:'province',relevance:'province'},{id:'region',relevance:'region'},{id:'other',relevance:'none'}]}};
test('local view excludes unrelated notices; nationwide retains all',()=>{assert.equal(localRegional(payload).length,3);assert.deepEqual(visibleRegional(payload.fallback,'local').map(x=>x.id),['city','province','region']);assert.equal(visibleRegional(payload.fallback,'nationwide').length,4);});
test('hero distinguishes regional relevance from confirmed warning and feed failure',()=>{assert.match(officialSummary(payload),/3 relevant regional notices/);assert.match(officialSummary(payload),/unconfirmed/);assert.equal(officialHeroTitle(payload,0),'Regional weather outlook');assert.equal(officialSummary({...payload,fallback:{items:[{relevance:'none'}]}}),'Official CAP feed unavailable');const matched={...payload,items:[{match:'matched',validity:'current'}]};assert.match(officialSummary(matched),/1 PAGASA warning entry covering location/);assert.equal(officialHeroTitle(matched,3),'1 official warning entry');});
test('saved locations keep geographic context',()=>{const p=cleanPlace({name:'Sibagat',country:'Philippines',region:'Caraga',province:'Agusan del Sur',latitude:8.8,longitude:125.7});assert.equal(p.region,'Caraga');assert.equal(p.province,'Agusan del Sur');});
