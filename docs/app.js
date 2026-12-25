"use strict";
{
  const APP = window.APP, PIC = window.PIC, GENRE = window.GENRE, LOGO = window.LOGO;
  const KEY = "allergy-map";
  const NUTS = ["くるみ", "カシューナッツ", "アーモンド", "マカダミアナッツ", "ピスタチオ"];
  // 公式の表に載っていないとき、店の単位で知らせるだけにする品目（ほかの品目は1品ずつ「注意」にする）
  const SOFT = ["アーモンド", "マカダミアナッツ", "ピスタチオ"];
  // 選ぶ画面の並び。上の8つは絵皿、ほかは文字だけ
  const MAIN = ["卵", "乳", "小麦", "そば", "落花生", "えび", "かに", "ナッツ類"];
  const OTHERS = [["魚介", ["さけ", "さば", "いか", "いくら", "あわび"]], ["肉", ["牛肉", "鶏肉", "豚肉"]],
    ["果物", ["りんご", "もも", "バナナ", "オレンジ", "キウイフルーツ"]], ["そのほか", ["大豆", "ごま", "やまいも", "ゼラチン"]]];
  const ORDER = ["卵", "乳", "小麦", "そば", "落花生", "えび", "かに", ...NUTS, "ごま", "大豆", "牛肉", "鶏肉", "豚肉", "さけ", "さば", "いか", "いくら", "あわび",
    "オレンジ", "キウイフルーツ", "バナナ", "もも", "りんご", "やまいも", "ゼラチン"];
  const WATER = [180, 227, 237], GREEN = [178, 226, 192], ROAD = [255, 226, 160];      // 地図の水・高速道路・国道の色
  const GENRES = [["all", "すべて"], ["f", "ファミレス"], ["s", "すし"], ["b", "バーガー・チキン"], ["d", "丼・麺・カレー"]];
  const GROUPS = [["k", "おこさま"], ["m", "食事"], ["s", "サイド"], ["w", "デザート"], ["d", "ドリンク"], ["c", "ソース・調味料"]];
  const WHY = {
    L: "製造ラインを共有", O: "揚げ油を共用", o: "揚げ油を共用しているかも", T: "調理器具を共用", S: "工場や店内で触れる可能性",
    F: "揚げ油の原料", Q: "原料に混ざっている可能性", N: "そばと同じ湯・器具", G: "種類のわからない魚介を使用",
  };
  const SAY = ["使っていない", "注意", "使っている"];
  const SHAPE = ['<circle cx="10" cy="10" r="6.6" fill="none" stroke="currentColor" stroke-width="3"/>',
    '<path d="M10 3.4 17.6 16.6H2.4z" fill="#ffc21a" stroke="#6b4a00" stroke-width="1.7" stroke-linejoin="round"/><path d="M10 8v4M10 14.2v.1" stroke="#4a3000" stroke-width="1.7" stroke-linecap="round"/>',
    '<path d="M4.8 4.8 15.2 15.2M15.2 4.8 4.8 15.2" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>'];
  const ICON = {
    close: '<path d="M5 5l14 14M19 5 5 19"/>',
    route: '<path d="M5 20v-8a4 4 0 0 1 4-4h10M14.5 3.5 19 8l-4.5 4.5"/>',
    out: '<path d="M13.5 5H19v5.5M19 5l-8.5 8.5M9.5 6H6.5A1.5 1.5 0 0 0 5 7.5v10A1.5 1.5 0 0 0 6.5 19h10a1.5 1.5 0 0 0 1.5-1.5v-3"/>',
    glass: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/>',
  };
  const PLACES = [["磐田駅", 34.7101, 137.8518], ["浜松駅", 34.7036, 137.7349], ["袋井駅", 34.7413, 137.9258], ["掛川駅", 34.7694, 138.0146]];
  const IOS = /iPhone|iPad|iPod/.test(navigator.userAgent) || (/Mac/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
  const CALM = matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---- 部品 ------------------------------------------------------------
  const $ = (s, r = document) => r.querySelector(s);
  const el = (tag, props = {}, ...kids) => {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
      if (v == null || v === false) continue;
      if (k === "on") for (const [e, f] of Object.entries(v)) n.addEventListener(e, f);
      else if (k in n && k !== "list") n[k] = v;
      else n.setAttribute(k, v);
    }
    n.append(...kids.flat().filter((x) => x != null && x !== false));
    return n;
  };
  const draw = (inner, box, attrs = 'aria-hidden="true"') => {      // このファイルに書いた図だけを渡す
    const t = document.createElement("template");
    t.innerHTML = `<svg viewBox="0 0 ${box} ${box}" ${attrs}>${inner}</svg>`;
    return t.content.firstChild;
  };
  const icon = (k) => draw(ICON[k], 24);
  const mark = (j) => draw(SHAPE[j], 20, `class="mk m${j}" role="img" aria-label="${SAY[j]}"`);      // 0=○ 1=△ 2=×
  const button = (props, ...kids) => el("button", { type: "button", ...props }, ...kids);

  // 横に送れるボタンの列。右に続きがあるあいだだけ端をぼかす
  const more = (row) => row.classList.toggle("more", row.scrollWidth - row.scrollLeft - row.clientWidth > 6);
  document.addEventListener("scroll", (e) => { if (e.target.classList && e.target.classList.contains("tabs")) more(e.target); }, true);

  // iPhoneの「文字サイズ」の設定に合わせる（標準が17px）。大きすぎると崩れるので上限を付ける
  if (IOS) {
    const t = el("span", { style: "font:-apple-system-body;position:absolute;visibility:hidden" }, "あ");
    document.body.append(t);
    const px = parseFloat(getComputedStyle(t).fontSize);
    t.remove();
    if (px) document.documentElement.style.fontSize = `${Math.min(24, Math.max(16, px))}px`;
  }

  // ---- 状態 ------------------------------------------------------------
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(KEY)) || {}; } catch { /* 保存領域が使えない環境 */ }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch { /* 同上 */ } };

  let D, S, BIT, SOFTBIT, mask = 0, stats = new Map();
  let origin = saved.origin || { lat: PLACES[0][1], lon: PLACES[0][2], label: PLACES[0][0] };
  let genre = "all", sort = "near", geoError = "", now = null, seeking = false;
  const picked = new Set(saved.sel || []);

  // ---- 判定 ------------------------------------------------------------
  const names = (bits) => ORDER.filter((a) => BIT[a] & bits);
  const label = (list) => {
    const all = NUTS.every((n) => list.includes(n));
    return [...ORDER.filter((n) => list.includes(n) && !(all && NUTS.includes(n))), ...(all ? ["ナッツ類"] : [])].join("・");
  };
  const brief = (list) => { const t = label(list).split("・"); return t.length > 4 ? `${t.slice(0, 3).join("・")}など${list.length}品目` : t.join("・"); };
  // 0=原材料に使っていない 1=混ざる可能性・情報なし 2=使っている
  function judge(r, c) {
    if (r.u & mask) return 2;
    let p = (r.x || 0) | (c.nocover & ~SOFTBIT);
    for (const k in r.p) p |= r.p[k];
    return p & mask ? 1 : 0;
  }
  function reasons(r, c) {
    const out = [];
    for (const k in r.p || {}) if (r.p[k] & mask) out.push(`${label(names(r.p[k] & mask))}：${WHY[k]}`);
    const none = ((r.x || 0) | (c.nocover & ~SOFTBIT)) & mask;
    if (none) out.push(`${label(names(none))}：公式の表に情報なし`);
    return out;
  }
  // 朝・ランチ・夜・金曜だけのメニューが、いま頼める時間か。店によって前後するので広めにとる
  function inTime(r) {
    const t = r.t || "", d = new Date(), h = d.getHours();
    if (t.includes("朝")) return h >= 4 && h < 11;
    if (t.includes("ランチ")) return h >= 10 && h < 18;
    if (t.includes("夜")) return h >= 16 || h < 5;
    return t.includes("金曜") ? d.getDay() === 5 : true;
  }
  // 種類ごとの品数。いま頼めない時間のメニューは数えない
  function stat(c) {
    if (stats.has(c.id)) return stats.get(c.id);
    const n = { m: [0, 0, 0], s: [0, 0, 0], k: [0, 0, 0], w: [0, 0, 0], d: [0, 0, 0], c: [0, 0, 0] };
    const meals = [new Set(), new Set()];      // 食事とおこさまの食事。同じ名前のものは1品と数える
    for (const r of c.menus) {
      if (!inTime(r)) continue;
      const j = judge(r, c);
      n[r.g][j]++;
      if (j < 2 && (r.g === "m" || r.g === "k")) meals[j].add(r.n);
    }
    [n.ok, n.care] = meals.map((x) => x.size);
    n.miss = names(c.nocover & mask);
    n.blind = (mask & ~c.nocover) === 0;      // 選んだ品目がひとつも表に載っていない店
    n.tone = n.blind ? "none" : n.ok ? "ok" : n.care ? "care" : "none";
    n.num = n.blind ? "?" : String(n.ok || n.care);
    stats.set(c.id, n);
    return n;
  }
  // 付いてくるソースやドレッシングがどれも食べられないとき「ソースなし」のように返す
  function without(r) {
    if (!r.w || !r.w.every((x) => x[1] & mask)) return "";
    return `${r.w.some((x) => /ドレッシング/.test(x[0])) ? "ドレッシング" : r.w.some((x) => /ソース/.test(x[0])) ? "ソース" : "添えもの"}なし`;
  }
  // 一覧に出す料理名。おこさまの食事があればそれを、なければふつうの食事を出す
  function kids(c) {
    return [...new Set(c.menus.filter((r) => r.g === "k" && inTime(r) && !judge(r, c)).map((r) => r.n.replace(/【低アレルゲン】|低アレルゲン|【離乳食】|[(（]ベビーフード[)）]/g, "").replace(/^(おこさま|お子様|お子さま|キッズ)/, "").trim()))];
  }
  // ふつうの食事。ソースなしで頼むものが多い店は、そのことを先に出す
  function dishes(c) {
    const ok = c.menus.filter((r) => r.g === "m" && inTime(r) && !judge(r, c)), dry = ok.filter(without);
    if (!ok.length) return ["", []];
    const tag = dry.length * 2 > ok.length ? without(dry[0]) : "", cut = (r) => /除く|含まず|含みません/.test(r.n);
    const list = tag ? dry : ok.filter((r) => !without(r));
    list.sort((a, b) => (b.a || 0) - (a.a || 0) || cut(a) - cut(b) || (a.t ? 1 : 0) - (b.t ? 1 : 0));
    return [tag, [...new Set(list.map((r) => r.n.replace(/[(（][^)）]*貫[)）]/g, "").trim()))]];
  }

  const inGenre = (c) => genre === "all" || c.genre === genre;
  function km(a, b) {
    const r = Math.PI / 180, x = (b.lon - a.lon) * r * Math.cos(((a.lat + b.lat) / 2) * r), y = (b.lat - a.lat) * r;
    return Math.sqrt(x * x + y * y) * 6371;
  }
  const kmText = (d) => (d < 1 ? `${Math.max(50, Math.round(d * 20) * 50)}m` : `${d.toFixed(1)}km`);
  const nearest = (c) => S.reduce((a, s) => { if (s.c !== c) return a; const d = km(origin, s); return !a || d < a[0] ? [d, s] : a; }, null);

  // ---- 画面の重なりと「戻る」 ----------------------------------------------
  // 画面の左端からのスワイプやブラウザの戻るで、開いているものを1枚ずつ閉じる
  const layers = [], NAV = window.top === window;
  if (NAV) history.replaceState({ n: 0 }, "");
  function push(close) {
    layers.push(close);
    if (NAV) history.pushState({ n: layers.length }, "");
  }
  function back() {
    if (!layers.length) return;
    if (NAV && history.state && history.state.n === layers.length) history.back();
    else layers.pop()(false);
  }
  addEventListener("popstate", (e) => {
    const n = (e.state && e.state.n) || 0;
    while (layers.length > n) layers.pop()(e.hasUAVisualTransition);     // 指で戻したときは画面が先に動いているので、動きを付けない
  });
  addEventListener("keydown", (e) => { if (e.key === "Escape") back(); });
  addEventListener("touchstart", () => {}, { passive: true });           // これがないとiPhoneで押した色（:active）が出ない

  // ---- シート ------------------------------------------------------------
  const HALF = 0.46;                                                     // 半分に開いたときの、上端の位置（画面の高さに対する割合）
  let W = 0, H = 0, foot = 0, edgeY = 0;
  const wide = () => W >= 700;
  const topY = () => $("#cut").offsetTop + $("#cut").offsetHeight + 8;
  function measure() {
    const a = $("#app"), p = el("div", { style: "position:absolute;visibility:hidden;padding-bottom:env(safe-area-inset-bottom,0px)" });
    a.append(p);
    foot = parseFloat(getComputedStyle(p).paddingBottom) || 0;
    p.remove();
    W = a.clientWidth;
    H = a.clientHeight;
  }
  measure();

  class Sheet {
    // stops: 止まる位置（上から順）。drop: いちばん下まで引いたときに呼ぶ
    constructor(node, stops, drop) {
      Object.assign(this, { node, stops, drop, at: "gone", y: H });
      node.addEventListener("touchstart", (e) => this.down(e), { passive: true });
      node.addEventListener("touchmove", (e) => this.move(e), { passive: false });
      node.addEventListener("touchend", () => this.up());
      node.addEventListener("touchcancel", () => this.up());
      node.addEventListener("wheel", (e) => { if (!wide() && this.at !== "full" && e.deltaY > 0) this.to("full"); }, { passive: true });
      node.addEventListener("pointerdown", (e) => this.mouse(e));
      node.addEventListener("click", (e) => { if (e.target.closest(".handle")) this.to(this.at === "full" ? "half" : this.at === "half" ? "full" : "half"); });
    }
    place(at) {
      if (at === "full") return topY();
      if (at === "half") return Math.round(H * HALF);
      if (at === "low") return H - $(".grab", this.node).offsetHeight - foot;
      return H + 30;
    }
    to(at, still) {
      const n = this.node;
      this.at = at;
      if (still) n.classList.add("drag");
      n.classList.toggle("full", at === "full");
      n.style.setProperty("--pad", wide() || at === "gone" ? "0px" : `${this.place(at)}px`);      // 画面の下に隠れるぶん、最後まで送れるようにする
      this.set(this.place(at), still);
      if (still) { n.getBoundingClientRect(); n.classList.remove("drag"); }
      const h = $(".handle", n);
      if (h) h.setAttribute("aria-label", at === "full" ? "一覧を縮める" : "一覧を広げる");
    }
    set(y, still) {
      this.y = y;
      this.node.style.setProperty("--y", `${y}px`);
      edge(still);
    }
    current() { return new DOMMatrixReadOnly(getComputedStyle(this.node).transform).m42; }

    down(e) {
      const t = e.touches[0];
      this.g = wide() || e.touches.length > 1 ? null : { x: t.clientX, y: t.clientY, list: e.target.closest(".scroll"), row: e.target.closest(".tabs"), way: "", track: [] };
    }
    move(e) {
      const g = this.g;
      if (!g || g.way === "list" || g.way === "side") return;
      const t = e.touches[0], dx = t.clientX - g.x, dy = t.clientY - g.y;
      if (!g.way) {
        if (Math.abs(dx) > 4 && Math.abs(dx) > Math.abs(dy)) { g.way = "side"; return; }
        if (g.row && Math.abs(dy) < 5) return;
        if (g.list && this.at === "full" && (dy < 0 || g.list.scrollTop > 0)) { g.way = "list"; return; }     // 広げきったあとは、ふつうに一覧を送る
        if (e.cancelable) e.preventDefault();
        if (Math.abs(dy) < 5) return;
        this.grab(t.clientY);
      }
      if (e.cancelable) e.preventDefault();
      this.drag(t.clientY, e.timeStamp);
    }
    up() {
      const g = this.g;
      this.g = null;
      if (g && g.way === "drag") this.settle(g);
    }
    mouse(e) {
      if (e.pointerType !== "mouse" || wide() || !e.target.closest(".grab") || e.target.closest("input, .tabs, .x")) return;
      this.g = { track: [] };
      const from = e.clientY;
      const mv = (m) => { if (!this.g) return; if (this.g.way !== "drag") { if (Math.abs(m.clientY - from) < 5) return; this.grab(m.clientY); } this.drag(m.clientY, m.timeStamp); };
      const end = () => { removeEventListener("pointermove", mv); removeEventListener("pointerup", end); this.up(); };
      addEventListener("pointermove", mv);
      addEventListener("pointerup", end);
    }
    grab(y) {
      Object.assign(this.g, { way: "drag", from: y, y0: this.current() });
      this.node.classList.add("drag");
    }
    drag(y, time) {
      const g = this.g, top = this.place("full");
      let v = g.y0 + y - g.from;
      if (v < top) v = top - (top - v) * 0.2;
      this.set(v, true);
      g.track.push([time, y]);
      if (g.track.length > 6) g.track.shift();
    }
    settle(g) {
      const a = g.track[0], b = g.track[g.track.length - 1];
      const speed = b && b[0] > a[0] ? (b[1] - a[1]) / (b[0] - a[0]) : 0;     // px/ミリ秒
      const aim = this.y + speed * 200;
      this.node.classList.remove("drag");
      const stops = this.stops.map((s) => [s, this.place(s)]);
      if (this.drop) stops.push(["gone", H]);
      const [at] = stops.reduce((p, q) => (Math.abs(q[1] - aim) < Math.abs(p[1] - aim) ? q : p));
      if (at === "gone") this.drop();
      else this.to(at);
    }
  }
  const home = new Sheet($("#home"), ["full", "half", "low"]);
  const shop = new Sheet($("#shop"), ["full", "half"], () => back());

  // 地図の上のボタンを、いちばん上にあるシートの縁に合わせる
  function edge(still) {
    edgeY = wide() ? H : Math.min(home.y, now ? shop.y : H);
    const c = $("#ctl");
    c.classList.toggle("drag", !!still);
    c.classList.toggle("off", !wide() && edgeY < H * 0.34);
    $("#app").classList.toggle("deep", !wide() && edgeY < H * 0.3);
    c.style.setProperty("--edge", `${edgeY}px`);
  }

  // ---- 地図 ------------------------------------------------------------
  const map = L.map("map", { zoomControl: false, attributionControl: false, minZoom: APP.minZoom, maxZoom: 18, maxBounds: APP.bounds, fadeAnimation: !CALM, zoomAnimation: !CALM });
  if (matchMedia("(hover: hover)").matches) L.control.zoom({ position: "topright", zoomInTitle: "拡大", zoomOutTitle: "縮小" }).addTo(map);
  const base = { maxZoom: 18, maxNativeZoom: APP.nativeZoom, bounds: APP.bounds };
  // 地図の色を塗りかえる。陸は白、水は淡い水色、大きな道は淡い黄と緑、文字と細い線は薄い灰色にして、お皿を見やすくする
  function paint(ctx, w, h, near) {
    const im = ctx.getImageData(0, 0, w, h), d = im.data, thin = near ? 0.5 : 0.62;
    for (let i = 0; i < d.length; i += 4) {
      const r = d[i], g = d[i + 1], b = d[i + 2], hi = Math.max(r, g, b);
      let to, k;
      if (hi - Math.min(r, g, b) < 14) {
        k = hi > 236 ? 0 : (255 - hi) * thin;
        d[i] = 255 - k; d[i + 1] = 255 - k; d[i + 2] = 254 - k * 1.06;
        continue;
      }
      if (b === hi) { to = WATER; k = (255 - r) / 150; } else if (g === hi) { to = GREEN; k = (255 - r) / 135; } else { to = ROAD; k = (255 - b) / 105; }
      k = Math.min(1, k) * (near ? 0.85 : 1);
      d[i] = 255 + (to[0] - 255) * k; d[i + 1] = 255 + (to[1] - 255) * k; d[i + 2] = 255 + (to[2] - 255) * k;
    }
    ctx.putImageData(im, 0, 0);
  }
  const Tiles = L.TileLayer.extend({
    createTile(c, done) {
      const cv = document.createElement("canvas"), im = new Image();
      cv.width = cv.height = 256;
      im.crossOrigin = "anonymous";
      im.onload = () => {
        const ctx = cv.getContext("2d", { willReadFrequently: true });
        ctx.drawImage(im, 0, 0);
        try { paint(ctx, 256, 256, c.z > 13); } catch { /* 読み取れない環境では元の色のまま */ }
        done(null, cv);
      };
      im.onerror = () => done(new Error("地図の画像"), cv);
      im.src = this.getTileUrl(c);
      return cv;
    },
  });
  (APP.layer ? APP.layer(base, paint) : new Tiles(APP.tiles, base)).addTo(map);
  $("#credit").innerHTML = APP.credit;
  const pins = L.layerGroup().addTo(map), live = new Map();
  let me = null;

  // 一覧に隠れていない部分の真ん中（縦の位置）。一覧を広げきっているときは、半分に戻したときの位置で考える
  const midY = () => (wide() ? H / 2 : (topY() + Math.max(edgeY, H * HALF)) / 2);
  const seen = () => { const p = map.containerPointToLatLng([map.getSize().x / 2, midY()]); return { lat: p.lat, lon: p.lng }; };
  function aim(o, zoom = map.getZoom(), slide = true) {
    const p = map.project([o.lat, o.lon], zoom).add([0, map.getSize().y / 2 - midY()]);
    map.setView(map.unproject(p, zoom), zoom, { animate: slide && !CALM });
  }
  // 食事のあるお店が3つほど入る広さにする
  function fitZoom(o) {
    if (!S || !mask) return 14;
    const d = S.filter((s) => inGenre(s.c) && stat(s.c).tone !== "none").map((s) => km(o, s)).filter((x) => x < 20).sort((a, b) => a - b);
    if (!d.length) return 12;
    const px = Math.min(map.getSize().x / 2, midY() - topY() * 0.6) - 26, m = (d[Math.min(2, d.length - 1)] * 1000) / Math.max(60, px);
    return Math.max(12, Math.min(APP.fitZoom || 16, Math.floor(Math.log2((156543 * Math.cos((o.lat * Math.PI) / 180)) / m))));
  }

  const plate = (n, cls = "") => el("span", { className: `plate ${n.tone}${n.num.length > 2 ? " long" : ""} ${cls}`, "aria-hidden": "true" }, n.num, n.blind ? null : el("small", {}, "品"));
  const speak = (n) => (n.blind ? "この品目は公式の表に載っていません" : n.ok ? `使っていない食事${n.ok}品` : n.care ? `注意つきの食事${n.care}品` : "使っていない食事はなし");

  function drawPins() {
    if (!S || !mask) return;
    const small = map.getZoom() < 12, b = map.getBounds().pad(0.1), ctr = seen(), sel = now && now.s;
    const list = S.filter((s) => s === sel || (inGenre(s.c) && b.contains([s.lat, s.lon]))).map((s) => [s === sel ? -1 : km(ctr, s), s])
      .sort((p, q) => p[0] - q[0]).slice(0, 220);
    const keep = new Set(list.map((p) => p[1]));
    for (const [s, m] of live) if (!keep.has(s)) { pins.removeLayer(m); live.delete(s); }
    const rank = { ok: 1, care: 2, none: 3 }, set = [], dots = [], text = [];
    list.sort((p, q) => (p[1] === sel ? 0 : rank[stat(p[1].c).tone]) - (q[1] === sel ? 0 : rank[stat(q[1].c).tone]) || p[0] - q[0]);
    for (const [, s] of list) {
      const n = stat(s.c), on = s === sel, p = map.latLngToContainerPoint([s.lat, s.lon]);
      if (!live.has(s)) {
        const html = el("div", { className: "pin" }, el("span", { className: `plate ${n.tone}` }, n.num), el("b", {}, s.c.short));
        const m = L.marker([s.lat, s.lon], { icon: L.divIcon({ className: "", html, iconSize: [0, 0] }), keyboard: true }).on("click", () => openShop(s.c, s, { pin: true }));
        live.set(s, m);
        pins.addLayer(m);
        const node = m.getElement();
        node.setAttribute("role", "button");
        node.setAttribute("aria-label", `${s.c.name} ${s.branch}、${speak(n)}`);
      }
      // 重なる店は点にして、皿どうしが重ならないようにする。近づけると皿になる
      const r = on ? 29 : n.tone === "none" ? 15 : small ? 16 : 22;
      const hit = (q) => Math.hypot(q.x - p.x, q.y - p.y) < q.r + r + 2;
      const dot = !on && (set.some(hit) || (n.tone === "none" && dots.some(hit)));        // 灰色の皿で、食事のある店の点を隠さない
      const w = [...s.c.short].reduce((a, ch) => a + (ch.charCodeAt(0) < 256 ? 7.5 : 12.8), 0) / 2 + 3;
      const box = { l: p.x - w, r: p.x + w, t: p.y + r, b: p.y + r + 17 };
      const bare = !on && (dot || small || text.some((q) => q.l < box.r && q.r > box.l && q.t < box.b && q.b > box.t)
        || set.some((q) => q.x + q.r > box.l && q.x - q.r < box.r && q.y + q.r > box.t && q.y - q.r < box.b));
      if (!dot) set.push({ x: p.x, y: p.y, r });
      else if (n.tone !== "none") dots.push({ x: p.x, y: p.y, r: 6 });
      if (!bare) text.push(box);
      live.get(s).getElement().firstChild.className = `pin${on ? " on" : ""}${dot ? " dot" : ""}${bare ? " bare" : ""}${n.num.length > 2 ? " wide" : ""}${small && !on ? " mini" : ""}`;
      live.get(s).setZIndexOffset(on ? 4000 : dot ? 0 : n.tone === "none" ? 1000 : 2000);
    }
  }
  const redrawPins = () => { pins.clearLayers(); live.clear(); drawPins(); };
  map.on("moveend", drawPins);
  map.on("dragstart", () => { $("#here").classList.remove("on"); if (!now && !seeking && home.at === "half") home.to("low"); });
  map.on("dragend", () => { if (!now) $("#area").hidden = false; });
  map.on("click", () => { if (now) back(); });

  function setOrigin(o, zoom) {
    origin = o;
    saved.origin = o;
    save();
    $("#list").scrollTop = 0;
    if (zoom) aim(o, zoom);
    putMe(o);
    $("#area").hidden = true;
    drawList();
  }
  function putMe(o) {
    if (me) me.remove();
    me = o.gps ? L.marker([o.lat, o.lon], { icon: L.divIcon({ className: "", html: '<div class="me"></div>', iconSize: [20, 20], iconAnchor: [10, 10] }), interactive: false, keyboard: false, zIndexOffset: 3000 }).addTo(map) : null;
    $("#here").classList.toggle("on", !!o.gps);
  }

  // quiet: 開き直したときの取り直し。近くなら位置だけ直し、見ているものは動かさない
  let fixed = 0, moved = false;
  function locate(quiet) {
    const b = $("#here");
    const fail = (e) => {
      b.classList.remove("busy");
      if (quiet) return;
      geoError = !APP.geo ? "ここでは現在地を使えません。出発地を選んでください。"
        : e && e.code === 1 ? "位置情報が許可されていません。iPhoneの「設定」→「プライバシーとセキュリティ」→「位置情報サービス」→「SafariのWebサイト」を「使用中のみ」にしてください。"
        : "現在地を取得できませんでした。出発地を選ぶか、地図を動かして探してください。";
      if (origin.gps) origin = { ...origin, gps: false, label: "前回の場所" };
      $("#list").scrollTop = 0;
      if (home.at === "low") home.to("half");
      drawList();
    };
    if (!APP.geo || !navigator.geolocation) return fail();
    b.classList.add("busy");
    navigator.geolocation.getCurrentPosition((p) => {
      b.classList.remove("busy");
      geoError = "";
      fixed = Date.now();
      const o = { lat: p.coords.latitude, lon: p.coords.longitude, label: "現在地", gps: true };
      if (quiet && (now || seeking || (origin.gps && km(origin, o) < 0.3))) {
        origin = saved.origin = o;
        save();
        putMe(o);
        moved = true;                             // 一覧の距離は、閉じたときに直す
        if (!now && !seeking) drawList();
        return;
      }
      if (home.at === "low" && !now) home.to("half");
      setOrigin(o, fitZoom(o));
    }, fail, { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 });
  }

  // ---- 一覧 ------------------------------------------------------------
  // 注意つきの食事の、いちばん多い理由
  function careWhy(c) {
    const t = new Map();
    for (const r of c.menus) if ((r.g === "m" || r.g === "k") && inTime(r) && judge(r, c) === 1) for (const k in r.p || {}) if (r.p[k] & mask) t.set(k, (t.get(k) || 0) + 1);
    const top = [...t].sort((a, b) => b[1] - a[1])[0];
    return top ? WHY[top[0]] : "公式の表に情報なし";
  }
  function card(c, s, d) {
    const n = stat(c), kid = kids(c), [tag, list] = dishes(c), names = (l) => l.slice(0, 8).join("、");
    const line = n.blind ? el("span", { className: "dish care-t" }, "この品目は公式の表に載っていません")
      : kid.length ? el("span", { className: "dish" }, el("em", { className: "kid" }, "おこさま"), names(kid))
      : n.ok ? el("span", { className: "dish" }, tag ? el("em", {}, tag) : null, names(list))
      : n.care ? el("span", { className: "dish care-t" }, mark(1), "食事はすべて注意つき")
      : el("span", { className: "dish", style: "color:var(--sub)" }, "食事はなし");
    const more = [[tag ? `${tag}の食事` : "食事", kid.length ? n.m[0] : 0], ["サイド", n.s[0]], ["デザート", n.w[0]]].filter((x) => x[1]).map((x) => el("span", {}, `${x[0]} ${x[1]}`));
    const miss = n.miss.filter((a) => a !== "ピスタチオ");      // ほとんどの店に載っていないので、選ぶ画面とお店のページで知らせる
    return button({ className: "card", on: { click: () => openShop(c, s, { d }) } },
      plate(n),
      el("span", { className: "nm" }, c.name, " ", s && s.branch ? el("small", {}, s.branch) : null),
      el("span", { className: "km" }, d != null ? kmText(d) : ""),
      line,
      n.blind ? null : el("span", { className: "etc" }, n.tone === "care" ? el("span", { className: "care-t" }, careWhy(c)) : null, more,
        n.ok && n.care ? el("span", { className: "care-t" }, mark(1), `注意 ${n.care}`) : null,
        miss.length && !(n.tone === "care" && careWhy(c).endsWith("情報なし")) ? el("span", { className: "care-t" }, `${miss.every((a) => NUTS.includes(a)) ? "一部のナッツ" : miss.length > 3 ? `${miss.length}品目` : label(miss)}は情報なし`) : null));
  }
  const cards = (list) => el("ul", { className: "cards" }, list.map((x) => el("li", {}, card(x.s.c, x.s, x.d))));
  function shelf(list) {
    return el("div", { className: "shelf" }, [...list].sort((a, b) => stat(b).ok - stat(a).ok || stat(b).care - stat(a).care)
      .map((c) => { const n = stat(c); return button({ "aria-label": `${c.name}、${speak(n)}`, on: { click: () => openChain(c) } }, plate(n), c.name); }));
  }
  function openChain(c, query) {
    const a = nearest(c);
    openShop(c, a && a[0] <= 50 ? a[1] : null, { d: a && a[0], query });
  }

  function drawGenres() {
    $("#genres").replaceChildren(...GENRES.map(([k, t]) => button({
      "aria-pressed": String(genre === k),
      on: { click: (e) => { genre = k; $("#list").scrollTop = 0; drawGenres(); drawList(); redrawPins(); $(`#genres [aria-pressed="true"]`).scrollIntoView({ block: "nearest", inline: "center" }); } },
    }, GENRE[k] ? draw(GENRE[k], 24) : null, t)));
    more($("#genres"));
  }

  function drawList() {
    if (!D || !mask || seeking) return;
    const box = $("#list"), top = box.scrollTop;
    const by = new Map();                       // チェーンごとに、20km以内でいちばん近い店
    for (const s of S) {
      const d = inGenre(s.c) ? km(origin, s) : 99, a = by.get(s.c);
      if (d <= 20 && (!a || d < a.d)) by.set(s.c, { s, d });
    }
    const rate = (x) => { const n = stat(x.s.c); return n.ok * 1000 + n.care; };
    const near = [...by.values()].sort((a, b) => (sort === "many" ? rate(b) - rate(a) : 0) || a.d - b.d);
    const [yes, no] = [near.filter((x) => stat(x.s.c).tone !== "none"), near.filter((x) => stat(x.s.c).tone === "none")];
    const kids = [];
    if (geoError) {
      kids.push(el("div", { className: "msg", role: "status" }, el("p", {}, geoError),
        el("div", { className: "from" }, PLACES.map(([t, lat, lon]) => button({ on: { click: () => { geoError = ""; const o = { lat, lon, label: t }; setOrigin(o, fitZoom(o)); } } }, t)))));
    }
    kids.push(el("div", { className: "lhead" },
      el("h2", {}, origin.label === "この範囲" ? "この範囲のお店" : `${origin.label}の近く`),
      el("div", { className: "seg", role: "group", "aria-label": "並び順" }, [["near", "近い順"], ["many", "多い順"]].map(([k, t]) =>
        button({ "aria-pressed": String(sort === k), on: { click: () => { sort = k; box.scrollTop = 0; drawList(); } } }, t)))));
    if (!saved.key && !geoError) {
      const one = (tone, num, s) => el("span", {}, el("span", { className: `plate ${tone}`, "aria-hidden": "true" }, num), s);
      kids.push(el("div", { className: "msg tip" }, el("p", {}, "数字は、使っていない食事の品数です。おこさまの食事も入っています。"),
        el("p", { className: "key" }, one("ok", "7", "あり"), one("care", "4", "注意つきだけ"), one("none", "0", "なし")),
        button({ className: "x", "aria-label": "この説明を閉じる", on: { click: () => { saved.key = 1; save(); drawList(); } } }, icon("close"))));
    }
    if (!near.length) kids.push(el("p", { className: "wait" }, "20km以内に、対応しているチェーンのお店が見つかりません。地図を動かして「この範囲で探す」を押してください。"));
    kids.push(cards(yes));
    if (no.length) kids.push(el("h2", { className: "sec" }, "食事が見つからなかったお店"), cards(no));
    kids.push(el("div", { className: "tail" },
      near.length ? el("p", { className: "note", style: "margin-bottom:10px" }, "同じチェーンは、いちばん近い店だけを出しています。距離は直線です。") : null,
      el("p", { className: "note" }, "「使っていない」は、公式の表の原材料に載っていないという意味です。工場や店内で混ざる可能性はゼロではないので、注文の前に公式の表とお店で確認してください。"),
      button({ className: "plain", on: { click: openAbout } }, "表示の見かたと、データの日付")));
    if (APP.sw && IOS && !navigator.standalone && !saved.tip) {
      kids.push(el("div", { className: "msg tip", style: "margin-top:14px" }, el("p", {}, "Safariの共有ボタンから「ホーム画面に追加」を選ぶと、次からアプリのように開けます。"),
        el("div", { className: "from" }, button({ on: { click: () => { saved.tip = 1; save(); drawList(); } } }, "わかった"))));
    }
    box.replaceChildren(...kids);
    box.scrollTop = top;
  }

  // ---- お店やメニューを探す ------------------------------------------------
  // 同じ食べものの書き方のちがい。どれで打っても見つかるように、ひとつにそろえたものも作っておく
  const SAME = [[/(?:唐|から)(?:揚げ?|あげ)/g, "からあげ"], [/玉子|卵|えっぐ/g, "たまご"], [/海老/g, "えび"], [/鶏|ちきん/g, "とり"], [/びーふ/g, "牛"], [/ぽーく/g, "豚"],
    [/ご飯|らいす/g, "ごはん"], [/醤油|しょう油/g, "しょうゆ"], [/味噌/g, "みそ"], [/鮪/g, "まぐろ"], [/鮭|しゃけ/g, "さけ"], [/蟹/g, "かに"], [/鯖/g, "さば"], [/鰻/g, "うなぎ"], [/がーりっく/g, "にんにく"],
    [/お子(?:様|さま)|きっず|子ども|子供|こども/g, "おこさま"], [/らぁめん/g, "らーめん"], [/蕎麦/g, "そば"], [/ぎゅうどん|牛めし/g, "牛丼"], [/おやこどん/g, "親子丼"], [/かつどん/g, "かつ丼"], [/てんどん/g, "天丼"]];
  const fold = (s) => s.normalize("NFKC").toLowerCase().replace(/[ァ-ヶ]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0x60)).replace(/\s/g, "");
  const both = (s) => { const a = fold(s); return [a, SAME.reduce((x, [k, v]) => x.replace(k, v), a)]; };
  const has = (r, w) => { const f = r.f || (r.f = both(r.n)); return f[0].includes(w[0]) || f[1].includes(w[1]); };
  // ローマ字入力の途中は、最後の子音を外して探す。空なら null
  const need = (v, typing) => { const w = both(typing ? v.replace(/([ぁ-んァ-ン一-龠])[a-zａ-ｚ]+$/i, "$1") : v); return w[0] ? w : null; };
  let homeAt = "half";
  function startSeek() {
    if (seeking) return;
    seeking = true;
    homeAt = home.at;
    const from = home.current();
    home.to("full", true);                      // 先に位置を決めてからキーボードを出す（あとで動かすと画面がずれる）
    if (!wide() && !CALM) home.node.animate([{ transform: `translate3d(0,${from}px,0)` }, { transform: `translate3d(0,${home.y}px,0)` }], { duration: 260, easing: "cubic-bezier(.32,.72,0,1)" });
    $("#genres").hidden = true;
    $("#qx").hidden = false;
    $("#area").hidden = true;
    drawFound();
    push(endSeek);
  }
  function endSeek(still) {
    seeking = false;
    $("#q").value = "";
    $("#qc").hidden = true;
    $("#q").blur();
    $("#genres").hidden = false;
    $("#qx").hidden = true;
    $("#list").scrollTop = 0;
    drawList();
    home.to(homeAt, still);
  }
  function drawFound(typing) {
    const v = $("#q").value, w = need(v, typing), box = $("#list");
    $("#qc").hidden = !v;
    box.scrollTop = 0;
    if (!D) return;
    if (!w) return box.replaceChildren(el("p", { className: "note", style: "padding-top:14px" }, "「うどん」など、料理の名前でも探せます。"), shelf(D.chains));
    const hits = [];
    for (const c of D.chains) {
      const byName = fold(c.name).includes(w[0]) || fold(c.short).includes(w[0]), seen = new Set();
      const menu = c.menus.filter((r) => has(r, w) && !seen.has(r.n) && seen.add(r.n)).map((r) => ({ r, j: judge(r, c) })).sort((a, b) => a.j - b.j || (b.r.g === "k") - (a.r.g === "k"));
      if (byName || menu.length) hits.push({ c, byName, menu, at: nearest(c) });
    }
    const far = (h) => (h.at && h.at[0] <= 50 ? h.at[0] : 999);
    hits.sort((a, b) => (b.byName ? 1 : 0) - (a.byName ? 1 : 0) || (a.menu.length ? a.menu[0].j : 3) - (b.menu.length ? b.menu[0].j : 3) || far(a) - far(b));
    if (!hits.length) return box.replaceChildren(el("p", { className: "wait" }, `「${v.trim()}」は見つかりませんでした。`));
    box.replaceChildren(el("p", { className: "note", role: "status", style: "padding:12px 0 2px" }, `${hits.length}チェーンで見つかりました`), ...hits.map((h) => (h.byName ? el("div", {}, card(h.c, far(h) < 999 ? h.at[1] : null, far(h) < 999 ? h.at[0] : null))
      : button({ className: "hit", on: { click: () => openChain(h.c, v.trim()) } },
        el("span", { className: "top" }, el("span", { className: "nm" }, h.c.name, " ", far(h) < 999 && h.at[1].branch ? el("small", {}, h.at[1].branch) : null), el("span", { className: "km" }, far(h) < 999 ? kmText(h.at[0]) : "近くになし")),
        el("span", { className: "found" }, h.menu.slice(0, 3).flatMap(({ r, j }) => [mark(j), el("span", {}, r.n, " ", r.t ? el("i", {}, r.t) : null,
          j === 2 ? el("small", { className: "g2" }, label(names(r.u & mask))) : j === 1 ? el("small", { className: "g1" }, reasons(r, h.c)[0].split("：")[1]) : without(r) ? el("small", { className: "g1" }, `${without(r)}の場合`) : null)])),
        h.menu.length > 3 ? el("span", { className: "more" }, `ほか${h.menu.length - 3}品`) : null))));
  }

  // ---- お店のメニュー -----------------------------------------------------
  // 縁に花弁をめぐらせた皿
  function bigPlate(n) {
    const [disc, petal, ring, ink] = { ok: ["var(--ok-fill)", "rgba(255,255,255,.42)", "rgba(255,255,255,.75)", "#fff"], care: ["var(--care)", "rgba(122,84,0,.38)", "rgba(122,84,0,.6)", "var(--care-on)"],
      none: ["var(--none)", "var(--faint-rim)", "var(--faint-rim)", "var(--faint)"] }[n.tone];
    const petals = Array.from({ length: 16 }, (_, i) => `<path d="M50 6q5.4 5.2 0 11q-5.4-5.8 0-11z" transform="rotate(${i * 22.5} 50 50)"/>`).join("");
    const size = n.num.length > 2 ? 30 : n.num.length > 1 ? 36 : 41;
    return draw(`<circle cx="50" cy="50" r="50" style="fill:${disc}"/><g style="fill:${petal}">${petals}</g><circle cx="50" cy="50" r="31.5" style="fill:none;stroke:${ring};stroke-width:2"/>`
      + `<text x="50" y="51" text-anchor="middle" dominant-baseline="central" style="fill:${ink}" font-family="Maru Head, Maru, Hiragino Maru Gothic ProN, sans-serif" font-weight="900" font-size="${size}">${n.num}</text>`, 100);
  }
  const days = (s) => Math.floor((Date.now() - new Date(`${s}T00:00:00+09:00`)) / 864e5);
  const md = (s) => { const m = /^\d+-(\d+)-(\d+)$/.exec(s || ""); return m ? `${+m[1]}月${+m[2]}日` : ""; };

  function row(r, c, j) {
    const parts = r.n.split(/([(（【][^)）】]*(?:除く|含まず|含みません)[^)）】]*[)）】])/).filter(Boolean)
      .map((t) => (/^[(（【].*(除く|含まず|含みません)/.test(t) ? [" ", el("em", {}, t)] : t));
    const bare = j < 2 && without(r);
    let side = null;
    if (r.w && j < 2 && r.w.some((x) => x[1] & mask)) {       // 付いてくるもの。同じ品目を使うものはまとめる
      const by = new Map();
      for (const [name, u] of r.w) by.set(u & mask, [...(by.get(u & mask) || []), name]);
      side = el("span", { className: "with" }, [...by].sort((a, b) => (a[0] ? 1 : 0) - (b[0] ? 1 : 0))
        .map(([u, ns]) => el("span", { className: u ? "ng" : "ok" }, mark(u ? 2 : 0), `${ns.join("・")}${u ? `（${label(names(u))}）` : ""}`)));
    }
    const li = el("li", { className: `row s${j}` });
    const btn = button({ "aria-expanded": "false" }, mark(j),
      el("span", { className: "nm" }, ...parts, " ", bare ? el("em", {}, `${bare}の場合`) : null, " ", r.a && !/低アレルゲン|使わない|使用していない/.test(r.n) ? el("i", {}, "配慮メニュー") : null, " ", r.t ? el("i", {}, r.t) : null),
      j === 2 ? el("span", { className: "has" }, label(names(r.u & mask))) : null, side);
    btn.addEventListener("click", () => {
      const open = btn.getAttribute("aria-expanded") === "true";
      btn.setAttribute("aria-expanded", String(!open));
      if (open) return li.lastChild.remove();
      const all = Object.entries(r.p || {}).map(([k, v]) => `${names(v).join("・")}（${WHY[k]}）`);
      li.append(el("div", { className: "all" },
        el("p", {}, el("b", {}, "使っているもの "), names(r.u).join("・") || "表示対象の品目はなし"),
        all.length ? el("p", {}, el("b", {}, "混ざる可能性 "), all.join("、")) : null,
        r.x ? el("p", {}, el("b", {}, "情報なし "), names(r.x).join("・")) : null));
    });
    li.append(btn);
    return li;
  }

  // 店ごとの注意。大事な順に2つまで見出しを出しておき、押すとくわしい説明を全部出す
  function notesBox(list) {
    if (!list.length) return null;
    const all = el("div", { hidden: true }, list.map(([k, s]) => el("p", {}, el("b", {}, k), s)));
    const b = button({ className: "head", "aria-expanded": "false", on: { click: () => { all.hidden = !all.hidden; b.setAttribute("aria-expanded", String(!all.hidden)); } } },
      mark(1), el("span", { className: "short" }, list.slice(0, 2).map(([k]) => el("i", {}, k.replace("は", "は\u200b")))), el("span", { className: "long" }, "このお店の注意"), list.length > 2 ? el("small", { className: "short" }, `ほか${list.length - 2}件`) : null);
    return el("div", { className: "msg many" }, b, all);
  }

  function drawShop(c, s, d, query) {
    const n = stat(c);
    const all = c.menus.map((r) => ({ r, j: judge(r, c) }));
    const cats = GROUPS.map(([g, t]) => ({ g, t, l: all.filter((x) => x.r.g === g), n: n[g] })).filter((x) => x.l.length);
    const first = (g, j) => cats.find((x) => x.g === g && x.n[j]);
    let cat = first("k", 0) || first("m", 0) || first("k", 1) || first("m", 1) || first("s", 0) || cats[0], word = query || "", asking = !!query;
    const open = new Set(["c"]);                 // 「使っている」を開いてある分類。ソースは最初から見せる
    if (d == null && s) d = km(origin, s);
    const place = encodeURIComponent(`${c.name} ${s ? s.branch : ""}`.trim());
    const go = s ? `https://www.google.com/maps/dir/?api=1&destination=${s.lat},${s.lon}` : `https://www.google.com/maps/search/?api=1&query=${place}`;

    const menu = el("div", { className: "menu" }), bar = el("div", { className: "cats" });
    const scroll = el("div", { className: "scroll" });
    const head = (j, t, num) => el("h2", { className: `gh g${j}` }, mark(j), t, el("b", {}, `${num}品`));
    const rows = (l, two) => el("ul", { className: two ? "two" : "" }, l.map((x) => row(x.r, c, x.j)));

    function drawBar(focus) {
      if (asking) {
        const input = el("input", { type: "search", value: word, placeholder: `${c.short}のメニュー名`, "aria-label": "このお店のメニューを探す", autocomplete: "off", autocapitalize: "off", spellcheck: false, enterkeyhint: "search",
          on: { input: (e) => { word = e.target.value; drawMenu(e.isComposing); } } });
        bar.replaceChildren(el("div", { className: "find" }, input, button({ className: "plain", on: { click: () => { asking = false; word = ""; drawBar(); drawMenu(); } } }, "やめる")));
        if (focus) input.focus({ preventScroll: true });
        return;
      }
      bar.replaceChildren(button({ className: "glass", "aria-label": "このお店のメニューを探す", on: { click: () => { shop.to("full", true); asking = true; drawBar(true); drawMenu(); } } }, icon("glass")),
        el("div", { className: "tabs", role: "group", "aria-label": "メニューの種類" }, cats.map((x) => button({
          "aria-pressed": String(x === cat),
          on: { click: () => { cat = x; drawBar(); drawMenu(); if (scroll.scrollTop > bar.offsetTop) scroll.scrollTop = bar.offsetTop; $('[aria-pressed="true"]', bar).scrollIntoView({ block: "nearest", inline: "center" }); } },
        }, x.t, !x.n[0] && x.n[1] ? [mark(1), el("b", { style: "margin:0" }, String(x.n[1]))] : el("b", {}, String(x.n[0]))))));
      more(bar.lastChild);
    }
    function drawMenu(typing) {
      const w = asking ? need(word, typing) : null, out = [];
      const l = w ? all.filter((x) => has(x.r, w)) : cat.l, id = w ? "?" : cat.g;
      const [ok, care] = [0, 1].map((j) => l.filter((x) => x.j === j && inTime(x.r))), ng = l.filter((x) => x.j === 2);
      const later = l.filter((x) => x.j < 2 && !inTime(x.r)).sort((a, b) => a.j - b.j);
      const two = c.genre === "s" && !w && cat.g === "m";
      if (cat.g === "c" && !w) out.push(el("p", { className: "note", style: "margin-top:12px" }, "料理に付いてくるものや、卓上に置いてあるものです。"));
      if (ok.length) out.push(head(0, "原材料に使っていない", ok.length), rows([...ok].sort((a, b) => (b.r.a || 0) - (a.r.a || 0)), two));
      if (care.length) {
        const by = new Map();
        for (const x of care) { const k = reasons(x.r, c).join("、"); by.set(k, [...(by.get(k) || []), x]); }
        out.push(head(1, "注意", care.length));
        for (const [k, xs] of [...by].sort((a, b) => b[1].length - a[1].length)) out.push(el("p", { className: "why" }, k), rows(xs, two));
      }
      if (later.length) out.push(el("h2", { className: "gh" }, "ほかの時間のメニュー", el("b", {}, `${later.length}品`)), rows(later));
      if (!ok.length && !care.length && !later.length && !ng.length) out.push(el("p", { className: "wait" }, `「${word.trim()}」を含むメニューはありません。`));
      else if (!ok.length && !care.length && !later.length) out.push(el("p", { className: "note", style: "margin-top:16px" }, "選んだものを使っていないメニューは、ここにはありません。"));
      if (ng.length) {
        const show = !!w || open.has(id), box = el("div", { hidden: !show }, show ? rows(ng) : null);
        if (show) out.push(head(2, "使っている", ng.length), box);
        else {
          const b = button({ className: "fold", "aria-expanded": "false", on: { click: () => {
            const o = b.getAttribute("aria-expanded") === "true";
            if (!box.firstChild) box.append(rows(ng));
            box.hidden = o;
            b.setAttribute("aria-expanded", String(!o));
          } } }, mark(2), `使っているメニュー ${ng.length}品`);
          out.push(b, box);
        }
      }
      menu.replaceChildren(...out);
    }

    const notes = c.notes.filter(([, , only]) => !only || only & mask), old = days(c.fetched), when = md(c.updated);
    if (n.miss.length) notes.push([`${n.miss.length > 1 && n.miss.every((a) => NUTS.includes(a)) ? "一部のナッツ" : n.miss.length > 2 ? `${n.miss.length}品目` : label(n.miss)}は不明`, `${label(n.miss)}は公式の表に載っていないので、判定できません。`]);
    if (old > 14) notes.unshift([`${old}日前のデータ`, "公式の表をしばらく読み取れていません。必ず公式の表も見てください。"]);
    const where = [s && s.branch, s ? `${origin.label === "この範囲" ? "地図の中心" : origin.label}から${kmText(d)}` : "近くにお店が見つかりません"].filter(Boolean).map((v) => el("span", {}, v));
    const near = s ? branches(c, s) : [], sibs = el("div", { className: "sibs", hidden: true }, el("p", {}, "ほかの店"),
      near.map(([k, x]) => button({ on: { click: () => openShop(c, x, { d: k }) } }, el("span", {}, x.branch || c.name), el("small", {}, kmText(k)))));
    const spot = near.length
      ? button({ className: "spot", "aria-expanded": "false", on: { click: () => { sibs.hidden = !sibs.hidden; spot.setAttribute("aria-expanded", String(!sibs.hidden)); scroll.scrollTop = 0; } } }, ...where)
      : el("p", {}, ...where);
    scroll.append(sibs,
      el("div", { className: "acts" },
        el("a", { className: "go", href: go, target: "_blank", rel: "noopener" }, icon("route"), s ? "経路を見る" : "地図で探す"),
        el("a", { href: c.url, target: "_blank", rel: "noopener" }, icon("out"), "公式の表")),
      ...[notesBox(notes)].filter(Boolean), bar, menu,
      el("p", { className: "date" }, `${when ? `公式の表は${when}更新。` : ""}このアプリには${md(c.fetched)}に取り込みました。原材料は予告なく変わることがあります。注文の前に、公式の表とお店で確認してください。`));
    shop.node.replaceChildren(
      el("div", { className: "grab" }, button({ className: "handle", "aria-label": "メニューを広げる" }),
        el("div", { className: "who" }, bigPlate(n), el("div", {}, el("h1", { id: "shopName", tabIndex: -1 }, c.name), spot),
          button({ className: "x", "aria-label": "閉じる", on: { click: back } }, icon("close")))),
      scroll);
    drawBar();
    drawMenu();
  }

  // 同じチェーンの、近い店（いま開いている店は除く）
  const branches = (c, s) => S.filter((x) => x.c === c && x !== s).map((x) => [km(origin, x), x]).filter((x) => x[0] <= 30).sort((a, b) => a[0] - b[0]).slice(0, 8);

  let homeBack = "half", hush = 0;
  function openShop(c, s, opt = {}) {
    const first = !now;
    clearTimeout(hush);
    now = { c, s };
    $("#area").hidden = true;
    shop.node.hidden = false;
    drawShop(c, s, opt.d, opt.query);
    if (first) {
      homeBack = home.at;
      home.node.inert = true;
      shop.to("gone", true);
      push(closeShop);
      hush = setTimeout(() => { if (now && !wide()) home.to("gone", true); }, 380);      // 上のシートで隠れてから下げる
    }
    if (first || opt.pin) shop.to(opt.pin ? "half" : "full");
    if (s) aim(s, opt.pin ? map.getZoom() : Math.max(14, map.getZoom()));
    drawPins();
    $("#shopName").focus({ preventScroll: true });
  }
  function closeShop(still) {
    clearTimeout(hush);
    now = null;
    home.node.inert = false;
    home.to(homeBack, true);
    shop.to("gone", still || wide());
    if (moved) { moved = false; drawList(); }
    hush = setTimeout(() => { if (!now) { shop.node.hidden = true; shop.node.replaceChildren(); } }, still || wide() ? 0 : 360);
    drawPins();
  }

  // ---- 全画面のページ ------------------------------------------------------
  function openPage(node, title) {
    node.hidden = false;
    for (const n of $("#app").children) if (n !== node) n.inert = true;
    $(".scroll", node).scrollTop = 0;
    if (title) $(title).focus({ preventScroll: true });
  }
  function closePage(node) {
    node.hidden = true;
    for (const n of $("#app").children) n.inert = false;
    if (now) home.node.inert = true;
  }

  const brand = () => [draw(LOGO, 100), el("p", {}, el("b", {}, "ユノと外食"), el("span", { lang: "ko" }, "유노데리고 외식하기"))];

  function openAbout() {
    const li = (sign, t) => el("li", {}, sign, el("span", {}, t));
    const dish = (tone, num) => el("span", { className: `plate ${tone}`, "aria-hidden": "true" }, num);
    $("#about").replaceChildren(el("div", { className: "scroll" },
      el("div", { className: "pbar" }, button({ className: "plain", on: { click: back } }, "もどる")),
      el("div", { className: "brand" }, brand()),
      el("h1", { id: "aboutTitle", tabIndex: -1 }, "表示の見かた"),
      el("ul", { className: "legend" },
        li(mark(0), "公式の表で、原材料に使っていないとされているもの。"),
        li(mark(1), "原材料には使っていないけれど、製造ラインや揚げ油、調理器具を共用しているもの。公式の表に情報がないものも含みます。"),
        li(mark(2), "原材料に使っているもの。")),
      el("h2", {}, "お皿の色と数字"),
      el("ul", { className: "legend", style: "margin-top:0" },
        li(dish("ok", "7"), "使っていない食事がある店。数字はおこさまの食事も合わせた品数で、すしは1種類を1品と数えています。"),
        li(dish("care", "4"), "使っていない食事はどれも注意つきの店。数字は注意つきの品数です。"),
        li(dish("none", "0"), "食事が見つからなかった店。サイドやデザートはあることがあります。")),
      el("p", { className: "note" }, "どのチェーンも、店内の調理で混ざる可能性があると案内しています。使っていないものを頼むときも、お店のページの黄色い欄を見てください。"),
      el("p", { className: "note", style: "margin-top:8px" }, "工場の製造ラインの共用を公表していないチェーンでは、共用していても「注意」が付きません。"),
      el("p", { className: "note", style: "margin-top:8px" }, "朝・ランチ・夜だけのメニューは、その時間のときだけ品数に入れています。時間の区切りは店によって少し違います。"),
      el("p", { className: "note", style: "margin-top:8px" }, "同じ油で揚げる料理に小麦や卵が入っているときは、フライドポテトなども「注意」にしています。"),
      el("h2", {}, "公式の表の更新日"),
      el("ul", { className: "src" }, D.chains.map((c) => el("li", {}, el("a", { href: c.url, target: "_blank", rel: "noopener" }, c.name), el("span", {}, md(c.updated) || `取り込み ${md(c.fetched)}`)))),
      el("p", { className: "note", style: "margin-top:16px" }, "ほかの地域だけの限定品と、持ち帰り専用の商品は載せていません。"),
      el("p", { className: "note", style: "margin-top:8px" }, "お店の場所はOpenStreetMapのデータです。新しい店や閉店した店がずれていることがあります。")));
    openPage($("#about"), "#aboutTitle");
    push(() => closePage($("#about")));
  }

  // ---- 品目を選ぶ --------------------------------------------------------
  const draft = new Set();
  const flip = (a) => { if (draft.has(a)) draft.delete(a); else draft.add(a); drawPick(); };
  const flipNuts = () => { const all = NUTS.every((n) => draft.has(n)); NUTS.forEach((n) => (all ? draft.delete(n) : draft.add(n))); drawPick(); };
  function buildPick() {
    $("#brand").append(...brand());
    const chip = (a) => button({ className: "chip", "data-a": a, on: { click: () => flip(a) } }, a);
    $("#plates").append(...MAIN.map((a) => button({ className: "pl", "data-a": a, on: { click: () => (a === "ナッツ類" ? flipNuts() : flip(a)) } }, el("span", { className: "pic" }, draw(PIC[a], 48)), a)));
    $("#kinds").append(el("h2", {}, "ナッツの種類"), el("div", { className: "chips" }, NUTS.map(chip)),
      el("p", { className: "lead" }, "ピスタチオは、公式の表にまだ載っていない店がほとんどです。"));
    $("#others").append(...OTHERS.flatMap(([t, l]) => [el("h2", {}, t), el("div", { className: "chips" }, l.map(chip))]));
    $("#go").addEventListener("click", () => {
      const first = !picked.size;
      picked.clear();
      draft.forEach((a) => picked.add(a));
      saved.sel = [...picked];
      save();
      if (first) { closePage($("#pick")); layers.length = 0; } else back();
      apply();
      if (first) { aim(origin, fitZoom(origin), false); locate(); }
    });
    $("#pickNo").addEventListener("click", back);
  }
  function drawPick() {
    const nuts = NUTS.filter((n) => draft.has(n)).length;
    for (const b of document.querySelectorAll("#pick [data-a]")) {
      const a = b.dataset.a;
      b.setAttribute("aria-pressed", a === "ナッツ類" ? (nuts === NUTS.length ? "true" : nuts ? "mixed" : "false") : String(draft.has(a)));
      if (a === "ナッツ類") $(".pic", b).dataset.n = nuts;
    }
    $("#kinds").hidden = !nuts;
    const t = label([...draft]);
    $("#go").disabled = !draft.size;
    $("#go").textContent = !draft.size ? "品目を選んでください" : t.length > 12 ? `${draft.size}品目を除いて探す` : `${t}を除いて探す`;
  }
  function openPick() {
    const first = !picked.size;
    draft.clear();
    picked.forEach((a) => draft.add(a));
    drawPick();
    $("#pick").classList.toggle("still", first);
    $("#pickNo").parentNode.hidden = first;
    $("#brand").hidden = !first;
    openPage($("#pick"), first ? null : "#pickTitle");
    if (!first) push(() => closePage($("#pick")));
  }
  function apply() {
    const t = label([...picked]);
    $("#selText").textContent = brief([...picked]) || "未選択";
    $("#cut").setAttribute("aria-label", `${t}を除いて表示しています。変更する`);
    if (!D) return;
    mask = [...picked].reduce((m, a) => m | (BIT[a] || 0), 0);
    stats = new Map();
    redrawPins();
    drawList();
    if (seeking) drawFound();
    if (now) drawShop(now.c, now.s);
  }

  // ---- 起動 ------------------------------------------------------------
  function layout() {
    measure();
    home.to(home.at === "gone" && !now ? "half" : home.at, true);
    if (now) shop.to(shop.at, true);
    map.invalidateSize({ pan: false });
    document.querySelectorAll(".tabs").forEach(more);
  }
  drawGenres();
  layout();
  aim(origin, 14, false);
  addEventListener("resize", () => { layout(); drawPins(); });
  if (window.visualViewport) visualViewport.addEventListener("resize", () => { document.documentElement.style.setProperty("--kb", `${Math.max(0, Math.round(innerHeight - visualViewport.height))}px`); });

  $("#cut").addEventListener("click", openPick);
  $("#here").addEventListener("click", () => locate());
  $("#area").addEventListener("click", () => {
    const c = seen();
    if (home.at === "low") home.to("half");
    setOrigin({ ...c, label: "この範囲" });
    aim(c);
  });
  $("#q").addEventListener("touchend", (e) => {               // 指を離したときに、位置を決めてから入力を始める
    if (seeking || (home.g && home.g.way)) return;
    e.preventDefault();
    startSeek();
    $("#q").focus({ preventScroll: true });
  });
  $("#q").addEventListener("focus", startSeek);
  $("#q").addEventListener("input", (e) => drawFound(e.isComposing));
  $("#q").addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.isComposing) e.target.blur(); });
  $("#qx").addEventListener("click", back);
  $("#qc").addEventListener("click", () => { $("#q").value = ""; $("#q").focus({ preventScroll: true }); drawFound(); });

  // しばらくたって戻ってきたとき。時間帯が変わっていたら数え直し、現在地を取り直す。半日たっていたらデータごと読み直す
  const born = Date.now();
  let hour = new Date().getHours();
  document.addEventListener("visibilitychange", () => {
    if (document.hidden || !D || !mask || !$("#pick").hidden) return;
    if (Date.now() - born > 12 * 36e5 && !now && !seeking) return location.reload();
    if (hour !== new Date().getHours()) {
      hour = new Date().getHours();
      stats = new Map();
      redrawPins();
      if (!now) drawList(); else moved = true;
    }
    if (origin.gps && Date.now() - fixed > 3 * 6e4) locate(true);
  });

  buildPick();
  if (picked.size) apply(); else openPick();

  let early = window.DATA;                       // index.html で取り始めたもの。やり直すときは新しく取る
  const json = (name, i) => (early ? early[i] : fetch(`data/${name}.json`)).then((r) => { if (!r.ok) throw new Error(`${name} ${r.status}`); return r.json(); });
  function load() {
    const got = ["menus", "stores"].map(json);
    early = null;
    return Promise.all(got).then(([menus, stores]) => {
      D = menus;
      BIT = Object.fromEntries(D.allergens.map((a, i) => [a, 1 << i]));
      SOFTBIT = SOFT.reduce((m, a) => m | BIT[a], 0);
      const byId = Object.fromEntries(D.chains.map((c) => [c.id, c]));
      S = stores.s.map(([lat, lon, i, branch]) => ({ lat, lon, c: byId[stores.chains[i]], branch: branch || "" })).filter((s) => s.c);
      for (const a of [...picked]) if (!BIT[a]) picked.delete(a);
      if (!picked.size) return;
      const again = origin.gps;
      if (again) origin = { ...origin, gps: false, label: "前回の場所" };      // 現在地が取れるまでは、前に見た場所として出す
      apply();
      aim(origin, fitZoom(origin), false);
      if (again) locate();
      else if (APP.geo && navigator.permissions) navigator.permissions.query({ name: "geolocation" }).then((p) => { if (p.state === "granted") locate(); }, () => {});
    }).catch((e) => {
      console.error(e);
      $("#list").replaceChildren(el("div", { className: "wait" }, el("p", {}, "データを読み込めませんでした。電波のよいところで試してください。"),
        button({ className: "main line", on: { click: () => { $("#list").replaceChildren(el("p", { className: "wait" }, "読み込んでいます")); load(); } } }, "もう一度読み込む")));
    });
  }
  load();

  if (APP.sw && "serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("sw.js").catch(() => {});
}
