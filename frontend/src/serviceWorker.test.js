import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const source=readFileSync(new URL('../public/sw.js',import.meta.url),'utf8');
function harness(){
 const handlers={},deleted=[],stored=[];
 const offline=new Response('offline');
 const caches={open:async()=>({put:async(...args)=>stored.push(args)}),keys:async()=>['wc-offline-v5','wc-offline-v7','unrelated'],delete:async k=>deleted.push(k),match:async()=>offline};
 let claimed=false,fail=false;
 const self={location:{origin:'https://weather.test'},addEventListener:(n,fn)=>handlers[n]=fn,clients:{claim:async()=>{claimed=true}}};
 vm.runInNewContext(source,{self,caches,URL,Response,fetch:async()=>{if(fail)throw Error('offline');return new Response('network');}});
 const dispatch=(name,event={})=>{let p;handlers[name]({...event,waitUntil:v=>p=v,respondWith:v=>p=v});return p;};
 return {dispatch,deleted,stored,claimed:()=>claimed,offline:()=>{fail=true;}};
}
test('service worker only stores offline page and removes its own obsolete cache',async()=>{
 const h=harness();await h.dispatch('install');await h.dispatch('activate');assert.equal(h.stored.length,1);assert.equal(h.stored[0][0],'/offline.html');assert.deepEqual(h.deleted,['wc-offline-v5']);assert.equal(h.claimed(),true);
});
test('service worker does not intercept API, tiles, POST or assets',()=>{
 const h=harness();for(const [url,method,mode] of [['https://weather.test/api/weather','GET','navigate'],['https://weather.test/api','GET','navigate'],['https://tiles.test/tile','GET','navigate'],['https://weather.test/','POST','navigate'],['https://weather.test/sky.webp','GET','cors']])assert.equal(h.dispatch('fetch',{request:{url,method,mode}}),undefined);
});
test('offline navigation uses fallback only on network failure',async()=>{
 const h=harness(),request={url:'https://weather.test/',method:'GET',mode:'navigate'};assert.equal(await (await h.dispatch('fetch',{request})).text(),'network');h.offline();assert.equal(await (await h.dispatch('fetch',{request})).text(),'offline');
});
