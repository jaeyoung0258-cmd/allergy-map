// メニューや店舗のデータは毎回新しいものを取りに行く。
// 電波がないとき、4秒待っても届かないときは、前回保存したもので開く。
const VERSION = "v3";                  // 書体やアイコンを作り直したときも上げる
const SHELL = ["./", "index.html", "style.css", "app.js", "pics.js", "vendor/leaflet.js", "vendor/leaflet.css", "fonts/maru.css",
  "fonts/maru-500-core.woff2", "fonts/maru-700-core.woff2", "fonts/maru-900-head.woff2", "fonts/jua-name.woff2",
  "icons/icon-180.png", "icons/icon-192.png", "manifest.webmanifest", "data/menus.json", "data/stores.json"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== VERSION).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.endsWith(".woff2")) {          // 書体は変わらないので、一度取ったものを使う
    e.respondWith(caches.open(VERSION).then(async (cache) => {
      const hit = await cache.match(e.request);
      if (hit) return hit;
      const r = await fetch(e.request);
      if (r.ok) await cache.put(e.request, r.clone());
      return r;
    }));
    return;
  }
  const net = caches.open(VERSION).then(async (cache) => {
    const r = await fetch(e.request, { cache: "no-cache" });
    if (r.ok) await cache.put(e.request, r.clone());
    return r;
  });
  e.waitUntil(net.catch(() => {}));
  e.respondWith((async () => {
    const hit = await caches.match(e.request, { ignoreSearch: true });
    if (!hit) return net;
    return Promise.race([net, new Promise((ok) => setTimeout(ok, 4000, hit))]).catch(() => hit);
  })());
});
