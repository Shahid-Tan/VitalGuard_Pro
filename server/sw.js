const CACHE='vitalguard-v8-3-forest-ivory-theme-showcase-final';
const ASSETS=['/','/manifest.webmanifest','/icons/icon-192.png','/icons/icon-512.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(ASSETS)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('vitalguard-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url);
 if(e.request.method!=='GET'||u.origin!==self.location.origin||u.pathname.startsWith('/api/')||u.pathname==='/live'||u.pathname==='/hospital'||u.pathname==='/telemetry'||u.pathname==='/bench-gateway'||u.pathname==='/judge-demo'||u.pathname==='/quality-lab')return;
 if(e.request.mode==='navigate'){e.respondWith(fetch(e.request).then(r=>{if(r.ok&&u.pathname==='/')caches.open(CACHE).then(c=>c.put('/',r.clone()));return r}).catch(()=>u.pathname==='/'?caches.match('/').then(r=>r||Response.error()):Response.error()));return;}
 if(ASSETS.includes(u.pathname))e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request)));
});
