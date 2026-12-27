// メニューや店舗のデータは毎回新しいものを取りに行く。
// 電波がないとき、3秒待っても届かないときは、前回保存したもので開く。いちど待たされたら、しばらくは待たずに保存したものを使う
// （画面、プログラム、データと順に読むので、そのたびに待つと開くまでが長くなる）。届いた分は保存して、次に開くときに使う。
const VERSION = "v18";                  // 書体やアイコンを作り直したときも上げる
const WAIT = 3000, REST = 20000;
let weak = 0;                           // この時刻までは、電波が弱いとみなす
const SHELL = ["./", "index.html", "style.css", "app.js", "guide.js", "pics.js", "vendor/leaflet.js", "vendor/leaflet.css", "fonts/maru.css",
  "fonts/maru-500-ui.woff2", "fonts/maru-700-ui.woff2", "fonts/maru-900-ui.woff2", "fonts/maru-500-core.woff2", "fonts/maru-700-core.woff2", "fonts/maru-900-head.woff2", "fonts/jua-name.woff2",
  "icons/icon-180.png", "icons/icon-192.png", "manifest.webmanifest", "data/menus.json", "data/stores.json", "data/spots.json"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== VERSION).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  // 書体と、作った日の付いたデータ（お店の位置や場所の名前）は変わらないので、一度取ったものを使う
  if (url.pathname.endsWith(".woff2") || /\/data\/(spots\/|places)/.test(url.pathname)) {
    e.respondWith(caches.open(VERSION).then(async (cache) => {
      const hit = await cache.match(e.request);
      if (hit) return hit;
      try {
        const r = await fetch(e.request);
        if (r.ok) await cache.put(e.request, r.clone());
        return r;
      } catch (err) {                            // 電波がないときは、日付の古いものでも使う
        const old = await cache.match(e.request, { ignoreSearch: true });
        if (old) return old;
        throw err;
      }
    }));
    return;
  }
  const net = caches.open(VERSION).then(async (cache) => {
    const r = await fetch(e.request, { cache: "no-cache" });
    if (r.ok) await cache.put(e.request, r.clone());
    return r;
  });
  let done = false;
  e.waitUntil(net.then(() => { done = true; }, () => { done = true; }));
  e.respondWith((async () => {
    const hit = await caches.match(e.request, { ignoreSearch: true });
    if (!hit) return net;
    const wait = Date.now() < weak ? 0 : WAIT;
    const late = new Promise((ok) => setTimeout(() => {
      if (wait && !done) weak = Date.now() + REST;
      ok(hit);
    }, wait));
    return Promise.race([net, late]).catch(() => hit);
  })());
});
