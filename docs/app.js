"use strict";
{
  const APP = window.APP, PIC = window.PIC, GENRE = window.GENRE, DISH = window.DISH, LOGO = window.LOGO;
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
// Googleマップで探すときの店の名前（2つの店名を1つにまとめているチェーンは、看板の名前にする）と、都道府県
  const BOARD = { yudetaro: "ゆで太郎", uogashi: "沼津魚がし鮨", gabuchiki: "がブリチキン", nihonichi: "日本一", torina: "鳥ぷろ", takohai: "タコとハイボール", bricco: "カインズキッチン", shirokuc: "おひつごはん四六時中", shirokud: "おひつごはん四六時中",
    flo: "FLO PRESTIGE PARIS", kandon: "韓丼", chikuya: "知久屋", yuzuan: "ゆず庵", kamatora: "釜寅", sekishuan: "石舟庵", tsubakian: "ぎをん椿庵", torisho: "鶏笑", bariyasu: "白木屋 バリヤス酒場", kabaya: "かば屋", yakitateya: "焼きたて屋", waratako: "笑たこ", maisen: "まい泉" };
  const PREF = "北海道 青森県 岩手県 宮城県 秋田県 山形県 福島県 茨城県 栃木県 群馬県 埼玉県 千葉県 東京都 神奈川県 新潟県 富山県 石川県 福井県 山梨県 長野県 岐阜県 静岡県 愛知県 三重県 滋賀県 京都府 大阪府 兵庫県 奈良県 和歌山県 鳥取県 島根県 岡山県 広島県 山口県 徳島県 香川県 愛媛県 高知県 福岡県 佐賀県 長崎県 熊本県 大分県 宮崎県 鹿児島県 沖縄県".split(" ");
  const GENRES = [["all", "すべて"], ["k", "おこさま"], ["f", "レストラン・定食"], ["s", "すし・海鮮"], ["y", "焼肉・鍋"], ["d", "丼・麺・カレー"], ["b", "バーガー・チキン"], ["c", "カフェ・甘いもの"]];
  // 一覧と地図に出すもの。chain=公式の表で確認できる店 info=お店のサイトなどにアレルギーの案内がある店 guess=料理の種類やメニューからの推測
  const KINDS = [["all", "すべて"], ["chain", "確認ずみ", "ok"], ["info", "案内あり", "info"], ["guess", "推測", "guess"]];
  // どこまで分かっているかを表す札と、一覧の見出しに添える根拠
  const SEAL = { ok: "確認ずみ", care: "注意つき", info: "案内あり", weak: "案内あり", guess: "推測", ask: "情報なし" };
  const FROM = { ok: "公式の表で確認", info: "サイトなどに記載", guess: "料理の種類やメニューから" };
  const GROUPS = [["k", "おこさま"], ["m", "食事"], ["s", "サイド"], ["w", "デザート"], ["d", "ドリンク"], ["c", "ソース・調味料"]];
  const WHY = {
    L: "製造ラインを共有", O: "揚げ油を共用", o: "揚げ油を共用しているかも", T: "調理器具を共用", S: "工場や店内で触れる可能性",
    F: "揚げ油の原料", Q: "原料に混ざっている可能性", N: "そばと同じ湯・器具", G: "種類のわからない魚介を使用", D: "公式の表の印が食いちがっている",
    Y: "公式の表が古い", V: "名前に「ナッツ」とある（種類は書かれていない）", A: "杏仁はアーモンドと近い（公式の表に欄がない）", R: "外せる食材に入っている",
  };
  const SAY = ["使っていない", "注意", "使っている"];
  // 印の形。1品ずつの印と、お店の絵の右下に付く印で、同じものを使う
  const TICK = '<circle cx="10" cy="10" r="9.5" fill="#1f9150"/><path d="M5.5 10.4l3.1 3.1 5.9-6.3" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>';
  const WARN = '<path d="M10 2.3 18.7 17.3H1.3z" fill="#ffc21a" stroke="#6b4a00" stroke-width="1.7" stroke-linejoin="round"/><path d="M10 7.6v4.5M10 14.6v.1" stroke="#4a3000" stroke-width="2.1" stroke-linecap="round"/>';
  const RING = '<circle cx="10" cy="10" r="8.7" fill="#fff" stroke="currentColor" stroke-width="1.9"/>', line = (d) => `<path d="${d}" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>`;
  const SHAPE = [TICK, WARN, '<path d="M4.8 4.8 15.2 15.2M15.2 4.8 4.8 15.2" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>'];
  const INFO = RING + line("M10 9.3v4.9M10 5.9v.1"), WHAT = "M7.5 8a2.55 2.55 0 1 1 3.9 2.1c-.9.6-1.4 1-1.4 1.9M10 14.6v.1";
  // 確かなものは塗りつぶしか実線、推測は点線にする
  const SIGN = { ok: TICK, care: WARN, info: INFO, weak: INFO, guess: RING.replace("/>", ' stroke-dasharray="3.4 2.07"/>') + line(WHAT), none: RING + line("M6.6 10h6.8") };
  const BADGE = { ...SIGN, guess: `<circle cx="10" cy="10" r="9.5" fill="#747b6c"/><path d="${WHAT}" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>` };
  const FLAG = '<path d="M12 23.2c5.1-5.9 7.8-10 7.8-13.8a7.8 7.8 0 0 0-15.6 0c0 3.8 2.7 7.9 7.8 13.8z" fill="#34382f" stroke="#fff" stroke-width="1.4"/><circle cx="12" cy="9.3" r="3" fill="#fff"/>';      // 探した場所
  const ICON = {
    close: '<path d="M5 5l14 14M19 5 5 19"/>',
    route: '<path d="M5 20v-8a4 4 0 0 1 4-4h10M14.5 3.5 19 8l-4.5 4.5"/>',
    out: '<path d="M13.5 5H19v5.5M19 5l-8.5 8.5M9.5 6H6.5A1.5 1.5 0 0 0 5 7.5v10A1.5 1.5 0 0 0 6.5 19h10a1.5 1.5 0 0 0 1.5-1.5v-3"/>',
    glass: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/>',
    tel: '<path d="M6 3.5h3l1.5 4.5-2 1.5a12 12 0 0 0 6 6l1.5-2 4.5 1.5v3a2 2 0 0 1-2.2 2A17 17 0 0 1 4 5.7a2 2 0 0 1 2-2.2z"/>',
    map: '<path d="M12 21c4.5-4.7 6.7-8.3 6.7-11.3a6.7 6.7 0 0 0-13.4 0C5.3 12.7 7.5 16.3 12 21z"/><circle cx="12" cy="9.7" r="2.3"/>',
    copy: '<rect x="8.5" y="8.5" width="11" height="12" rx="2"/><path d="M15.5 5.5v-1a1.5 1.5 0 0 0-1.5-1.5H6A1.5 1.5 0 0 0 4.5 4.5V15A1.5 1.5 0 0 0 6 16.5"/>',
  };
  const GUIDE = window.GUIDE, TOLD = window.TOLD, PLUS = window.PLUS;
  const PLACES = [["磐田駅", 34.7101, 137.8518], ["浜松駅", 34.7036, 137.7349], ["袋井駅", 34.7413, 137.9258], ["掛川駅", 34.7694, 138.0146]];
  // 探す画面に出しておく行き先。浜松のまわりにいるときは、よく行く範囲の駅から並べる
  const NEAR = [["磐田駅", 34.7101, 137.8518], ["浜松駅", 34.7036, 137.7349], ["掛川駅", 34.7694, 138.0146], ["静岡駅", 34.9717, 138.389], ["豊橋駅", 34.7629, 137.382], ["名古屋駅", 35.1707, 136.8818], ["東京駅", 35.6812, 139.7671], ["大阪駅", 34.7025, 135.4959]];
  const FAR = [["東京駅", 35.6812, 139.7671], ["横浜駅", 35.4657, 139.6223], ["名古屋駅", 35.1707, 136.8818], ["京都駅", 34.9858, 135.7588], ["大阪駅", 34.7025, 135.4959], ["博多駅", 33.5897, 130.4207], ["札幌駅", 43.0686, 141.3508], ["那覇空港", 26.2064, 127.6465]];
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
  const words = (n) => n.split(/[ \u3000]+/).flatMap((w, i) => [i ? " " : "", el("span", {}, w)]);      // 店の名前は空白のところで折り返す
  // 1文字だけ次の行にこぼれる長さ（全角で10〜11文字）の名前は、少し小さくして1行に入れる
  const slim = (n) => {
    const w = n.split(/[ \u3000]+/).map((x) => [...x].reduce((t, ch) => t + (ch < "\u0100" ? 0.56 : 1), 0)), all = w.reduce((t, x) => t + x + 0.35, -0.35);
    return [...w, all].some((k) => k > 9 && k <= 11) ? "slim" : "";
  };
  const draw = (inner, box, attrs = 'aria-hidden="true"') => {      // このファイルに書いた図だけを渡す
    const t = document.createElement("template");
    t.innerHTML = `<svg viewBox="0 0 ${box} ${box}" ${attrs}>${inner}</svg>`;
    return t.content.firstChild;
  };
  const icon = (k) => draw(ICON[k], 24);
  // お店の画面のボタン。チェーンもそれ以外も、同じ並びで出す
  const route = (s) => `https://www.google.com/maps/dir/?api=1&destination=${s.lat},${s.lon}`, onMap = (q) => `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(q)}`;
  const acts = (l) => el("div", { className: "acts" }, l.filter(Boolean).map(([ic, t, href, say], i) => el("a", { href, "aria-label": say || t, ...(ic === "tel" ? {} : { target: "_blank", rel: "noopener" }), className: i ? "" : "go" }, icon(ic), el("span", {}, t))));
  const mark = (j) => draw(SHAPE[j], 20, `class="mk m${j}" role="img" aria-label="${SAY[j]}"`);      // 0=使っていない 1=注意 2=使っている
  // お店の絵。白いお皿に料理をのせ、縁の線と右下の印で、どこまで分かっているかを表す
  //   ok=使っていない食事がある care=注意つきの食事だけ info=お店の案内がある（weak=合う料理は少なそう） guess=推測（点線の縁と、うすい絵） none=食事が見つからない
  const HALO = { care: '<path class="halo" d="M10 2.3 18.7 17.3H1.3z"/>' };
  const sign = (k, set = SIGN) => draw((HALO[k] || '<circle class="halo" cx="10" cy="10" r="9.5"/>') + set[k], 20, `class="sg ${k}" aria-hidden="true"`);
  // 確かめていないお店の絵は、色をうすくする
  const PALE = {}, pale = (ic) => PALE[ic] || (PALE[ic] = GENRE[ic].replace(/#([\da-f]{6}|[\da-f]{3})\b/gi, (_, h) => {
    const v = (h.length === 3 ? [...h].map((x) => x + x) : h.match(/../g)).map((x) => parseInt(x, 16)), g = v[0] * 0.3 + v[1] * 0.59 + v[2] * 0.11;
    return `rgb(${v.map((x) => Math.round((x * 0.55 + g * 0.45) * 0.72 + 71))})`;
  }));
  //   ask=まだ情報のないお店、選んだ品目を使う料理が多い種類のお店。縁も印も付けず、小さく控えめに出す
  const disc = (ic, k, cls = "") => el("span", { className: `disc ${k} ${cls}`, "aria-hidden": "true" }, draw(k === "guess" || k === "ask" ? pale(ic) : GENRE[ic], 24), BADGE[k] ? sign(k, BADGE) : null);
  const seal = (k) => el("em", { className: `seal ${k}` }, SIGN[k] ? sign(k) : null, SEAL[k]);
  const face = (c) => DISH[c.id] || c.genre;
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

  let D, S, BIT, SOFTBIT, NUTBIT, mask = 0, stats = new Map(), fits = new Map();
  let origin = saved.origin || { lat: PLACES[0][1], lon: PLACES[0][2], label: PLACES[0][0] };
  let genre = "all", kind = "all", sort = "near", geoError = "", now = null, seeking = false;      // now={c,s}（チェーン）か{spot}（それ以外）
  let pref = 22;                                 // 出発地の都道府県番号。地域限定の品を出し分ける
  const picked = new Set(saved.sel || []);

  // ---- 判定 ------------------------------------------------------------
  const names = (bits) => ORDER.filter((a) => BIT[a] & bits);
  const label = (list) => {
    const all = NUTS.every((n) => list.includes(n));
    return [...ORDER.filter((n) => list.includes(n) && !(all && NUTS.includes(n))), ...(all ? ["ナッツ類"] : [])].join("・");
  };
  const brief = (list) => { const t = label(list).split("・"); return t.length > 4 ? `${t.slice(0, 3).join("・")}など${list.length}品目` : t.join("・"); };
  // しゃぶしゃぶの肉や野菜（r.b）は、だしで煮る。選んだ品目が、選べるだしのどれにも入っているか
  const noSoup = (c) => !!c.soup && c.soup.every((u) => u & mask), soupWhy = (c) => (c.soup.length > 1 ? "どのだしにも入っている" : "だしに入っている");
  // 表に欄がない品目のうち、1品ずつ「注意」にするもの。選んだ品目がひとつも載っていない店では、全部
  const unlisted = (c) => (mask & ~c.nocover ? c.nocover & ~SOFTBIT : c.nocover);
  // 0=原材料に使っていない 1=混ざる可能性・情報なし 2=使っている
  function judge(r, c) {
    if (r.u & mask) return 2;
    if (r.b && noSoup(c)) return 1;
    let p = (r.x || 0) | unlisted(c);
    for (const k in r.p) p |= r.p[k];
    return p & mask ? 1 : 0;
  }
  function reasons(r, c) {
    const out = [];
    if (r.b && noSoup(c)) {
      const all = names(c.soup.reduce((a, u) => a & u) & mask);
      out.push(all.length ? `${label(all)}：${soupWhy(c)}` : `だし：選んだもののどれかが、${soupWhy(c)}`);
    }
    for (const k in r.p || {}) if (r.p[k] & mask) out.push(`${label(names(r.p[k] & mask))}：${WHY[k]}`);
    const none = ((r.x || 0) | unlisted(c)) & mask;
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
  // その都道府県の店で売っているメニュー。地域限定の品があるチェーンだけ、都道府県ごとに分ける
  function menus(c, p = pref) {
    if (!c.local) return c.menus;
    return c.local[p] || (c.local[p] = c.menus.filter((r) => !r.r || (r.r[0] > 0 ? r.r.includes(p) : !r.r.includes(-p))));
  }
  // 種類ごとの品数。いま頼めない時間のメニューは数えない
  function stat(c, p = pref) {
    const key = c.local ? `${c.id}${p}` : c.id;
    if (stats.has(key)) return stats.get(key);
    const n = { m: [0, 0, 0], s: [0, 0, 0], k: [0, 0, 0], w: [0, 0, 0], d: [0, 0, 0], c: [0, 0, 0] };
    const meals = [new Set(), new Set()], main = c.genre === "c" ? "mkw" : "mk";      // 食事とおこさまの食事。カフェは甘いものも。同じ名前のものは1品と数える
    for (const r of menus(c, p)) {
      if (!inTime(r)) continue;
      const j = judge(r, c);
      n[r.g][j]++;
      if (j < 2 && main.includes(r.g)) meals[j].add(r.n);
    }
    [n.ok, n.care] = meals.map((x) => x.size);
    n.miss = names(c.nocover & mask);
    n.blind = (mask & ~c.nocover) === 0;      // 選んだ品目がひとつも表に載っていない店
    n.tone = n.blind ? "none" : n.ok ? "ok" : n.care ? "care" : "none";
    const what = c.genre === "c" ? "メニュー" : "食事";
    n.say = n.blind ? "選んだ品目は公式の表に載っていません" : n.ok ? `使っていない${what} ${n.ok + (c.genre === "c" ? n.s[0] : 0)}品` : n.care ? `注意つきの${what}だけ ${n.care}品`
      : n.s[0] + n.w[0] ? `食事はなし、サイドなど ${n.s[0] + n.w[0]}品` : "合うものは見つかりませんでした";
    stats.set(key, n);
    return n;
  }
  const sure = (s) => /ok|care/.test(stat(s.c, s.p).tone);      // 公式の表で、使っていない食事を確かめられた店か
  // 付いてくるソースやドレッシングがどれも食べられないとき「ソースなし」のように返す
  function without(r) {
    if (!r.w || !r.w.every((x) => x[1] & mask)) return "";
    return `${r.w.some((x) => /ドレッシング/.test(x[0])) ? "ドレッシング" : r.w.some((x) => /ソース/.test(x[0])) ? "ソース" : "添えもの"}なし`;
  }
  // 一覧に出す料理名。おこさまの食事があればそれを、なければふつうの食事を出す
  function kids(c, p) {
    return [...new Set(menus(c, p).filter((r) => r.g === "k" && inTime(r) && !judge(r, c)).map((r) => r.n.replace(/【低アレルゲン】|[(（]低アレルゲン[)）]|低アレルゲン|【離乳食】|[(（](ベビーフード|キッズ)[)）]/g, "").trim().replace(/^(おこさま|お子様|お子さま|キッズ)/, "").trim()))];
  }
  // ふつうの食事。ソースなしで頼むものが多い店は、そのことを先に出す
  function dishes(c, p) {
    const ok = menus(c, p).filter((r) => (r.g === "m" || (r.g === "w" && c.genre === "c")) && inTime(r) && !judge(r, c)), dry = ok.filter(without);
    if (!ok.length) return ["", []];
    const tag = dry.length * 2 > ok.length ? without(dry[0]) : "", cut = (r) => /除く|含まず|含みません/.test(r.n);
    const list = tag ? dry : ok.filter((r) => !without(r));
    list.sort((a, b) => (b.a || 0) - (a.a || 0) || cut(a) - cut(b) || (a.t ? 1 : 0) - (b.t ? 1 : 0));
    return [tag, [...new Set(list.map((r) => r.n.replace(/[(（][^)）]*貫[)）]/g, "").trim()))]];
  }

  // 上の種類の絞り込み。「おこさま」は、使っていないおこさまの食事があるチェーンと、お子様メニューのあるお店
  const inGenre = (c, p) => genre === "all" || (genre === "k" ? stat(c, p).k[0] > 0 : c.genre === genre);
  const spotIn = (s) => genre === "all" || (genre === "k" ? (s.f || "").includes("k") : GUIDE[s.g].k === genre);
  function km(a, b) {
    const r = Math.PI / 180, x = (b.lon - a.lon) * r * Math.cos(((a.lat + b.lat) / 2) * r), y = (b.lat - a.lat) * r;
    return Math.sqrt(x * x + y * y) * 6371;
  }
  const kmText = (d) => (d < 1 ? `${Math.max(50, Math.round(d * 20) * 50)}m` : `${d.toFixed(1)}km`);
  const nearest = (c) => c.stores.reduce((a, s) => { const d = km(origin, s); return !a || d < a[0] ? [d, s] : a; }, null);
  // 緯度経度の差でおおまかに絞ってから、距離を計算する
  function within(list, o, r) {
    const dy = r / 111, dx = dy / Math.cos((o.lat * Math.PI) / 180), out = [];
    for (const s of list) if (Math.abs(s.lat - o.lat) <= dy && Math.abs(s.lon - o.lon) <= dx) { const d = km(o, s); if (d <= r) out.push({ s, d }); }
    return out;
  }
  function findPref() {
    if (!S) return;
    const near = within(S, origin, 60);
    if (near.length) pref = near.reduce((a, b) => (b.d < a.d ? b : a)).s.p;
  }

  // ---- チェーン以外のお店 --------------------------------------------------
  // 全国で18万件ほどあるので、地図のマス目ごとのファイルを、見ているところの分だけ読む。店の多いマス目は、さらに4つに分けてある
  let SP = null, wait = 0, coming = 0;           // coming: 届くのを待っているファイルの数
  const cells = new Map();                       // "277_1102" や "285_1118_2" → 店の並び（読み込み中と読めなかったものは空）
  function files(y0, y1, x0, x1) {
    const n = SP.cell, out = [];
    for (let y = Math.floor(y0 * n); y <= Math.floor(y1 * n); y++) for (let x = Math.floor(x0 * n); x <= Math.floor(x1 * n); x++) {
      const k = `${y}_${x}`, c = SP.keys[k];
      if (typeof c === "number") out.push([k, c]);
      else if (c) c.forEach((m, q) => { const a = (y + (q >> 1) / 2) / n, b = (x + (q & 1) / 2) / n; if (m && a <= y1 && a + 0.5 / n >= y0 && b <= x1 && b + 0.5 / n >= x0) out.push([`${k}_${q}`, m]); });
    }
    return out;
  }
  const ver = () => (APP.sw && SP ? `?v=${SP.date}-${SP.rev || 0}` : "");       // 作り直したときだけ、取り直す
  const sum = (l) => l.reduce((a, x) => a + x[1], 0);
  function loadCell(k) {
    cells.set(k, []);
    coming++;
    return fetch(`data/spots/${k}.json${ver()}`).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then((d) => cells.set(k, d.s.map(([lat, lon, name, g, ci, tel, x]) => ({ lat, lon, name, g: GUIDE[SP.genre[g]] ? SP.genre[g] : "other", city: d.c[ci], tel: tel || "", ...x }))))
      .catch(() => setTimeout(() => cells.delete(k), 60000))                 // 電波がないとき。少しおいて取り直せるようにする
      .then(() => { coming--; });
  }
  // 範囲の中の店を返す。まだ読んでいないファイルは読み始めて、届いたら描き直す
  function spotsIn(list) {
    const out = [], wants = [];
    for (const [k] of list) if (cells.has(k)) for (const s of cells.get(k)) out.push(s); else wants.push(k);
    if (wants.length) Promise.all(wants.map(loadCell)).then(() => { clearTimeout(wait); wait = setTimeout(() => { refit(); drawPins(); if (seeking) drawFound(); else if (!now) drawList(); }, 30); });
    return out;
  }
  const box = (o, r) => { const dy = r / 111, dx = dy / Math.cos((o.lat * Math.PI) / 180); return [o.lat - dy, o.lat + dy, o.lon - dx, o.lon + dx]; };
  // 出発地のまわりの店。店の多い街では近くだけ、少ないところでは20kmまで広げる
  const reach = (o) => (SP && [4, 7, 12].find((r) => sum(files(...box(o, r))) > 4000)) || 20;
  const spotsNear = (o, r = reach(o)) => (SP ? within(spotsIn(files(...box(o, r))), o, r) : []);
  const bitsOf = (l) => l.reduce((m, a) => m | (a === "ナッツ" ? NUTBIT : BIT[a]), 0);
  // お店のサイトに載っていた料理のうち、選んだ品目がふつう入らないもの。[料理, 入る品目, 1=添えもの 2=それだけでは決め手にしない]
  const dishOf = (s) => (s.d || []).map((i) => SP.dish[i]).filter(([, a]) => !a || !(bitsOf(a.split("・")) & mask)).sort((a, b) => (a[2] === 1) - (b[2] === 1));
  // info=案内がある店（tier 0:主なアレルゲンを使わない料理や、抜く対応 1:選んだ品目のどれかに合う品か、表 2:相談）、guess=メニューや種類から見た候補、ask=頼めるものが分からない店（s.q は種類のほかに手がかりのない店）
  // out=選んだ品目が、ほとんどの料理に入る種類の店（ラーメンなど）。メニューにほかの料理があれば候補にする（menu）。weak=案内はあるが、合う料理が少なそうな店
  // bar=選んだ品目のうち、そのアレルギーには対応できないと書かれているもの（相談や、抜く対応の案内は使えない）。due=アレルギーのことを、いつまでに伝えるか
  function fit(s) {
    if (fits.has(s)) return fits.get(s);
    const g = GUIDE[s.g], out = !g.ok || !!(bitsOf(g.no) & mask), dish = dishOf(s), main = dish.some((x) => !x[2]), menu = main || (!out && dish.some((x) => x[2] === 2));
    const bar = [...(s.x || "")].map((k) => ({ W: "小麦", E: "卵", M: "乳" })[k]).filter((a) => a && BIT[a] & mask);
    const says = [...(s.e || "")].filter((k) => (!TOLD[k].f || bitsOf(TOLD[k].f) & mask) && !(bar.length && "SAPQ".includes(k)));
    const big = says.some((k) => TOLD[k].big), due = s.b != null && says.some((k) => "SAPQ".includes(k)) ? s.b : null;
    const tier = says.some((k) => k === "S" || k === "A") ? 0 : big || says.includes("T") ? 1 : 2;
    const v = says.length ? { kind: "info", says, out, menu, bar, due, weak: out && !big && !main, tier: Math.max(tier, bar.length || due ? 2 : due === 0 ? 1 : 0) }      // 前もって伝えないといけない店は、すぐ行ける店のうしろへ
      : bar.length || ((out || s.q) && !(g.ok && main)) ? { kind: "ask", out, bar, tier: 3 } : { kind: "guess", out, menu, tier: menu ? 0 : 1 };
    fits.set(s, v);
    return v;
  }

  const before = (n) => (n === 1 ? "前日" : n % 7 ? `${n}日前` : `${n / 7}週間前`), dueText = (n) => (n ? `${before(n)}までに連絡` : "前もって連絡"), barText = (v) => `${label(v.bar)}アレルギーは対応外`;
  // その種類のお店の、多くの料理に入る品目（選んだものだけ）
  const often = (s) => names(bitsOf(GUIDE[s.g].no || []) & mask);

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
    c.classList.toggle("low", !wide() && home.at === "low" && !now);
    c.style.setProperty("--edge", `${edgeY}px`);
  }

  // ---- 地図 ------------------------------------------------------------
  const map = L.map("map", { zoomControl: false, attributionControl: false, minZoom: APP.minZoom, maxZoom: 18, maxBounds: APP.bounds, fadeAnimation: !CALM, zoomAnimation: !CALM });
  if (matchMedia("(hover: hover)").matches) L.control.zoom({ position: "topright", zoomInTitle: "拡大", zoomOutTitle: "縮小" }).addTo(map);
  const base = { maxZoom: 18, maxNativeZoom: APP.nativeZoom, bounds: APP.bounds };
  // 地図の色を塗りかえる。陸は白、水は淡い水色、大きな道は淡い黄と緑、文字と細い線は薄い灰色にして、お店の絵を見やすくする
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
  let me = null, goal = null;                    // 現在地の点と、探した場所の印

  // 一覧に隠れていない部分の真ん中（縦の位置）。一覧を広げきっているときは、半分に戻したときの位置で考える
  const midY = () => (wide() ? H / 2 : (topY() + Math.max(edgeY, H * HALF)) / 2);
  const seen = () => { const p = map.containerPointToLatLng([map.getSize().x / 2, midY()]); return { lat: p.lat, lon: p.lng }; };
  function aim(o, zoom = map.getZoom(), slide = true) {
    const p = map.project([o.lat, o.lon], zoom).add([0, map.getSize().y / 2 - midY()]);
    map.setView(map.unproject(p, zoom), zoom, { animate: slide && !CALM });
  }
  // 食事のあるお店が3つほど入る広さにする。それが遠い町では、まわりのお店が見えるところまで近づける
  let settle = null, turning = false;            // settle: 場所を決めたとき、まわりのお店がまだ届いていなければ、その場所。届いたら広さを合わせ直す（地図に触れたあとや、届くのが遅かったときは動かさない）
  function fitZoom(o) {
    settle = null;
    if (!S || !mask) return 14;
    const d = within(S, o, 20).filter((x) => inGenre(x.s.c) && sure(x.s)).map((x) => x.d).sort((a, b) => a - b), one = 156543 * Math.cos((o.lat * Math.PI) / 180);
    const px = Math.max(60, Math.min(map.getSize().x / 2, midY() - topY() * 0.6) - 26), z = d.length ? Math.floor(Math.log2((one * px) / (d[Math.min(2, d.length - 1)] * 1000))) : 0;
    if (z > 13) return Math.min(APP.fitZoom || 16, z);
    const around = kind === "all" || kind === "guess" ? spotsNear(o, (px * one) / 2 ** 14 / 1000).filter(({ s }) => spotIn(s) && kindOf(fit(s)) !== "weak" && (kind === "all" || fit(s).kind === "guess")) : [];
    if (coming) settle = { o, till: Date.now() + 4000 };
    return around.length > (z === 13 ? 7 : 2) ? 14 : Math.max(12, z);
  }
  function refit() {
    if (!settle || turning || coming) return;
    const { o, till } = settle, z = fitZoom(o);
    if (!now && Date.now() < till && z !== map.getZoom()) aim(o, z);
  }
  map.on("zoomstart", () => { turning = true; });
  map.on("zoomend", () => { turning = false; refit(); });
  for (const t of ["pointerdown", "wheel"]) $("#map").addEventListener(t, () => { settle = null; }, { capture: true, passive: true });

  const kindOf = (v) => (v ? (v.weak ? "weak" : v.kind) : "guess");
  const bit = (s, v, cls) => disc(GUIDE[s.g].ic, kindOf(v), cls);      // チェーン以外の店

  // 地図の印の半径。確かめられた店は大きく、推測の店は小さく控えめに
  const SIZE = { ok: 22, care: 21, info: 17, weak: 14, guess: 13, none: 17, ask: 10 }, MINI = 13, sizeOf = (k) => (k === "guess" && kind === k ? 17 : SIZE[k]);      // 推測だけを見ているときは、推測も大きめに
  const ORDERED = ["ok", "care", "info", "weak", "guess", "none", "ask"];
  function pin(s, name, open, say) {
    const html = el("div", { className: "pin" }, el("b", {}, name));
    const m = L.marker([s.lat, s.lon], { icon: L.divIcon({ className: "", html, iconSize: [0, 0] }), keyboard: true }).on("click", open);
    live.set(s, m);
    pins.addLayer(m);
    const node = m.getElement();
    node.setAttribute("role", "button");
    node.setAttribute("aria-label", say);
  }
  const unpin = (s) => { if (live.has(s)) { pins.removeLayer(live.get(s)); live.delete(s); } };
  const half = (t) => [...t].reduce((a, ch) => a + (ch.charCodeAt(0) < 256 ? 7.5 : 12.8), 0) / 2 + 3;       // 店名のおよその幅の半分
  function drawPins() {
    if (!S || !mask) return;
    const z = map.getZoom(), far = z < 12, b = map.getBounds().pad(0.1), sel = now && (now.s || now.spot);
    const [y0, y1, x0, x1] = [b.getSouth(), b.getNorth(), b.getWest(), b.getEast()], inside = (s) => s.lat > y0 && s.lat < y1 && s.lon > x0 && s.lon < x1;
    // 選ぶ品の多い店、出発地に近い店を先にする。地図を動かしても順番が変わらないので、印が入れ替わらない
    //   開いている店 → 確かめられた店（食事の店が先、カフェはあと）→ 案内のある店 → 推測の店
    const rank = ({ s, k, v }) => (s === sel ? -1 : ORDERED.indexOf(k) * 10 + ((s.c ? s.c.genre : GUIDE[s.g].k) === "c" ? 5 : 0) + (s.c ? (stat(s.c, s.p).ok > 3 ? 0 : 1) : v ? v.tier || 0 : 0));
    const tidy = (l) => l.map((x) => ({ ...x, n: rank(x), d: km(origin, x.s) })).sort((p, q) => p.n - q.n || p.d - q.d);
    // 固まっているところは、画面の小さなマス目ごとに1軒だけ残す。残りは近づけると出る
    const thin = (l, cell) => {
      const had = new Set(), sx = (256 * 2 ** z) / 360 / cell, sy = sx / Math.cos((b.getCenter().lat * Math.PI) / 180);
      return l.filter(({ s }) => { const key = `${Math.floor(s.lon * sx)}_${Math.floor(s.lat * sy)}`; return s === sel || (!had.has(key) && had.add(key)); });
    };
    // チェーン。食事を確かめられなかった店は、開いているときだけ出す
    let list = tidy(S.filter((s) => s === sel || ((kind === "all" || kind === "chain") && inside(s) && inGenre(s.c, s.p) && sure(s))).map((s) => ({ s, k: stat(s.c, s.p).tone })));
    if (z < 16) list = thin(list, 30);
    // 大きな駅の前のように店の多いところでは、カフェの絵を小さくして、食事の店を見つけやすくする
    const busy = genre === "all" && list.length > 30, minor = (s) => busy && s !== sel && !!s.c && s.c.genre === "c";
    // チェーン以外は、数が多いので近づいたときだけ出す。情報のないお店は、「すべて」でいちばん近づいたとき（ほかのお店が少ない町では、もう少し手前から）
    const from = { all: { info: 12, guess: 14, ask: 16 }, chain: {}, info: { info: 10 }, guess: { guess: 13 } }[kind], cap = { info: 90, weak: 60, guess: 120, ask: 60 };
    const area = SP && z >= Math.min(...Object.values(from)) ? files(y0, y1, x0, x1) : [];
    if (area.length && sum(area) < 9000) {
      const all = spotsIn(area).filter((s) => s !== sel && inside(s) && spotIn(s)).map((s) => ({ s, v: fit(s), k: kindOf(fit(s)) })).filter((x) => !(x.k === "weak" && kind === "all")), shown = all.filter((x) => z >= from[x.v.kind]);
      const more = tidy(kind === "all" && z > 13 && z < 16 && list.length + shown.length < 10 ? all : shown);
      list.push(...thin(more, z < 16 ? 30 : 12).filter((x) => cap[x.k]-- > 0));
    }
    if (now && now.spot) list.unshift({ s: sel, k: kindOf(fit(sel)) });
    const keep = new Set(list.map((x) => x.s)), set = [], text = [], named = [];
    for (const s of [...live.keys()]) if (!keep.has(s)) unpin(s);
    const free = (x, y, r) => !set.some((q) => Math.hypot(q.x - x, q.y - y) < q.r + r + 3);
    // 空いている場所を、もとの位置から近い順に探す。moves は動かしてよい距離
    const seat = (p, r, moves) => [0, ...moves].flatMap((l) => (l ? [0, 1, 2, 3, 4, 5, 6, 7] : [0]).map((a) => [p.x + l * Math.cos((a * Math.PI) / 4), p.y + l * Math.sin((a * Math.PI) / 4), r])).find((q) => free(...q));
    const covered = (a) => text.some((q) => q.l < a.r && q.r > a.l && q.t < a.b && q.b > a.t) || set.some((q) => q.x + q.r > a.l && q.x - q.r < a.r && q.y + q.r > a.t && q.y - q.r < a.b);
    if (goal) {                                                           // 探した場所の印もよける。名前は、お店の名前より先に置く
      const p = map.latLngToContainerPoint([origin.lat, origin.lon]), node = goal.getElement().firstChild;
      node.className = "pin goal";
      set.push({ x: p.x, y: p.y - 17, r: 11 });
      named.push({ node, w: half($("b", node).textContent), x: p.x, y: p.y - 16, r: 16 });
    }
    if (z > 15 && origin.gps) { const p = map.latLngToContainerPoint([origin.lat, origin.lon]); set.push({ x: p.x, y: p.y, r: 9 }); }      // 現在地の点もよける
    for (const { s, k } of list) {
      const on = s === sel, chain = !!s.c, at = map.latLngToContainerPoint([s.lat, s.lon]);
      // 重なるとき。近づいているときは少しずらして置く（同じ建物の中の店も、これで見える）。だめなら小さく、それもだめなら出さない。近づけると出る
      const full = far || minor(s) ? MINI : sizeOf(k), main = chain || kind !== "all" || (k === "info" && z > 13), near = z > (main ? 15 : 16);
      const to = on ? [at.x, at.y, 29] : seat(at, full, near ? [1, 1.6, 2.2, 2.8].map((l) => l * full) : []) || (main && !far && seat(at, MINI, [8, 14]));
      if (!to) { unpin(s); continue; }
      const [x, y, r] = to;
      if (!live.has(s)) {
        if (chain) pin(s, s.c.short, () => openShop(s.c, s, { pin: true }), `${s.c.name} ${s.branch}、${stat(s.c, s.p).say}`);
        else pin(s, s.name.length > 9 ? `${s.name.slice(0, 8)}…` : s.name, () => openSpot(s, { pin: true }), `${s.name}、${GUIDE[s.g].t}、${k === "ask" ? "アレルギーの情報がまだないお店" : k === "guess" ? "推測のお店、原材料は未確認" : "アレルギーの案内があるお店"}`);
      }
      const node = live.get(s).getElement().firstChild;
      set.push({ x, y, r });
      if (on) { const w = half(chain ? s.c.short : s.name.slice(0, 9)) * 1.12 - 8; for (const i of [-1, -0.5, 0, 0.5, 1]) set.push({ x: x + i * w, y: y + r + 10, r: 8 }); }      // 開いている店の名前も隠さない
      if (!$(".disc", node)) node.prepend(chain ? disc(face(s.c), k) : disc(GUIDE[s.g].ic, k));
      node.className = `pin ${k}${on ? " on" : r < sizeOf(k) ? " mini" : r > SIZE[k] ? " solo" : ""}`;
      node.style.left = `${x - at.x}px`;
      node.style.top = `${y - at.y}px`;
      live.get(s).setZIndexOffset(on ? 4000 : 2000 - ORDERED.indexOf(k) * 300);
      // 店名は、絵を全部置いてから、空いているところにだけ出す
      if (on || !(chain ? far : z < 14 || ((k === "guess" || k === "ask") && kind === "all" && z < 17))) named.push({ node, w: half(chain ? s.c.short : s.name.slice(0, 9)), x, y, r, on });
      else node.classList.add("bare");
    }
    for (const { node, w, x, y, r, on } of named) {
      const at = (dx, dy) => ({ l: x + dx - w, r: x + dx + w, t: y + dy - 8, b: y + dy + 8 }), side = r + w + 3;
      const spots = on ? [["", at(0, r + 9)]] : [["", at(0, r + 9)], ["to-r", at(side, -4)], ["to-l", at(-side, -4)], ["to-t", at(0, -r - 9)]], hit = on ? spots[0] : spots.find((q) => !covered(q[1]));
      if (hit) { text.push(hit[1]); if (hit[0]) node.classList.add(hit[0]); } else node.classList.add("bare");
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
    putMe(o);
    if (zoom) aim(o, zoom);
    $("#area").hidden = true;
    findPref();
    drawList();
  }
  function putMe(o) {
    if (me) me.remove();
    if (goal) goal.remove();
    const mark = (html, iconSize, zIndexOffset) => L.marker([o.lat, o.lon], { icon: L.divIcon({ className: "", html, iconSize }), interactive: false, keyboard: false, zIndexOffset }).addTo(map);
    me = o.gps ? mark('<div class="me"></div>', [20, 20], 3000) : null;
    goal = o.gps || /^(この範囲|前回の場所|現在地)$/.test(o.label) ? null : mark(el("div", { className: "pin goal" }, draw(FLAG, 24), el("b", {}, o.label.length > 13 ? `${o.label.slice(0, 12)}…` : o.label)), [0, 0], 2600);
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
  function careWhy(c, p) {
    const t = new Map();
    for (const r of menus(c, p)) {
      if (!"mk".includes(r.g) || !inTime(r) || judge(r, c) !== 1) continue;
      for (const k in { ...r.p, ...(r.b && noSoup(c) ? { B: 1 } : {}) }) if (k === "B" || r.p[k] & mask) t.set(k, (t.get(k) || 0) + 1);
    }
    const top = [...t].sort((a, b) => b[1] - a[1])[0];
    return !top ? "公式の表に情報なし" : top[0] === "B" ? soupWhy(c) : WHY[top[0]];
  }
  function card(c, s, d) {
    const p = s ? s.p : pref, n = stat(c, p), kid = kids(c, p), [tag, list] = dishes(c, p), names = (l) => l.slice(0, 8).join("、");
    const cafe = c.genre === "c", line = n.blind ? el("span", { className: "dish care-t" }, n.say)
      : kid.length ? el("span", { className: "dish" }, el("em", { className: "kid" }, "おこさま"), names(kid))
      : n.ok ? el("span", { className: "dish" }, tag ? el("em", {}, tag) : null, names(list))
      : n.care ? el("span", { className: "dish care-t" }, "食事はすべて注意つき")
      : el("span", { className: "dish", style: "color:var(--sub)" }, cafe ? "合うメニューは見つかりませんでした" : "合う食事は見つかりませんでした");
    const more = [[tag && !cafe ? `${tag}の食事` : "食事", n.m[0]], ["サイド", n.s[0]], ["デザート", n.w[0]]].filter((x) => x[1]).map((x) => el("span", {}, `${x[0]} ${x[1]}品`));
    const miss = n.miss.filter((a) => a !== "ピスタチオ");      // ほとんどの店に載っていないので、選ぶ画面とお店のページで知らせる
    return button({ className: "card", on: { click: () => openShop(c, s, { d }) } },
      disc(face(c), n.tone),
      el("span", { className: "nm" }, c.name, " ", s && s.branch && !c.name.includes(s.branch) ? el("small", {}, s.branch) : null),
      el("span", { className: "km" }, d != null ? kmText(d) : "近くになし"),
      line,
      n.blind ? null : el("span", { className: "etc" }, n.tone === "care" ? el("span", { className: "care-t" }, careWhy(c, p)) : null, more,
        n.ok && n.care ? el("span", { className: "care-t" }, `注意つき ${n.care}品`) : null,
        miss.length && !(n.tone === "care" && careWhy(c, p).endsWith("情報なし")) ? el("span", { className: "care-t" }, `${miss.every((a) => NUTS.includes(a)) ? "一部のナッツ" : miss.length > 3 ? `${miss.length}品目` : label(miss)}は情報なし`) : null));
  }
  const cards = (list) => el("ul", { className: "cards" }, list.map((x) => el("li", {}, card(x.s.c, x.s, x.d))));
  function shelf(list) {
    return el("div", { className: "shelf" }, [...list].sort((a, b) => stat(b).ok - stat(a).ok || stat(b).care - stat(a).care)
      .map((c) => { const n = stat(c); return button({ "aria-label": `${c.name}、${n.say}`, on: { click: () => openChain(c) } }, disc(face(c), n.tone), c.name.length > 8 ? c.short : c.name); }));
  }
  // チェーン以外のお店のカード。案内がある店は書かれていること、ほかは頼みやすいものを出す
  function spotCard({ s, d }) {
    const g = GUIDE[s.g], v = fit(s), plus = [...(s.f || "")].map((k) => PLUS[k]);
    return button({ className: "card", on: { click: () => openSpot(s, { d }) } }, bit(s, v),
      el("span", { className: "nm" }, s.name), el("span", { className: "km" }, kmText(d)),
      v.kind === "info" ? el("span", { className: "dish tags" }, v.due != null ? el("em", {}, dueText(v.due)) : null, v.says.slice(0, v.due != null ? 2 : 3).map((k) => el("em", { className: TOLD[k].big ? "kid" : "say" }, TOLD[k].s || TOLD[k].t)))
        : v.kind === "ask" && v.bar.length ? el("span", { className: "dish care-t" }, barText(v))
        : v.kind === "ask" ? el("span", { className: "dish yet" }, seal("ask"), often(s).length ? `${label(often(s))}を使う料理が多い種類` : null)
        : el("span", { className: "dish yet" }, seal("guess"), (v.menu ? dishOf(s).slice(0, 4).map(([t]) => t.replace(/・.*/, "")) : g.ok.map((t) => t.replace(/（.*?）/g, ""))).join("、")),
      el("span", { className: "etc" }, el("span", {}, g.t), v.kind === "info" && v.bar.length ? el("span", { className: "care-t" }, barText(v)) : null, v.kind === "guess" ? el("span", {}, v.menu ? (s.m ? "紹介記事の料理から" : "サイトのメニューから") : "お店の種類から") : null, plus.length ? el("span", {}, plus.slice(0, 2).join("・")) : null));
  }
  const spotCards = (list) => el("ul", { className: "cards" }, list.map((x) => el("li", {}, spotCard(x))));

  function openChain(c, query) {
    const a = nearest(c);
    openShop(c, a && a[0] <= 50 ? a[1] : null, { d: a && a[0], query });
  }

  function drawGenres() {
    $("#genres").replaceChildren(...GENRES.map(([k, t]) => button({
      "aria-pressed": String(genre === k),
      on: { click: () => { genre = k; $("#list").scrollTop = 0; drawGenres(); drawList(); redrawPins(); $(`#genres [aria-pressed="true"]`).scrollIntoView({ block: "nearest", inline: "center" }); } },
    }, GENRE[k] ? draw(GENRE[k], 24) : null, t)));
    more($("#genres"));
  }

  // 押すと中身が出る行
  function tuck(t, make) {
    const more = el("div", { hidden: true }), b = button({ className: "fold", "aria-expanded": "false", on: { click: () => {
      if (!more.firstChild) more.append(...make());
      more.hidden = !more.hidden;
      b.setAttribute("aria-expanded", String(!more.hidden));
    } } }, t);
    return [b, more];
  }
  // 地図と一覧の印の説明。初めて使うときに出し、あとは見出しの横のボタンで出す
  const LEGEND = [["ok", "f", "公式の表で確認"], ["care", "noodle", "食事は注意だけ"], ["info", "rice", "お店に案内あり"], ["guess", "fish", "原材料は未確認"]];
  const TOLDKEY = 4;                             // 印の形を変えたら上げる。変わったあと、一度だけ説明を出す
  let hint = (saved.key || 0) < TOLDKEY;
  function legend() {
    return el("div", { className: "msg tip" }, el("h2", {}, "印の見かた"), el("div", { className: "key" }, LEGEND.map(([k, ic, t]) => el("span", {}, disc(ic, k), el("span", {}, el("b", {}, SEAL[k]), t)))), el("p", { className: "note" }, "点線で色のうすいお店は、行く前に必ずお店に聞いてください。絵は料理の種類です。地図を大きくすると出てくる、わくのない小さな絵は、まだ情報のないお店です。"),
      button({ className: "x", "aria-label": "印の見かたを閉じる", on: { click: () => { hint = false; saved.key = TOLDKEY; save(); drawList(); } } }, icon("close")));
  }
  function pickKind(k) {
    kind = k;
    $("#list").scrollTop = 0;
    drawList();
    redrawPins();
  }
  function drawList() {
    if (!D || !mask || seeking) return;
    const box = $("#list"), top = box.scrollTop, all = kind === "all", out = [];
    const by = new Map();                       // チェーンごとに、20km以内でいちばん近い店
    for (const x of within(S, origin, 20)) {
      const a = by.get(x.s.c);
      if (inGenre(x.s.c, x.s.p) && (!a || x.d < a.d)) by.set(x.s.c, x);
    }
    const rate = (x) => { const n = stat(x.s.c, x.s.p); return n.ok * 1000 + n.care; };
    const away = (x) => x.d + (all ? (x.s.c.genre === "c" ? 6 : 0) + (stat(x.s.c, x.s.p).tone === "care" ? 4 : 0) : 0);      // 「すべて」では、カフェと、注意つきの食事だけの店を少しうしろに
    const near = [...by.values()].sort((a, b) => (sort === "many" && kind === "chain" ? rate(b) - rate(a) : 0) || away(a) - away(b));
    const yes = near.filter((x) => sure(x.s)), no = near.filter((x) => !sure(x.s));
    // 案内ありは15km、候補は8km（少なければ20km）まで
    const got = { info: [], guess: [], ask: [] }, far = Math.min(15, SP ? reach(origin) : 15);
    for (const x of spotsNear(origin)) if (spotIn(x.s)) got[fit(x.s).kind].push(x);
    // 近い順を基本に、表や相談だけの店と、カフェやお菓子の店は少しうしろへ。同じ案内のページを使うチェーンは、いちばん近い店だけにする
    const score = (x) => x.d + fit(x.s).tier * 4 + (GUIDE[x.s.g].k === "c" ? 6 : 0), once = new Set();
    const told = got.info.filter((x) => x.d <= far).sort((a, b) => a.d - b.d).filter((x) => !x.s.u || !once.has(x.s.u) && once.add(x.s.u)).sort((a, b) => score(a) - score(b));
    const info = told.filter((x) => !fit(x.s).weak), weak = told.filter((x) => fit(x.s).weak);
    got.guess.sort((a, b) => a.d + fit(a.s).tier * 1.5 - b.d - fit(b.s).tier * 1.5);         // メニューから分かる店を、少し先に
    const close = got.guess.filter((x) => x.d <= 8), guess = close.length >= 10 ? close : got.guess.slice(0, 10);

    if (geoError) {
      out.push(el("div", { className: "msg", role: "status" }, el("p", {}, geoError),
        el("div", { className: "from" }, PLACES.map(([t, lat, lon]) => button({ on: { click: () => { geoError = ""; const o = { lat, lon, label: t }; setOrigin(o, fitZoom(o)); } } }, t))),
        el("p", { style: "margin-top:10px" }, "上の欄に駅や町の名前を入れると、ほかの場所も選べます。")));
    }
    out.push(el("div", { className: "lhead" }, el("h2", {}, origin.label === "この範囲" ? "この範囲のお店" : `${origin.label}の近く`),
      kind === "chain" ? el("div", { className: "seg", role: "group", "aria-label": "並び順" }, [["near", "近い順"], ["many", "多い順"]].map(([k, t]) =>
        button({ "aria-pressed": String(sort === k), on: { click: () => { sort = k; box.scrollTop = 0; drawList(); } } }, t)))
        : hint ? null : button({ className: "how", on: { click: () => { hint = true; box.scrollTop = 0; drawList(); } } }, "印の見かた")));
    // 地図に出ている印を、そのまま絞り込みのボタンにする
    out.push(el("div", { className: "seg kinds4", role: "group", "aria-label": "お店の見つけ方" }, KINDS.map(([k, t, s]) =>
      button({ "aria-pressed": String(kind === k), on: { click: () => pickKind(k) } }, s ? sign(s) : null, t))));
    if (hint) out.push(legend());
    if (genre === "k") out.push(el("p", { className: "note lead1" }, "使っていないおこさまの食事があるチェーンと、お子様メニューのあるお店です。"));

    // 見出しの帯。確認ずみは塗りつぶし、案内ありは実線、推測は点線。送っているあいだも上に残して、どこを見ているか分かるようにする
    const part = (k, note, ...kids) => out.push(el("section", { className: "part" }, el("h2", { className: `band ${k}` }, el("span", {}, sign(k), SEAL[k], el("small", {}, FROM[k]))), note ? el("p", { className: "note" }, note) : null, ...kids.flat().filter(Boolean)));
    const fold = (t, make) => out.push(...tuck(t, make));
    const rest = (k, n, t) => (n > 0 ? button({ className: "morebtn", on: { click: () => pickKind(k) } }, `${t}をもっと見る`, el("small", {}, `あと${n}店`)) : null);
    const TELL = "アレルギーやグルテンフリーのことが書かれているお店です。くわしくは、お店に確かめてください。";
    const MAYBE = "頼めるものがありそうなお店です。原材料は未確認なので、必ずお店に聞いてください。";
    if (all || kind === "chain") {
      const show = all ? yes.slice(0, 6) : yes;
      part("ok", null,
        yes.length ? null : el("p", { className: "wait" }, near.length ? "20km以内に、合う食事が見つかったチェーンはありませんでした。" : "20km以内に、対応しているチェーンのお店が見つかりません。"),
        cards(show), all ? rest("chain", yes.length - show.length, "確認ずみのお店") : null);
      if (!all) {
        const why = (x) => { const n = stat(x.s.c, x.s.p); return n.blind ? 2 : n.s[0] + n.w[0] ? 0 : 1; };
        ["サイドやデザートだけのチェーン", "合うものが見つからなかったチェーン", "選んだ品目が公式の表にないチェーン"].forEach((t, i) => {
          const l = no.filter((x) => why(x) === i);
          if (l.length) fold(`${t} ${l.length}店`, () => [cards(l)]);
        });
      }
    }
    if (all ? info.length : kind === "info") {
      const show = all ? info.slice(0, 4) : info.slice(0, 80);
      part("info", TELL, show.length ? null : el("p", { className: "wait" }, `${far}km以内には見つかりませんでした。地図を動かして「この範囲で探す」を押すか、「推測」も見てください。`),
        spotCards(show), all ? rest("info", info.length - show.length, "案内のあるお店") : null);
      if (!all && weak.length) fold(`案内はあるけれど、合う料理が少なそうなお店 ${weak.length}店`, () => [el("p", { className: "note" }, "ラーメンやパンなど、選んだ品目を使う料理が多い種類のお店です。食べられるものがあることもあるので、お店の表や案内を見てください。"), spotCards(weak.slice(0, 60))]);
    }
    if (all ? guess.length : kind === "guess") {
      const show = all ? guess.slice(0, 5) : guess.slice(0, 80);
      part("guess", MAYBE, show.length ? null : el("p", { className: "wait" }, "選んだ品目では、近くに候補が見つかりませんでした。"),
        spotCards(show), all ? rest("guess", guess.length - show.length, "推測のお店") : null);
    }
    // 情報のないお店は、数だけを見せておき、押すと近い順に出す
    const yet = got.ask.filter((x) => x.d <= 8).sort((a, b) => a.d - b.d);
    if (yet.length && (all || kind === "guess")) fold(`まだ情報のないお店 ${yet.length}店`, () => [el("p", { className: "note" }, "アレルギーのことが分かっていないお店と、選んだ品目を使う料理が多い種類のお店です。近い順に60店まで出しています。頼めるものがあるかは、お店に聞いてください。"), spotCards(yet.slice(0, 60))]);
    out.push(el("div", { className: "tail" },
      near.length && kind !== "info" && kind !== "guess" ? el("p", { className: "note", style: "margin-bottom:10px" }, "同じチェーンは、いちばん近い店だけを出しています。距離は直線です。") : null,
      el("p", { className: "note" }, kind === "info" || kind === "guess" ? "お店の場所と電話番号は公開データのものです。閉店や移転をしていることがあるので、行く前に電話かGoogleマップで確認してください。"
        : "「使っていない」は、公式の表の原材料に載っていないという意味です。工場や店内で混ざる可能性はゼロではないので、注文の前に公式の表とお店で確認してください。"),
      button({ className: "plain", on: { click: openAbout } }, "くわしい見かたと、データの日付")));
    if (APP.sw && IOS && !navigator.standalone && !saved.tip) {
      out.push(el("div", { className: "msg tip", style: "margin-top:14px" }, el("p", {}, "Safariの共有ボタンから「ホーム画面に追加」を選ぶと、次からアプリのように開けます。"),
        el("div", { className: "from" }, button({ on: { click: () => { saved.tip = 1; save(); drawList(); } } }, "わかった"))));
    }
    box.replaceChildren(...out.filter(Boolean));
    box.scrollTop = top;
  }

  // ---- お店やメニューを探す ------------------------------------------------
  // 旧字と新字、「ヶ」と「ケ」、記号やすき間のちがいは、そろえてから比べる
  const OLD = { 國: "国", 澤: "沢", 髙: "高", 﨑: "崎", 濱: "浜", 濵: "浜", 邊: "辺", 邉: "辺", 廣: "広", 龍: "竜", 壽: "寿", 櫻: "桜", 藏: "蔵", 齋: "斎", 齊: "斉", 嶋: "島", 冨: "富", 舘: "館", 曾: "曽", 鐵: "鉄", 榮: "栄", 萬: "万", 來: "来", 賣: "売", 圓: "円", 眞: "真", 惠: "恵", 縣: "県", 燒: "焼", 麵: "麺", 鷄: "鶏" };
  const OLDS = new RegExp(`[${Object.keys(OLD).join("")}]`, "g");
  const split = (s) => s.normalize("NFKC").toLowerCase().replace(/[ァ-ヵ]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0x60)).replace(/[ヶゖ]/g, "け").replace(OLDS, (c) => OLD[c])
    .replace(/[\s・･'’"“”&!?.,、。:;()[\]【】「」『』<>〈〉《》*#/+~〜○●◎★☆♪–—−‐-]+/g, " ").trim(), tight = (s) => s.replace(/ /g, ""), fold = (s) => tight(split(s));
  // 同じ食べものの書き方のちがい。どれで打っても見つかるように、ひとつにそろえたものも作っておく（長いものから順に）
  const SAME = [["からあげ", "(?:唐|から)(?:揚げ?|あげ)"], ["たまご", "玉子|卵|えっぐ"], ["うなぎ重", "鰻重|うな重|うなじゅう"], ["うなぎ丼", "鰻丼|うな丼|うなどん"], ["うなぎ", "鰻"], ["えび", "海老"], ["とり", "鶏|ちきん"], ["牛たん", "牛舌|ぎゅうたん"],
    ["牛丼", "ぎゅうどん|牛めし"], ["牛", "びーふ"], ["豚", "ぽーく"], ["ごはん", "ご飯|御飯|らいす|白米|白飯"], ["しょうゆ", "醤油|しょう油"], ["みそ汁", "味噌汁|みそしる"], ["みそ", "味噌"], ["まぐろ", "鮪"], ["さけ", "鮭|しゃけ"], ["かに", "蟹"], ["さば", "鯖"], ["たこやき", "たこ焼き?"], ["にんにく", "がーりっく"],
    ["おこさま", "お子(?:様|さま)|きっず|子ども|子供|こども"], ["らーめん", "らぁめん|拉麺"], ["そば", "蕎麦"], ["うどん", "饂飩"], ["親子丼", "おやこどん"], ["かつ丼", "かつどん"], ["天丼", "てんどん"], ["天ぷら", "てんぷら|天麩羅|天婦羅"], ["寿司", "すし|鮨|寿し"], ["刺身", "刺し身|さしみ|お造り"],
    ["焼肉", "焼き肉|やきにく"], ["焼鳥", "焼き鳥|やきとり"], ["焼魚", "焼き魚|焼きざかな|やきざかな"], ["焼きそば", "焼そば|やきそば"], ["お好み焼き", "お好み焼|おこのみ焼き?|おこのみやき"], ["餃子", "ぎょうざ|ぎょーざ"], ["石焼飯", "石焼き?飯"], ["ちゃーはん", "炒飯|焼き?飯|焼きめし|やきめし"], ["とんかつ", "豚かつ"], ["ばーがー", "はんばーがー"], ["ぽてと", "ふらいどぽてと|ぽてとふらい"],
    ["ぱすた", "すぱげ(?:ってぃ|てぃ|っち)ー?に?"], ["ほっとけーき", "ぱんけーき"], ["あいす", "あいすくりーむ"], ["さんど", "さんど(?:いっち|うぃっち|うぃち|ういっち)"], ["おにぎり", "おむすび"], ["茶碗蒸し", "茶わん蒸し|茶碗むし|ちゃわんむし"], ["冷奴", "冷や?やっこ|ひややっこ"], ["枝豆", "えだまめ"], ["納豆", "なっとう"], ["豆腐", "とうふ"],
    ["かゆ", "粥"], ["かき氷", "かきごおり"], ["抹茶", "まっちゃ"], ["いちご", "苺"], ["ぶどう", "葡萄"], ["珈琲", "こーひー"]];
  const SAMES = new RegExp(SAME.map((x) => `(${x[1]})`).join("|"), "g");
  // [つめて書いたもの, そのうえで言葉をそろえたもの, 区切りを残したもの, そのうえで言葉をそろえたもの]
  const both = (s) => { const a = split(s), b = a.replace(SAMES, (...m) => SAME[m.findIndex((x, i) => i > 0 && x !== undefined) - 1][0]); return [tight(a), tight(b), a, b]; };
  // 品名ではなく、「誕生日ケーキ」「おやつ」のように目的で探したとき。[入力の型, 区分, 品名の型]
  const THEME = [[/^(誕生日?|たんじょうび|ばーすで[ーい]|くりすます|お祝い|おいわい|記念日|ほーる|でこれーしょん)の?(けーき)?$/, "w", /デコレーション|ホール|アイス(クリーム)?ケーキ|バースデー|誕生日|クリスマス/],
    [/^(お?やつ|お?菓子|おかし|すいーつ|甘い(もの|物)|でざーと)$/, "w"], [/^(飲み?(もの|物)|のみもの|どりんく)$/, "d"], [/^(離乳食|りにゅうしょく|べびーふーど|赤ちゃん|あかちゃん)$/, "k", /離乳|ベビー|雑炊/],
    [/^(お子(様|さま)|おこさま|子ども|子供|こども|きっず|幼児)(めにゅー|食|ごはん|ご飯|用|向け)?$/, "k"]];
  const suits = (r, t) => r.g === t[1] && (!t[2] || t[2].test(r.n));
  // 短い言葉は、「カマ天 一本」に「天一」が合うように、別の言葉をまたいで合うことがあるので、区切りを残したもので見る
  // w.loose は、のばす音や小さい「っ」のちがい（ハンバガー、スタバックス）。ふつうに探して何もないときだけ使う
  const lax = (t) => t.replace(/[ーっ]/g, "");
  const fits1 = (f, w) => (w.loose ? (f[4] || (f[4] = lax(f[0]))).includes(w.loose) : w[0].length > 3 ? f[0].includes(w[0]) || f[1].includes(w[1]) : f[2].includes(w[0]) || f[3].includes(w[1]));
  // w.all は、空けて打った言葉（「子供 カレー」）。続けて書いたものにも、ひとつずつにも合えばよい
  const inText = (f, w) => fits1(f, w) || (!!w.stem && fits1(f, w.stem)) || (!!w.all && w.all.every((x) => fits1(f, x)));
  const has = (r, w) => (!!w.theme && suits(r, w.theme)) || inText(r.f || (r.f = both(r.n)), w);
  // 「卵なし ケーキ」の「卵なし」。選んだ品目での判定はいつもしているので、ほかの言葉で探す。選んでいない品目のときは w.lack に入れて、画面で知らせる
  const FREE = /(卵|玉子|たまご|タマゴ|小麦粉?|こむぎ|牛?乳(?:製品)?|そば|えび|かに|ナッツ類?|アレルギー|アレルゲン)(?:なし|無し|ぬき|抜き|不使用|フリー|対応)の?/g;
  const lacks = (l) => [...new Set(l.map((t) => (/卵|玉子|たまご|タマゴ/.test(t) ? "卵" : /麦|むぎ/.test(t) ? "小麦" : /乳/.test(t) ? "乳" : /ナッツ/.test(t) ? "ナッツ類" : t)).filter((t) => (t === "ナッツ類" ? (mask & NUTBIT) !== NUTBIT : BIT[t] && !(mask & BIT[t]))))];
  const lackNote = (w) => (w && w.lack.length ? el("p", { className: "msg" }, `${w.lack.join("と")}は選ばれていないので、印に入っていません。除くときは、上の「変更」で選んでください。`) : null);
  // ローマ字入力の途中は、最後の子音を外して探す。空なら null
  function need(v, typing) {
    const raw = typing ? v.replace(/([ぁ-んァ-ン一-龠])[a-zａ-ｚ]+$/i, "$1") : v, free = [...raw.matchAll(FREE)].map((m) => m[1]), core = raw.replace(FREE, " ").replace(/屋さん(?=\s|$)/g, "屋"), t = fold(core) ? core : raw, w = both(t), all = t.trim().split(/\s+/).map(both).filter((x) => x[0]);
    if (!w[0]) return null;
    w.theme = THEME.find((x) => x[0].test(w[0]));
    w.lack = lacks(free);
    const shop = /^(?!居酒)(.{2,}?)屋$/.exec(w[0]);                // 「うなぎ屋」は「うなぎ」でも探す
    if (shop) w.stem = both(shop[1]);
    if (all.length > 1) w.all = all;
    return w;
  }
  const WISH = ["誕生日ケーキ", "おやつ", "アイス", "カレー", "ハンバーグ", "ポテト"];                  // 探す画面に出しておく言葉
  // チェーンの名前との合いかた。0=同じ 1=書き出しが同じ 2=途中に入っている 9=ちがう。正式な名前のほか、読みと略称（c.yomi）でも見る
  const flat = (l) => [...new Set(l.flatMap((x) => both(x).slice(0, 2)).filter(Boolean))];
  const keysOf = (c) => c.keys || (c.sign = flat([c.name, c.short]), c.sorts = flat((c.kind || "").split(" ")), c.keys = [...c.sign, ...flat((c.yomi || "").split(" "))]);
  const level = (c, q, f = (x) => x) => keysOf(c).reduce((a, x, i) => { const k = f(x); return Math.min(a, k === q ? 0 : k.startsWith(q) ? 1 : q.length > 1 && i < c.sign.length && k.includes(q) ? 2 : c.sorts.includes(q) ? 1.5 : 9); }, 9);
  // 「ガスト ハンバーグ」「スシロー浜松」のように、チェーンの名前に続けて打ったとき、残りの言葉を返す
  function after(c, w) {
    const q = w[0], k = keysOf(c).filter((x) => x.length > 1 && q.length > x.length && q.startsWith(x)).sort((a, b) => b.length - a.length)[0];
    if (k) return q.length > k.length + 1 || /[一-龠]/.test(q) ? q.slice(k.length) : "";
    const rest = w.all ? w.all.filter((x) => level(c, x[0]) > (x[0].length > 2 ? 2 : 1.5)) : [];
    return w.all && rest.length < w.all.length ? rest.map((x) => x[0]).join("") || "\n" : "";      // "\n"=どの言葉もチェーンの名前に合っている
  }
  // 1文字ちがい、2文字ちがいの名前を探すための、文字の差の数
  function gap(a, b) {
    let p = [], c = [...Array(b.length + 1).keys()];
    for (let i = 1; i <= a.length; i++) {
      const n = [i];
      for (let j = 1; j <= b.length; j++) {
        n[j] = Math.min(c[j] + 1, n[j - 1] + 1, c[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) n[j] = Math.min(n[j], p[j - 2] + 1);
      }
      p = c;
      c = n;
    }
    return c[b.length];
  }
  const close = (c, q) => Math.min(...keysOf(c).filter((k) => k.length > 2 && Math.abs(k.length - q.length) < 3).map((k) => gap(k, q)), 9);
  let homeAt = "half", target = null;
  // 行き先（駅・市区町村・商業施設・施設・町など）。一覧を出し終わったら読んでおく
  let PL = null, plWait = null;
  const plain = (f) => f.replace(/(?:駅|停留場|市|区|町|村)$/, "");
  function loadPlaces() {
    if (plWait) return;
    plWait = fetch(`data/places.json${ver()}`).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).then((d) => {
      const pre = d.pref.map(fold), city = d.city.map(fold), END = /(?:し|く|ちょう|まち|むら|そん)$/;
      PL = d.p.map(([name, k, p, c, lat, lon, yomi]) => {
        const f = fold(name), cut = k === 1 ? f.replace(/^[^郡]+郡(?=.+[町村]$)/, "") : f, y = (yomi || "").split(" ").map(fold).filter(Boolean);
        return { name, k, sub: [d.pref[p], c < 0 ? "" : d.city[c]].join("").replace(k === 1 ? name : "\u0000", ""), lat, lon, f, same: [f, plain(f), cut, plain(cut)], y, z: k === 1 ? y.map((x) => x.replace(/^.*ぐん/, "").replace(END, "")) : y, full: pre[p] + (k === 1 || c < 0 ? "" : city[c]) + f };
      });
      if (seeking) drawFound();
    }).catch(() => { plWait = null; });
  }
  // 「磐田市見付」「イオン浜松市野」のように、とびとびに合うか。2文字以上のかたまり3つまでなら、その数を返す
  function pieces(f, q) {
    let at = 0, n = 0;
    for (let i = 0; i < q.length;) {
      let j = q.length, x = -1;
      for (; j > i + 1; j--) if ((x = f.indexOf(q.slice(i, j), at)) >= 0) break;
      if (x < 0 || ++n > 3) return 0;
      at = x + j - i;
      i = j;
    }
    return n;
  }
  // 名前が合う場所を5つまで。v は合いかた（1未満なら、名前か読みがそのまま同じ）
  function placeHits(word) {
    const q = word.replace(/駅(?:前|.{1,3}口|周辺|付近|の?近く|のそば|あたり)$/, "駅");
    if (!PL || !q || /^\d+$/.test(q)) return [];
    const out = [], add = (v, p) => out.push({ v, p, d: km(origin, p) });
    for (const p of PL) {
      const at = p.f.indexOf(q), v = p.same.includes(q) ? 0 : p.y.includes(q) || p.z.includes(q) ? 0.5 : q.length < 2 ? 9 : at === 0 ? 1 : p.y.some((k) => k.startsWith(q) || (k.length === 12 && q.startsWith(k))) ? 1.5 : at > 0 ? 2 : 9;
      if (v < 9) add(v, p);
    }
    if (!out.some((x) => x.v < 2) && q.length > 3) {                      // 市の名前から書いたもの、番地まで書いたもの、「浜松駅前」のように続けたもの
      const s = q.replace(/\d.*$/, ""), t = s.replace(/市[^市区]{1,3}区/, "市");      // 区の名前が変わった市があるので、区を外した形でも見る
      for (const x of s === t ? [s] : [s, t]) if (x.length > 3 && !out.length) for (const p of PL) if (p.f.length > 1 && p.full.includes(x.slice(0, 2))) { const n = pieces(p.full, x); if (n && (p.full.endsWith(x.slice(-2)) || n < 3)) add(p.full.endsWith(x) ? 0.8 : 2 + n / 10, p); }
      if (!out.length) for (const p of PL) if (p.f.length > 2 && q.startsWith(p.f)) add(3 - p.f.length / 20, p);
    }
    // 名前がそのまま同じ場所がいくつもあるときは、お店の多い街を先に
    for (const x of out) if (x.v < 1) x.big = S ? within(S, x.p, 3).length : 0;
    const rank = (x) => x.v - Math.min(0.4, (x.big || 0) / 300) + (x.v < 1 ? [0, 0.1, 0.2, 0.4, 0.15, 0.2, 0.3] : [0.15, 0.1, 0.05, 0.4, 0, 0.2, 0.3])[x.p.k] + x.p.f.length / 100 + Math.min(500, x.d) / 1000;      // 同じくらい合うなら、近いほうを先に
    return out.sort((a, b) => rank(a) - rank(b)).slice(0, 5);
  }
  // 行き先を出発地にする。探す画面を閉じてから動かす
  function goTo(o) {
    target = o;
    saved.went = [[o.label, o.lat, o.lon], ...(saved.went || []).filter((x) => x[0] !== o.label)].slice(0, 5);
    save();
    back();
  }
  const placeRow = (name, sub, lat, lon) => button({ className: "hit place", on: { click: () => goTo({ lat, lon, label: name }) } }, icon("map"), el("span", { className: "nm" }, name, " ", sub ? el("small", {}, sub) : null));
  // 住所は国土地理院の検索に問い合わせる。ボタンを押したときと、住所のような言葉で「検索」を押したときだけ送る
  let asked = null;                              // いちど探した住所の結果。ほかのデータが届いて描き直すときにも残す
  function askAddress(v, box, shown) {
    const q = fold(v), town = q.replace(/\d.*$/, "").length > 1 ? q.replace(/\d.*$/, "") : q;
    box.replaceChildren(el("p", { className: "wait", role: "status" }, "住所を探しています"));
    fetch(`https://msearch.gsi.go.jp/address-search/AddressSearch?q=${encodeURIComponent(v)}`).then((r) => r.json()).then((d) => {
      // 似た名前も返ってくるので、打った言葉をよく含むものから、近い順に
      const like = (t, w) => { let i = 0, n = 0; while (i < w.length) { let j = w.length; while (j > i && !t.includes(w.slice(i, j))) j--; if (j > i + 1) n += j - i; i = Math.max(j, i + 1); } return Math.round((n / w.length) * 10); };
      const l = d.map((x) => ({ t: x.properties.title.normalize("NFKC"), lat: x.geometry.coordinates[1], lon: x.geometry.coordinates[0] })).map((x) => { const f = fold(x.t); return { ...x, f, s: like(f, town), all: like(f, q), d: km(origin, x) }; })
        .filter((x) => x.s >= 7 && x.f.includes(town.slice(-2)) && !shown.includes(x.f)).sort((a, b) => b.all - a.all || b.s - a.s || a.d - b.d).slice(0, 6);
      box.replaceChildren(...(l.length ? [el("h2", { className: `sec${box.previousSibling ? "" : " first"}` }, "住所"), ...l.map((x) => placeRow(x.t, "", x.lat, x.lon))]
        : [el("p", { className: "wait" }, shown.length ? "くわしい番地は見つかりませんでした。町の名前から選んでください。" : "この住所は見つかりませんでした。町の名前までにすると、見つかることがあります。")]));
    }).catch(() => { asked = null; box.replaceChildren(el("p", { className: "wait" }, "いまは住所で探せませんでした。駅や市の名前で試してください。")); });
  }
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
    loadPlaces();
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
    if (target) {
      const o = target;
      target = null;
      geoError = "";
      home.to("half", still);
      return setOrigin(o, fitZoom(o));
    }
    drawList();
    home.to(homeAt, still);
  }
  const seenText = new Map(), once = (t) => seenText.get(t) || (seenText.set(t, both(t)), seenText.get(t));      // 種類や料理の名前は何度も出てくるので、そろえたものを取っておく
  function drawFound(typing, enter) {
    const v = $("#q").value, box = $("#list");
    let w = need(v, typing);
    $("#qc").hidden = !v;
    box.scrollTop = 0;
    if (!D) return;
    if (!w) {
      const went = (saved.went || []).map(([t, lat, lon]) => [t, lat, lon]), names = new Set(went.map((x) => x[0]));
      const chips = [...went, ...(!APP.geo ? PLACES : km(origin, { lat: 34.7036, lon: 137.7349 }) < 90 ? NEAR : FAR).filter(([t, lat, lon]) => !names.has(t) && km(origin, { lat, lon }) > 1)].slice(0, 7);
      const near = D.chains.filter((c) => { const a = nearest(c); return a && a[0] <= 30; }), far = D.chains.filter((c) => !near.includes(c));
      const ask = (t) => { $("#q").value = t; $("#q").blur(); drawFound(); };
      return box.replaceChildren(el("h2", { className: "sec first" }, "食べものから"),
        el("div", { className: "chips go2" }, WISH.map((t) => button({ className: "chip", on: { click: () => ask(t) } }, t))),
        el("h2", { className: "sec" }, "場所から"),
        el("div", { className: "chips go2" }, chips.map(([t, lat, lon]) => button({ className: "chip", on: { click: () => goTo({ lat, lon, label: t }) } }, t))),
        ...(near.length ? [el("h2", { className: "sec" }, "近くにあるチェーン"), shelf(near)] : []), ...(far.length ? [el("h2", { className: "sec" }, "ほかの地域のチェーン"), shelf(far)] : []));
    }
    if (!PL) loadPlaces();
    const whole = w, q = w[0], v1 = v.trim();
    let named = [], hits = [], places = w.theme ? [] : placeHits(q);
    const far = (h) => (h.at && h.at[0] <= 50 ? h.at[0] : 999), from = (list) => list.map((x) => [km(origin, x), x]).sort((a, b) => a[0] - b[0]);
    const kanji = /[一-龠]|.{3}/, gather = () => {
      named = [];
      hits = [];
      for (const c of D.chains) {
        const at = nearest(c), p = at && at[0] <= 50 ? at[1].p : pref, lv = w.loose ? level(c, w.loose, lax) : Math.min(level(c, q), level(c, w[1]));
        if (lv < 9) { named.push({ c, at, lv }); continue; }
        const find = (x) => { const seen = new Set(); return menus(c, p).filter((r) => has(r, x) && !seen.has(r.n) && seen.add(r.n)).map((r) => ({ r, j: judge(r, c) })).sort((a, b) => a.j - b.j || (b.r.g === "k") - (a.r.g === "k")); };
        const menu = find(w), rest = menu.length || w.loose ? "" : after(c, w), more = rest.trim() ? find(need(rest)) : [];
        if (menu.length || more.length) hits.push({ c, at, menu: menu.length ? menu : more, word: menu.length ? (w.loose ? menu[0].r.n : w === whole ? v1 : w[0]) : rest });
        else if (rest === "\n") named.push({ c, at, lv: 1 });
        else if (rest) {                           // メニューになければ、店の名前か、町や駅の名前として見る
          const shops = from(c.stores.filter((x) => { const f = x.branch ? fold(x.branch) : ""; return f.startsWith(rest) || (kanji.test(rest) && f.includes(rest)); })), spot = shops.length || !kanji.test(rest) ? null : placeHits(rest).find((x) => x.v < 1 && x.d < 120);
          const by = spot ? c.stores.map((x) => [km(spot.p, x), x]).filter((x) => x[0] < 12).sort((a, b) => a[0] - b[0]).slice(0, 3).map((x) => [km(origin, x[1]), x[1]]) : [];
          named.push({ c, at, lv: shops.length ? 0 : by.length ? 0.5 : 1, shops: shops.length ? shops.slice(0, 5) : by.length ? by : null, weak: !shops.length && !by.length });
        }
      }
    };
    gather();
    // 「ハンバーグ 磐田」のように、場所と料理を並べたとき。場所は行き先として出し、残りの言葉で探す
    const solid = () => hits.length || named.some((h) => !h.weak);
    if (w.all && !places.length && !solid()) {
      const at = w.all.map((x) => placeHits(x[0]).find((y) => y.v < 1)), i = at.findIndex(Boolean), rest = v1.split(/\s+/).filter((_, k) => k !== i).join(" ");
      if (i >= 0 && need(rest)) { places = [at[i]]; w = need(rest); gather(); }
    }
    if (hits.length || places.length || named.some((h) => !h.weak)) named = named.filter((h) => !h.weak);      // 「ガスト ハンバーグ」の「ハンバーグ」だけに合った店は、ほかに合うものがあれば出さない
    if (!named.length && !hits.length && !places.length && q.length > 3 && lax(q).length > 2) { w.loose = lax(q); gather(); }
    hits.sort((a, b) => (a.word === v1) - (b.word === v1) || a.menu[0].j - b.menu[0].j || far(a) - far(b));
    const way = (h) => (h.shops ? h.shops[0][0] : far(h));
    named.sort((a, b) => (a.lv > 1.5) - (b.lv > 1.5) || (far(a) > 50) - (far(b) > 50) || (a.shops ? a.lv : 0) - (b.shops ? b.lv : 0) || (a.lv > 0.5) - (b.lv > 0.5) || way(a) - way(b));
    // チェーン以外は、いまの場所の近くで名前が合うもの
    //   名前に無くても、料理の種類（うなぎ、焼き鳥など）、サイトのメニュー、お店の案内（米粉、グルテンフリーなど）にあれば出す
    const nameOf = (x) => x.s.nf || (x.s.nf = both(x.s.name)), blank = (x) => fit(x.s).kind === "ask";
    const kinds = (x) => (blank(x) ? [] : [GUIDE[x.s.g].t, ...dishOf(x.s).map((d) => d[0]), ...(fit(x.s).says || []).map((k) => `${TOLD[k].t} ${TOLD[k].q || ""}`)].map(once));
    //   「パン」が「テッパン酒場」に合わないように、かな2文字までの言葉は、名前の中の区切りから始まるものだけ
    const seed = whole.stem || whole, tiny = /^[ぁ-んー]{1,2}$/.test(seed[0]) && seed[1] === seed[0] ? [new RegExp(`(?:^|[^ぁ-んー]|の)${seed[0]}(?:$|[^ぁ-んー]|[のやと])`), new RegExp(`(?:^|[^ぁ-んー])${seed[0]}`)] : null;
    const suit = (x) => { const w = whole, f = nameOf(x), n = tiny ? (tiny[0].test(f[2]) ? 2 : tiny[1].test(f[2]) ? 0.5 : 0) : inText(f, w) ? 2 : 0; if (n > 1) return n; const k = q.length > 1 ? kinds(x) : []; return k.some((f) => inText(f, w)) || (w.all && w.all.every((y) => [nameOf(x), once(x.s.city || ""), ...k].some((f) => fits1(f, y)))) ? 1 : n; };
    const mine = spotsNear(origin).map((x) => ({ ...x, m: suit(x) })).filter((x) => x.m).sort((a, b) => b.m - a.m || a.d - b.d);
    const own = mine.filter((x) => !blank(x)).slice(0, 40), yet = mine.filter(blank).slice(0, 40), cap = hits.length > 2 ? 3 : 6, few = yet.length < 3 || !(own.length || hits.length || named.length);
    // 並べる順。名前がそのまま同じ場所は上に。チェーンの名前にも合うなら、近くの場所だけ上に。料理の言葉でもあるときは下に
    const lead = named.some((h) => h.lv < 2 && far(h) < 999);
    if (lead) places = places.filter((x) => x.v <= 1);
    const first = places[0], other = named.length + hits.length, town = !!first && first.v < 1 && (first.d < 60 || first.big > 60);      // town=近くか、お店の多い街（行き先として探したと見る）
    const top = !!first && (lead ? town && !named.some((h) => !h.lv) : other < 3 || w !== whole || (first.v === 0 && town));
    if (named.filter((h) => h.shops).length > 2) for (const h of named) if (h.shops) h.shops = h.shops.slice(0, 1);
    const list = (l) => el("ul", { className: "cards" }, l.flatMap((h) => (h.shops || [far(h) < 999 ? h.at : [null, null]]).map(([d, x]) => el("li", {}, card(h.c, x, d)))));
    const part = {
      place: places.length ? ["場所", places.map(({ p }) => placeRow(p.name, p.sub, p.lat, p.lon))] : null,
      chain: named.length ? ["チェーン", [list(named.slice(0, 8)), ...(named.length > 8 ? tuck(`ほかに${named.length - 8}チェーン`, () => [list(named.slice(8))]) : [])]] : null,
      shop: mine.length ? ["近くのお店", [
        own.length || few ? spotCards([...own.slice(0, cap), ...(few && own.length <= cap ? yet : [])]) : null,
        ...(own.length > cap ? tuck(`ほかに${own.length - cap}店`, () => [spotCards(own.slice(cap))]) : []),
        ...(yet.length && !(few && own.length <= cap) ? tuck(`情報のないお店 ${yet.length}店`, () => [spotCards(yet)]) : [])].filter(Boolean)] : null,
      menu: hits.length ? ["チェーンのメニュー", hits.map((h) => button({ className: "hit", on: { click: () => openChain(h.c, h.word) } },
        el("span", { className: "top" }, el("span", { className: "nm" }, h.c.name, " ", far(h) < 999 && h.at[1].branch ? el("small", {}, h.at[1].branch) : null), el("span", { className: "km" }, far(h) < 999 ? kmText(h.at[0]) : "近くになし")),
        el("span", { className: "found" }, h.menu.slice(0, 3).flatMap(({ r, j }) => [mark(j), el("span", {}, r.n, " ", r.t ? el("i", {}, r.t) : null,
          j === 2 ? el("small", { className: "g2" }, label(names(r.u & mask))) : j === 1 ? el("small", { className: "g1" }, reasons(r, h.c)[0].split("：")[1]) : without(r) ? el("small", { className: "g1" }, `${without(r)}の場合`) : null)])),
        h.menu.length > 3 ? el("span", { className: "more" }, `ほか${h.menu.length - 3}品`) : null)), `${hits.length}チェーン`] : null,
    };
    const tail = own.length || !hits.length ? ["shop", "menu"] : ["menu", "shop"], gone = named.length && !named.some((h) => h.lv < 1 || far(h) < 999);      // gone=名前の一部が合うだけで、近くに店がないチェーン
    const order = [...(top ? ["place"] : []), ...(gone ? [] : ["chain"]), ...(!top && first && first.v < 1 && named.length ? ["place"] : []), ...tail, "chain", "place"].filter((k, i, a) => a.indexOf(k) === i);
    const out = order.filter((k) => part[k]).flatMap((k, i) => [el("h2", { className: `sec${i ? "" : " first"}` }, part[k][0], part[k][2] ? el("small", { role: "status" }, part[k][2]) : null), ...part[k][1]]);
    const post = /^〒?\d{3}-?\d{4}$/.test(v1.normalize("NFKC")), none = !out.length;
    if (none) {
      out.push(el("p", { className: "wait", role: "status" }, post ? "郵便番号では探せません。町や駅の名前を入れてください。" : `「${v1}」は見つかりませんでした。`));
      if (!post) out.push(el("p", { className: "wait near" }, "チェーンのほかのお店は、いま見ている場所の近くだけを探しています。遠くのお店は、先に駅や町の名前で場所を選んでください。"));
      const like = q.length > 2 ? D.chains.map((c) => ({ c, at: nearest(c), n: close(c, q) })).filter((h) => h.n <= (q.length < 5 ? 1 : 2)).sort((a, b) => a.n - b.n || far(a) - far(b)).slice(0, 3) : [];
      if (like.length) out.push(el("h2", { className: "sec" }, "もしかして"), list(like));
    }
    // 住所らしい言葉で「検索」を押したら、そのまま探す。ほかは、見つからないときにボタンを出す
    const put = (n) => (/\d/.test(v1) ? out.unshift(n) : out.push(n));          // 番地まで書いてあるときは、住所の結果をいちばん上に
    if (asked && asked.v === v1) put(asked.box);
    else if (!typing && !post && v1.length > 2 && !other && (!places.length || /\d/.test(v1))) {
      const ask = () => { asked = { v: v1, box: el("div", {}) }; askAddress(v1, asked.box, places.map((x) => x.p.full)); return asked.box; };
      if (enter && /[都道府県市区町村郡]|丁目|番地|\d/.test(v1)) put(ask());
      else { const b = button({ className: "plain under", on: { click: () => b.replaceWith(ask()) } }, `「${v1}」を住所として探す`); out.push(none ? el("div", { className: "mid" }, b) : b); }
    }
    box.replaceChildren(...[lackNote(whole), ...out].filter(Boolean));
  }

  // ---- お店のメニュー -----------------------------------------------------
  const days = (s) => Math.floor((Date.now() - new Date(`${s}T00:00:00+09:00`)) / 864e5);
  // 「12月24日」。今年でなければ年も、日がわからなければ月までを書く
  const md = (s) => { const m = /^(\d+)-(\d+)(?:-(\d+))?$/.exec(s || ""); return m ? `${+m[1] === new Date().getFullYear() ? "" : `${m[1]}年`}${+m[2]}月${m[3] ? `${+m[3]}日` : ""}` : ""; };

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
    const p = s ? s.p : pref, n = stat(c, p);
    const all = menus(c, p).map((r) => ({ r, j: judge(r, c) }));
    const cats = GROUPS.map(([g, t]) => ({ g, t, l: all.filter((x) => x.r.g === g), n: n[g] })).filter((x) => x.l.length);
    const first = (g, j) => cats.find((x) => x.g === g && x.n[j]);
    const most = (j) => cats.filter((x) => (x.g === "s" || x.g === "w") && x.n[j]).sort((a, b) => b.n[j] - a.n[j])[0];
    // 最初に開く分類。食事に合うものがなければ、サイドとデザートのうち、合うものの多いほう
    let cat = first("k", 0) || first("m", 0) || (c.genre === "c" && first("w", 0)) || first("k", 1) || first("m", 1) || most(0) || most(1) || cats[0], word = query || "", asking = !!query;
    const open = new Set(["c"]);                 // 「使っている」を開いてある分類。ソースは最初から見せる
    if (d == null && s) d = km(origin, s);
    const sign = BOARD[c.id] || c.name.replace(/[（(].*?[）)]/g, ""), place = onMap(s ? `${sign} ${s.branch.replace(/（.*?）/g, "")} ${PREF[s.p - 1]}` : sign);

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
      if (w && w.lack.length) out.push(lackNote(w));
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
    if (n.miss.length) notes[n.miss.some((a) => a !== "ピスタチオ") ? "unshift" : "push"]([`${n.miss.length > 1 && n.miss.every((a) => NUTS.includes(a)) ? "一部のナッツ" : n.miss.length > 2 ? `${n.miss.length}品目` : label(n.miss)}は不明`, `${label(n.miss)}は公式の表に載っていないので、判定できません。`]);      // ピスタチオは、ほとんどの表にまだ欄がない
    if (noSoup(c)) notes[c.menus.some((r) => r.b && r.g === "m") ? "unshift" : "push"]([soupWhy(c).replace("だし", "鍋のだし"), `${label(names(c.soup.reduce((a, u) => a & u) & mask)) || "選んだもののどれか"}が、${c.soup.length > 1 ? "どの鍋のだしにも" : "鍋のだしに"}入っています。だしで煮る肉や野菜は「注意」にしています。お湯で煮られるかなどは、お店に聞いてください。`]);
    if (old > 14) notes.unshift([`${old}日前のデータ`, "公式の表をしばらく読み取れていません。必ず公式の表も見てください。"]);
    const where = [s && s.branch, s ? `${origin.label === "この範囲" ? "地図の中心" : origin.label}から${kmText(d)}` : "近くにお店が見つかりません"].filter(Boolean).map((v) => el("span", {}, v));
    const near = s ? branches(c, s) : [], sibs = el("div", { className: "sibs", hidden: true }, el("p", {}, "ほかの店"),
      near.map(([k, x]) => button({ on: { click: () => openShop(c, x, { d: k }) } }, el("span", {}, x.branch || c.name), el("small", {}, kmText(k)))));
    const spot = near.length
      ? button({ className: "spot", "aria-expanded": "false", on: { click: () => { sibs.hidden = !sibs.hidden; spot.setAttribute("aria-expanded", String(!sibs.hidden)); scroll.scrollTop = 0; } } }, ...where)
      : el("p", {}, ...where);
    scroll.append(sibs,
      acts([s && ["route", "経路", route(s), "Googleマップで経路を見る"], ["map", "Googleマップ", place, "Googleマップで見る"], ["out", "公式の表", (c.doc || c.url).replace("{p}", p)]]),
      ...[notesBox(notes)].filter(Boolean), bar, menu,
      el("p", { className: "date" }, `${when ? `公式の表は${when}更新。` : ""}このアプリには${md(c.fetched)}に取り込みました。原材料は予告なく変わることがあります。注文の前に、公式の表とお店で確認してください。`));
    shop.node.replaceChildren(
      el("div", { className: "grab" }, button({ className: "handle", "aria-label": "メニューを広げる" }),
        el("div", { className: "who" }, disc(face(c), n.tone, "big"), el("div", {}, el("h1", { id: "shopName", tabIndex: -1, className: slim(c.name) }, ...words(c.name)), spot),
          button({ className: "x", "aria-label": "閉じる", on: { click: back } }, icon("close")), el("p", { className: `stand ${n.tone}` }, n.tone === "ok" ? seal("ok") : null, el("span", {}, n.say)))),
      scroll);
    drawBar();
    drawMenu();
  }

  // 同じチェーンの、近い店（いま開いている店は除く）
  const branches = (c, s) => c.stores.filter((x) => x !== s).map((x) => [km(origin, x), x]).filter((x) => x[0] <= 30).sort((a, b) => a[0] - b[0]).slice(0, 8);

  // お店の案内に付いている条件。対応していない品目、いつまでに伝えるか、症状が重い人のこと
  const limits = (s, v) => [
    v.bar.length ? [barText(v), `${label(v.bar)}アレルギーへの対応は、できない、または難しいと書かれています。`] : null,
    v.due ? [dueText(v.due), `アレルギーのことは、利用する日の${before(v.due)}までに伝えるように書かれています。それよりあとだと、対応してもらえないことがあります。`]
      : v.due === 0 ? [dueText(0), "当日に伝えても、対応できない、または難しいことがあると書かれています。予約のときに伝えてください。"] : null,
    (s.x || "").includes("h") ? ["症状が重いとき", "症状が重い人への対応は、できない、または断ることがあると書かれています。"] : null].filter(Boolean);
  // チェーン以外のお店のページ
  function drawSpot(s, d) {
    const g = GUIDE[s.g], v = fit(s), info = v.kind === "info", want = names(mask), nuts = NUTS.every((a) => want.includes(a));
    if (d == null) d = km(origin, s);
    const site = s.w || (s.u && !/\.pdf|allerg/i.test(s.u) ? s.u : ""), body = [];
    if (info) {
      const told = v.says, some = told.some((k) => "WENMVPwv".includes(k)), open = told.some((k) => !TOLD[k].f), left = want.filter((a) => !told.some((k) => TOLD[k].f && k !== "K" && TOLD[k].f.includes(a)));
      body.push(el("section", { className: "box yes" }, el("h2", {}, "お店の案内"),
        el("ul", { className: "told" }, [...limits(s, v), ...told.map((k) => [TOLD[k].t, TOLD[k].long])].map(([t, long]) => el("li", {}, el("b", {}, t), el("span", {}, long)))),
        left.length && !told.includes("S") && (some || !open) ? el("p", { className: "note" }, `${label(left)}を使わない品があるかは、確かめられていません。お店に聞いてください。`) : null,
        s.u ? el("a", { className: "link", href: s.u, target: "_blank", rel: "noopener" }, "書かれているページを開く", icon("out")) : null));
    }
    if (v.kind === "ask" && v.bar.length) {
      body.push(el("section", { className: "box" }, el("h2", {}, barText(v)), el("p", {}, limits(s, v)[0][1]),
        s.u ? el("a", { className: "link", href: s.u, target: "_blank", rel: "noopener" }, "書かれているページを開く", icon("out")) : null));
    } else if (v.kind === "ask") {
      const many = often(s);
      body.push(el("section", { className: "box" }, el("h2", {}, "アレルギーの情報はまだありません"),
        el("p", {}, many.length ? `${g.t}は、${label(many)}を使う料理が多い種類のお店です。使わない料理があるかは、お店に聞いてください。` : "お店のサイトや紹介記事に、アレルギーのことは見つかっていません。頼めるものがあるかは、お店に聞いてください。")));
    } else if (!v.out || (v.menu && g.ok)) {
      // 選んだ品目が入っていることが多いところ。ナッツは1つにまとめる
      // 「小麦なしの品あり」のように、その品目の案内があるものは省く
      const told = new Set(info ? v.says.flatMap((k) => (TOLD[k].big && k !== "K" && TOLD[k].f) || []) : []), open = want.filter((a) => !told.has(a));
      const keys = [...open.filter((a) => !NUTS.includes(a)), ...(open.some((a) => NUTS.includes(a)) ? ["ナッツ"] : [])];
      const dish = dishOf(s).map(([t]) => t), many = open.filter((a) => (g.no || []).some((x) => bitsOf([x]) & BIT[a])), at = g.at || {};
      const where = (a) => (many.some((x) => (a === "ナッツ" ? NUTS.includes(x) : x === a)) ? "この種類のお店では、多くの料理に入っています" : at[a] || (NUTS.includes(a) && at.ナッツ) || "この種類の料理ではあまり見かけませんが、確認してください");
      body.push(el("section", { className: "box maybe" }, el("h2", {}, "頼めそうなもの", seal("guess")),
        el("p", { className: "big" }, (v.menu ? dish : g.ok).join("、")),
        v.menu ? el("p", {}, s.m ? "地元の紹介記事に出ていた料理です。" : "サイトのメニューにあった料理です。") : null,
        v.menu && s.m && s.r && site ? el("a", { className: "link", href: s.r, target: "_blank", rel: "noopener" }, "紹介記事を開く", icon("out")) : null,
        many.length && v.out ? el("p", { className: "note" }, `${g.t}は、${label(many)}を使う料理が多い種類のお店です。`) : null,
        keys.length ? el("h3", {}, "入っていることが多いところ") : null,
        el("dl", {}, keys.flatMap((a) => [el("dt", {}, a === "ナッツ" ? (nuts ? "ナッツ類" : label(want.filter((x) => NUTS.includes(x)))) : a), el("dd", {}, where(a))])),
        el("p", { className: "note" }, `${v.menu ? "料理の名前と、" : ""}${g.t}によくある料理から考えたものです。このお店の味付けや原材料は調べていません。`)));
    }
    const ask = `${label(want)}のアレルギーがあります。使わずに出せる料理はありますか。たれ・しょうゆ・だし・揚げ油に入っていないか、調理器具が同じかどうかも教えてください。`;
    const copied = button({ className: "plain copy", on: { click: () => {
      const done = () => { copied.lastChild.textContent = "コピーしました"; setTimeout(() => { copied.lastChild.textContent = "コピー"; }, 1800); };
      if (navigator.clipboard) navigator.clipboard.writeText(ask).then(done, () => getSelection().selectAllChildren(said)); else getSelection().selectAllChildren(said);
    } } }, icon("copy"), el("span", {}, "コピー"));
    const said = el("p", { className: "said" }, ask), plus = [...(s.f || "")].map((k) => PLUS[k]);
    body.push(el("section", { className: "box" }, el("h2", {}, "お店で聞くとき", copied), said));
    shop.node.replaceChildren(
      el("div", { className: "grab" }, button({ className: "handle", "aria-label": "くわしく見る" }),
        el("div", { className: "who" }, bit(s, v, "big"), el("div", {}, el("h1", { id: "shopName", tabIndex: -1, className: slim(s.name) }, ...words(s.name)),
          el("p", {}, el("span", {}, g.t), el("span", {}, `${origin.label === "この範囲" ? "地図の中心" : origin.label}から${kmText(d)}`))),
          button({ className: "x", "aria-label": "閉じる", on: { click: back } }, icon("close")),
          v.kind === "ask" && v.bar.length ? el("p", { className: "stand care" }, barText(v))
            : el("p", { className: `stand ${kindOf(v)}` }, seal(kindOf(v)), v.kind === "ask" ? null : v.kind === "info" && (v.bar.length || v.due) ? el("span", { className: "care-t" }, v.bar.length ? barText(v) : dueText(v.due))
                : el("span", {}, v.kind === "guess" ? "原材料は未確認" : v.weak ? "合う料理は少なそう" : "くわしくはお店に確認")))),
      el("div", { className: "scroll" },
        acts([["route", "経路", route(s), "Googleマップで経路を見る"], ["map", "Googleマップ", onMap(`${s.name} ${s.city}`), "Googleマップで見る"], s.tel && ["tel", "電話", `tel:${s.tel}`, "電話をかける"], site ? ["out", "サイト", site, "お店のサイト"] : s.r && ["out", "紹介記事", s.r, "お店の紹介記事"]]),
        plus.length ? el("p", { className: "plus" }, "サイトに書かれていたこと：", plus.join("・")) : null,
        ...body,
        el("p", { className: "date" }, `${s.city}。場所と電話番号は公開データ（Overture Maps、OpenStreetMap、営業許可の記録など）のもので、閉店や移転をしていることがあります。`,
          info ? `お店の案内は${md(SP.date)}に読み取りました。いまは変わっているかもしれません。` : "", "行く前に、電話かGoogleマップで確認してください。")));
  }

  let homeBack = "half", hush = 0;
  const openShop = (c, s, opt) => openUp({ c, s }, opt), openSpot = (spot, opt) => openUp({ spot }, opt);
  const drawNow = (opt = {}) => (now.spot ? drawSpot(now.spot, opt.d) : drawShop(now.c, now.s, opt.d, opt.query));
  function openUp(what, opt = {}) {
    const first = !now, s = what.spot || what.s;
    if ((saved.key || 0) < TOLDKEY) { saved.key = TOLDKEY; save(); }                   // 一度お店を開いた人には、次から印の説明を出さない
    clearTimeout(hush);
    now = what;
    $("#area").hidden = true;
    shop.node.hidden = false;
    drawNow(opt);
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
    const li = (sign, t, name) => el("li", {}, sign, el("span", {}, name ? el("b", {}, name) : null, t));
    const away = new Set(S.filter((s) => s.p !== 22).map((s) => s.c)), local = D.chains.filter((c) => !away.has(c));
    const dates = (t, l) => el("details", { className: "drop" }, el("summary", {}, t), el("ul", { className: "src" }, l.map((c) => el("li", {}, el("a", { href: c.url.replace("{p}", pref), target: "_blank", rel: "noopener" }, c.name), el("span", {}, md(c.updated) || `取り込み ${md(c.fetched)}`)))));
    $("#about").replaceChildren(el("div", { className: "scroll" },
      el("div", { className: "pbar" }, button({ className: "plain", on: { click: back } }, "もどる")),
      el("div", { className: "brand" }, brand()),
      el("h1", { id: "aboutTitle", tabIndex: -1 }, "印の見かた"),
      el("h2", {}, "お店の印（地図と一覧）"),
      el("ul", { className: "legend" },
        li(disc("f", "ok"), "公式の原材料の表で、選んだものを使っていない食事を確かめられたチェーン。カフェは、デザートも入れて見ています。", "確認ずみ"),
        li(disc("noodle", "care"), "公式の表で、使っていない食事はあるけれど、どれも注意つきのチェーン。「確認ずみ」の一覧に入っています。", "注意つき"),
        li(disc("rice", "info"), "お店のサイトなどに、アレルギーやグルテンフリーのことが書かれているお店。押すと、書かれていることと、そのページを見られます。前もって連絡が必要なお店には、いつまでかを出しています。", "案内あり"),
        li(disc("fish", "guess"), "点線のわくで、絵の色がうすいお店。料理の種類や、サイトのメニューから見て、頼めるものがありそうというだけです。原材料は調べていないので、必ずお店で聞いてください。", "推測"),
        li(disc("c", "ask"), "わくも印もない小さな絵は、まだ情報のないお店と、選んだ品目を使う料理が多い種類のお店。地図を大きくしたときと、名前で探したときに出ます。", "情報なし"),
        li(disc("noodle", "weak"), "アレルギーの表や案内はあるけれど、選んだ品目を使う料理が多い種類のお店。「案内あり」の一覧の下にまとめています。"),
        li(disc("b", "none"), "合う食事が見つからなかったチェーン。地図には出さず、「確認ずみ」の一覧の下にまとめています。選んだ品目が公式の表にないチェーンも同じです。")),
      el("p", { className: "note" }, "絵は、お店の料理の種類です。絵の料理が頼めるという意味ではありません。頼めるものは、お店を押して確かめてください。"),
      el("p", { className: "note", style: "margin-top:8px" }, "お店が重なるところでは、絵が小さくなったり、隠れたりします。地図を拡大すると出てきます。大きな駅の近くのように店の多いところでは、カフェや甘いもののお店を小さめに出しています。駅や施設を探したときは、その場所に黒い目印が付きます。"),
      el("h2", {}, "料理の印"),
      el("ul", { className: "legend" },
        li(mark(0), "公式の表で、原材料に使っていないとされているもの。"),
        li(mark(1), "原材料には使っていないけれど、製造ラインや揚げ油、調理器具を共用しているもの。公式の表に情報がないものも含みます。"),
        li(mark(2), "原材料に使っているもの。")),
      el("p", { className: "note" }, "どのチェーンも、店内の調理で混ざる可能性があると案内しています。使っていないものを頼むときも、お店のページの黄色い欄を見てください。"),
      el("p", { className: "note", style: "margin-top:8px" }, "工場の製造ラインの共用を公表していないチェーンでは、共用していても「注意」が付きません。"),
      el("p", { className: "note", style: "margin-top:8px" }, "品数は、いま頼めるものを数えています。朝・ランチ・夜だけのメニューは、その時間のときだけ入ります。時間の区切りは店によって少し違います。"),
      el("p", { className: "note", style: "margin-top:8px" }, "同じ油で揚げる料理に小麦や卵が入っているときは、フライドポテトなども「注意」にしています。しゃぶしゃぶなどの肉や野菜も、選んだものがどのだしにも入っているときは「注意」です。"),
      el("p", { className: "note", style: "margin-top:8px" }, `チェーン以外のお店のサイトは${md(SP.date)}までに読み取りました。サイトのないお店や、画像だけで案内しているお店は、見つけられていないことがあります。静岡県は、メニューのページまで読んで、ほかの県よりくわしく調べています。県の西部（浜松・磐田・袋井・掛川・菊川・御前崎・湖西・森町）は、営業許可の記録と地元の紹介記事も合わせて、個人のお店まで探しました。愛知県の蒲郡・幸田・西尾・豊川も、商工会議所と観光協会の一覧や地元の紹介記事を合わせて、同じように探しています。`),
      el("h2", {}, "公式の表の更新日"),
      dates(`全国のお店（${D.chains.length - local.length}チェーン）`, D.chains.filter((c) => !local.includes(c))),
      dates(`静岡県のお店だけ（${local.length}チェーン）`, local),
      el("p", { className: "note", style: "margin-top:16px" }, "「静岡県のお店だけ」のチェーンは、静岡県にしかないか、ほかの県のお店を入れていないものです。ほかの県では「案内あり」に出ることがあります。"),
      el("p", { className: "note", style: "margin-top:8px" }, "地域限定の品は、その地域のお店にだけ出しています。お弁当やおにぎりのお店のほかは、持ち帰り専用の商品を載せていないことがあります。"),
      el("h2", {}, "お店の場所と地図"),
      el("p", { className: "note" }, "新しい店や閉店した店、位置が少しずれている店があります。行く前に、電話かGoogleマップで確認してください。"),
      el("p", { className: "note", style: "margin-top:8px" }, "選んだ品目は、この端末の中だけで使います。地図とお店のデータは、見ている範囲の分だけを読み込みます。住所で探すときは、入れた文字を国土地理院の検索に送ります。"),
      el("ul", { className: "src", style: "margin-top:12px" }, [["OpenStreetMap", "https://www.openstreetmap.org/copyright", "お店・駅・施設"], ["Overture Maps", "https://docs.overturemaps.org/attribution/", "お店"], ["All The Places", "https://www.alltheplaces.xyz/", "チェーンの店舗"], ["静岡県オープンデータ", "https://opendata.pref.shizuoka.jp/", "食べきり協力店、市のお店の一覧"], ["食品衛生申請等システム（厚生労働省）", "https://i2fas.mhlw.go.jp/faspub/_link.do", "営業許可の記録を加工"], ["位置参照情報（国土交通省）", "https://nlftp.mlit.go.jp/isj/", "住所から出したお店の位置に加工"],
        ["Geolonia 住所データ", "https://geolonia.github.io/japanese-addresses/", "市区町村と町の名前"], ["station_database", "https://github.com/Seo-4d696b75/station_database", "駅名の読み（CC BY 4.0）"], ["国土地理院", "https://maps.gsi.go.jp/development/ichiran.html", "地図・住所検索"]].map(([t, u, w]) => el("li", {}, el("a", { href: u, target: "_blank", rel: "noopener" }, t), el("span", {}, w))))));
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
    fits = new Map();
    redrawPins();
    drawList();
    if (seeking) drawFound();
    if (now) drawNow();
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
  // 地図を広げたときに左下に出す、印の見本。押すと説明を開く
  $("#ctl").prepend(button({ className: "keys", "aria-label": "印の見かた", on: { click: () => { hint = true; $("#list").scrollTop = 0; drawList(); home.to("half"); } } }, ["ok", "info", "guess"].map((k) => el("span", {}, sign(k), SEAL[k]))));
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
  $("#q").addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.isComposing) { e.target.blur(); drawFound(false, true); } });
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
  // 一覧を出し終わってから、次に使うものを用意する。先にやると、電波と計算を取り合って一覧が遅くなる
  function prepare() {
    setTimeout(() => {
      if (APP.sw && "serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("sw.js").catch(() => {});
      if (!(navigator.connection && navigator.connection.saveData)) loadPlaces();
      const rows = D.chains.flatMap((c) => c.menus);
      let i = 0;
      (function step() {
        for (const t = performance.now(); i < rows.length && performance.now() - t < 6; i++) rows[i].f = rows[i].f || both(rows[i].n);
        if (i < rows.length) setTimeout(step, 40);
      })();
    }, 1500);
  }
  function load() {
    const got = ["menus", "stores", "spots"].map(json), slow = setTimeout(() => { const w = $("#list .wait"); if (w && !D) w.textContent = "読み込みに時間がかかっています。電波のよいところだと早く開きます"; }, 12000);
    early = null;
    return Promise.all(got).then(([table, stores, index]) => {
      clearTimeout(slow);
      prepare();
      D = table;
      SP = index;
      BIT = Object.fromEntries(D.allergens.map((a, i) => [a, 1 << i]));
      SOFTBIT = SOFT.reduce((m, a) => m | BIT[a], 0);
      NUTBIT = NUTS.reduce((m, a) => m | BIT[a], 0);
      const byId = Object.fromEntries(D.chains.map((c) => [c.id, c]));
      for (const c of D.chains) { c.stores = []; if (c.menus.some((r) => r.r)) c.local = {}; }
      S = Object.entries(stores.s).flatMap(([p, l]) => l.map(([lat, lon, i, branch]) => ({ lat, lon, c: byId[stores.chains[i]], branch: branch || "", p: +p }))).filter((s) => s.c);
      for (const s of S) s.c.stores.push(s);
      findPref();
      for (const a of [...picked]) if (!BIT[a]) picked.delete(a);
      if (!picked.size) return;
      const again = origin.gps;
      if (again) origin = { ...origin, gps: false, label: "前回の場所" };      // 現在地が取れるまでは、前に見た場所として出す
      apply();
      putMe(origin);
      aim(origin, fitZoom(origin), false);
      if (again) locate();
      else if (APP.geo && navigator.permissions) navigator.permissions.query({ name: "geolocation" }).then((p) => { if (p.state === "granted") locate(); }, () => {});
    }).catch((e) => {
      clearTimeout(slow);
      console.error(e);
      $("#list").replaceChildren(el("div", { className: "wait" }, el("p", {}, "データを読み込めませんでした。電波のよいところで試してください。"),
        button({ className: "main line", on: { click: () => { $("#list").replaceChildren(el("p", { className: "wait" }, "読み込んでいます")); load(); } } }, "もう一度読み込む")));
    });
  }
  load();
}
