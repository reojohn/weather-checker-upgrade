// Production-only offline page. No weather, map, radar or API data is cached.
const CACHE='wc-offline-v7';
self.addEventListener('install',event=>event.waitUntil((async()=>{
 const response=await fetch('/offline.html',{cache:'reload'});
 if(!response.ok)throw new Error('Offline page unavailable');
 await (await caches.open(CACHE)).put('/offline.html',response);
})()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{
 const keys=await caches.keys();await Promise.all(keys.filter(k=>k.startsWith('wc-offline-')&&k!==CACHE).map(k=>caches.delete(k)));
 await self.clients.claim();
})()));
self.addEventListener('fetch',event=>{
 const url=new URL(event.request.url);
 if(event.request.method!=='GET'||event.request.mode!=='navigate'||url.origin!==self.location.origin||url.pathname.startsWith('/api/')||url.pathname==='/api')return;
 event.respondWith(fetch(event.request).catch(async()=>await caches.match('/offline.html')||new Response('Weather Checker is offline. Reconnect to retrieve current weather.',{status:503,headers:{'Content-Type':'text/plain; charset=utf-8'}})));
});
