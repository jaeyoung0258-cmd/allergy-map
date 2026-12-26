"""各チェーンの公式ページ・PDFを取得し、共通の形（Table）に直す。

row = {"name": 商品名, "cat": 公式の区分, "marks": {品目: 公式の記号}}
記号は公式の表に書かれているまま持ち、意味づけは build.py で行う。
"""
import collections
import hashlib
import json
import os
import re
import time
import urllib.parse

import pdfplumber
from bs4 import BeautifulSoup

from common import (CANON, fill, IGNORED, Table, allergen, clean_name, covered, find_date, get, grid, header_map, is_header, marks_of,
                    nfkc, pdf_text, session, squash, sym)


def soup(data):
    return BeautifulSoup(data, "lxml")


def find_link(page_url, pattern):
    """ページの中から、URLか文言が pattern に合う最初のリンクを返す（日付入りのPDF名に対応するため）。"""
    for a in soup(get(page_url)).find_all("a", href=True):
        if re.search(pattern, urllib.parse.unquote(a["href"]) + " " + a.get_text(" ", strip=True)):
            return urllib.parse.urljoin(page_url, a["href"])
    raise RuntimeError(f"{page_url} に {pattern} のリンクがありません")


# ---------------------------------------------------------------- ファミレス
def sawayaka(tmp):
    """検索ページで商品の一覧を集め、商品ページで本体と付いてくるソースの表を読む。"""
    url = "https://www.genkotsu-hb.com/arellgen"
    f = soup(get(url)).find("form")
    token = f.find("input", {"name": "_token"})["value"]
    cats = [i["value"] for i in f.find_all("input", {"name": "categories[]"})]
    items, updated = collections.OrderedDict(), ""
    for c in cats:
        for cond in ("not_used", "used"):               # 使用・不使用を合わせると全商品になる
            r = session.post(url, data=[("_token", token), ("condition", cond), ("allergens[]", "あわび"), ("categories[]", c)], timeout=60)
            r.raise_for_status()
            box = soup(r.content).find(id="arellgen-menu-list")
            if box:
                updated = updated or find_date(box.get_text(" "), r"(\d{4})\.(\d{1,2})\.(\d{1,2})")
                for it in box.select(".menu-list_item"):
                    a = it.find("a", href=True)
                    if a:
                        items.setdefault(a["href"], (clean_name(it.select_one(".name").get_text(" ", strip=True)), c))
            time.sleep(0.5)
    t = Table()
    t.updated = updated
    for href, (name, cat) in items.items():
        blocks = _sawayaka_blocks(get(href))
        if not blocks or len(blocks[0][1]) < 20:
            raise RuntimeError(f"{name} の表が読めません")
        full = blocks[0][1]
        marks = {a: v for a, v in full.items() if v}
        t.add([a for a in CANON if a in full], name=name, cat=cat, marks=marks,
              extra=[[clean_name(h), {a: v for a, v in m.items() if v}] for h, m in blocks[1:]])
        time.sleep(0.4)
    return t


def _sawayaka_blocks(html):
    s = soup(html)
    for x in s(["script", "style", "header", "footer", "nav"]):
        x.decompose()
    ln = [x.strip() for x in s.get_text("\n", strip=True).split("\n") if x.strip()]
    out, i = [], 0
    while i + 2 < len(ln):
        if re.fullmatch(r"\d{4}\.\d{1,2}\.\d{1,2}", ln[i]) and ln[i + 1] == "時点" and allergen(ln[i + 2]):
            m, j = {}, i + 2
            while j + 1 < len(ln) and allergen(ln[j]) and len(ln[j + 1]) == 1:
                m[allergen(ln[j])] = "※" if ln[j + 1] == "※" else sym(ln[j + 1])
                j += 2
            out.append((ln[i - 1], m))
            i = j
        else:
            i += 1
    return out


def saizeriya(tmp):
    d = json.loads(get("https://allergy.saizeriya.co.jp/view?lg=ja"))
    t = Table()
    t.updated = find_date(str(d.get("lastModified")), r"(\d{4})\D+(\d{1,2})\D+(\d{1,2})")
    for x in d["body"]:
        mk, cv = {}, set()
        for a in x["allergies"]:
            nm = allergen(a["name"]) or IGNORED.get(squash(a["name"]))
            if not nm:
                raise ValueError(f"知らない品目: {a['name']}")
            if nm in CANON:
                cv.add(nm)
            if a["isExist"]:
                mk[nm] = "▲" if a.get("isUsedOriginal") else "●"
        t.add([c for c in CANON if c in cv], name=clean_name(x["name"]), cat=x["category"], marks=mk)
    return t


def gusto(tmp):
    from more_sources import skylark_page
    s = skylark_page("ガスト", "010016")
    t = Table()
    for sec in s.select(".menu-allergy"):
        cat = clean_name(sec.select_one(".js-menu-allergy-header").get_text(" ", strip=True))
        trs = sec.find("table").find_all("tr")          # 見出し固定用に同じ表が2枚あるので1枚目だけ使う
        cur = header_map([c.get_text("", strip=True) for c in trs[0].find_all(["th", "td"])])
        for tr in trs[1:]:
            c = [x.get_text("", strip=True) for x in tr.find_all(["th", "td"])]
            if len(c) > 5:
                t.add(cur, name=clean_name(c[0]), cat=cat, marks=marks_of(cur, c))
    return t


COCOS = ["おこさま", "おすすめ", "ハンバーグ", "肉料理", "パスタ", "和膳", "米料理", "サラダ", "ピザ・サイド", "ランチ", "デザート",
         "スープ・サイドオーダー", "ドリンク", "朝食"]


def cocos(tmp):
    s = soup(get("https://www.cocos-jpn.co.jp/tabel/list.html"))
    tables = s.find_all("table")
    if len(tables) != len(COCOS):
        raise ValueError(f"表の数が変わりました: {len(tables)}")
    t = Table()
    for cat, tb in zip(COCOS, tables):
        cur = None
        for tr in tb.find_all("tr"):
            c = [x.get_text("", strip=True) for x in tr.find_all(["th", "td"])]
            m = header_map(c)
            if is_header(m):
                cur = m
            elif cur and len(c) > 20:
                t.add(cur, name=clean_name(c[0]), cat=cat, marks=marks_of(cur, c))
    return t


def bikkuri(tmp):
    p = os.path.join(tmp, "bikkuri.pdf")
    get(find_link("https://www.bikkuri-donkey.com/producing/", r"Allergy[^ ]*\.pdf|アレルギー情報を見る"), p)
    t, first = Table(), True
    with pdfplumber.open(p) as pdf:
        for pg in pdf.pages[:10]:
            text = nfkc(pg.extract_text() or "")
            m = re.search(r"アレルゲン情報集\s*(\d+)/(\d+)", text)
            if not m:
                continue
            if m.group(1) == "1" and not first:         # 2回目の1ページ目からは一部店舗向け
                break
            first = False
            t.updated = t.updated or find_date(text, r"(\d{4})/(\d{1,2})/(\d{1,2})\s*更新")
            head = [x for x in text.split("\n") if "★" in x][:1]
            cat = clean_name(re.sub(r".*★", "", head[0])) if head else ""
            for tb in pg.extract_tables():
                cur = None
                for r in tb:
                    h = header_map(r)
                    if is_header(h):
                        cur = h
                    elif cur and r[0]:
                        nm = clean_name(r[0])
                        if nm.startswith("★"):
                            cat = nm.lstrip("★")
                        else:
                            t.add(cur, name=nm, cat=cat, marks=marks_of(cur, r))
    return t


# ---------------------------------------------------------------- 回転寿司
def sushiro(tmp):
    p = os.path.join(tmp, "sushiro.pdf")
    get(find_link("https://www.akindo-sushiro.co.jp/menu/allergy.html", r"/pdf/menu/allergy\.pdf"), p)
    t = Table()
    t.updated = find_date(pdf_text(p), r"(\d{4})/(\d{1,2})/(\d{1,2})\s*更新")
    for _, cur, r in grid(p):
        if r[1]:
            t.add(cur, name=clean_name(r[1]), cat=clean_name(r[0]), marks=marks_of(cur, r))
    return t


def _zensho(tmp, brand, name_col, date_pat):
    p = os.path.join(tmp, brand + ".pdf")
    get(f"https://images.zensho.co.jp/materials/{brand}/allergen/allergen.pdf", p)
    t, cat = Table(), ""
    t.updated = find_date(pdf_text(p, 1, 3), date_pat)
    for _, cur, r in grid(p):
        if r[0]:
            cat = clean_name(r[0])
        nm = clean_name(r[name_col])
        if nm and nm not in ("商品名", "メニュー名"):
            t.add(cur, name=nm, cat=cat, marks=marks_of(cur, r))
    return t


def hamazushi(tmp):
    return _zensho(tmp, "hama-sushi", 1, r"更新日\s*(\d{4})/(\d{1,2})/(\d{1,2})")


def sukiya(tmp):
    return _zensho(tmp, "sukiya", 2, r"(\d{4})/(\d{1,2})/(\d{1,2})\s*更新")


def nakau(tmp):
    return _zensho(tmp, "nakau", 2, r"更新日\s*(\d{4})年(\d{1,2})月(\d{1,2})日")


def kurasushi(tmp):
    p = os.path.join(tmp, "kurasushi.pdf")
    get(find_link("https://www.kurasushi.co.jp/menu/", r"kura_allergen\.pdf"), p)
    t = Table()
    t.updated = find_date(pdf_text(p), r"(\d{4})年(\d{1,2})月(\d{1,2})日現在")
    with pdfplumber.open(p) as pdf:
        for pg in pdf.pages:
            words = pg.extract_words(keep_blank_chars=True, y_tolerance=3)
            for tb in pg.find_tables():
                top = tb.bbox[1]
                head = [w["text"] for w in words if top - 60 < w["bottom"] <= top + 2 and not re.search("現在|印|※", w["text"])]
                cat, cur = clean_name(head[-1]) if head else "", None
                rows, head = [], None
                for r in tb.extract():
                    m = header_map(r)
                    if is_header(m):
                        cur, head = m, r
                    elif cur and r[0]:
                        rows.append((head, cur, r))
                for _, cur, r in fill(rows):
                    t.add(cur, name=clean_name(r[0]), cat=cat, marks=marks_of(cur, r))
    return t


# ---------------------------------------------------------------- バーガー・チキン
def mcdonalds(tmp):
    api = "https://www.mcdonalds.co.jp/api/v1/"
    ids = {}
    for x in json.loads(get(api + "allergens.json"))["allergen_m"]:
        ids[str(x["id"])] = allergen(x["name"])
        if not ids[str(x["id"])]:
            raise ValueError(f"知らない品目: {x['name']}")
    p = json.loads(get(api + "product_menu.json"))
    t = Table()
    t.updated = p["update_date"][:10]
    cv = [c for c in CANON if c in ids.values()]
    for x in p["product_menu"]:
        if x["type"] == "single" and not (x["non_food_product"] or x["web_mop_only"] or x["dont_show_on_website"]):
            t.add(cv, name=clean_name(x["web_name"]), cat=x["kind"] or "その他",
                  marks={ids[m["id"]]: sym(m["div_mark"]) for m in (x.get("allergen") or []) if sym(m["div_mark"])})
    return t


def mos(tmp):
    p = os.path.join(tmp, "mos.pdf")
    get("https://www.mos.jp/menu/pdf/allergy.pdf", p)
    t, cat = Table(), ""
    t.updated = find_date(pdf_text(p, 1, 20), r"更新日\s*(\d{4})年\s*(\d{1,2})月\s*(\d{1,2})日")
    for _, cur, r in grid(p):
        raw = nfkc(r[0])
        if not raw or "Menu item" in raw:
            continue
        ln = [x.strip() for x in raw.split("\n") if x.strip()]
        ja = [x for x in ln if re.search(r"[ぁ-んァ-ヶ一-龠]", x)] or ln[:1]
        nm = clean_name("".join(ja))
        if all(not (c or "").strip() for c in r[1:]):   # 区分の見出し行
            cat = nm
        else:
            t.add(cur, name=nm, cat=cat, marks=marks_of(cur, r))
    return t


# KFCの表は記号が画像で貼られている。画像の中身のハッシュで見分ける
def kfc_mark(pg, g):
    """印は小さな画像。差し替えのたびに中身のデータが変わるので、形（丸・三角・横棒）で見分ける。"""
    im = pg.crop((g["x0"], g["top"], g["x1"], g["bottom"]), strict=False).to_image(resolution=300).original.convert("RGB")
    w, h = im.size
    im = im.crop((w // 8, h // 8, w - w // 8, h - h // 8))      # ふちにかかる罫線を外す
    w, h = im.size
    px = [[im.getpixel((x, y)) for x in range(w)] for y in range(h)]
    wide = [sum(max(c) < 130 for c in row) for row in px]
    ys = [y for y, n in enumerate(wide) if n]
    if not ys:
        return "?"
    tall = ys[-1] - ys[0] + 1
    part = max(tall // 4, 1)
    top, bottom = max(wide[ys[0]:ys[0] + part]), max(wide[ys[-1] - part + 1:ys[-1] + 1])
    return "" if tall < h * 0.15 else "▲" if top < bottom * 0.6 else "●" if 0.85 < tall / max(wide) < 1.18 and 0.7 < sum(wide) / (tall * max(wide)) < 0.86 else "?"


def kfc(tmp):
    p = os.path.join(tmp, "kfc.pdf")
    get("https://www.kfc.co.jp/api/assets/food-info-allergy", p)
    t, known = Table(), {}
    t.updated = find_date(pdf_text(p), r"(\d{4})/(\d{1,2})/(\d{1,2})\s*現在")
    with pdfplumber.open(p) as pdf:
        for pg in pdf.pages:
            if "アレルゲン情報" not in nfkc(pg.extract_text() or ""):
                break                                    # 後半は英語版の同じ表
            for tb in pg.find_tables():
                data, cur, at = tb.extract(), None, 0
                for i, r in enumerate(data):
                    m = header_map(r)
                    if is_header(m):
                        cur, at = m, i
                if not cur:
                    continue
                for i in range(at + 1, len(data)):
                    nm, marks, seen = clean_name(data[i][1]), {}, 0
                    if not nm:
                        continue
                    for col, a in cur.items():
                        x0, y0, x1, y1 = tb.rows[i].cells[col]
                        im = [g for g in pg.images if x0 - 1 <= (g["x0"] + g["x1"]) / 2 <= x1 + 1 and y0 - 1 <= (g["top"] + g["bottom"]) / 2 <= y1 + 1]
                        if im:
                            h = hashlib.md5(im[0]["stream"].get_data()).hexdigest()[:10]
                            if h not in known:
                                known[h] = kfc_mark(pg, im[0])
                            v = known[h]
                        else:
                            v = sym(data[i][col]) if data[i][col] else "?空欄"
                        seen += 1
                        if v:
                            marks[a] = v
                    t.add(cur, name=nm, cat="", marks=marks)
    return t


# ---------------------------------------------------------------- 丼・麺・カレー
def yoshinoya(tmp):
    p = os.path.join(tmp, "yoshinoya.pdf")
    get("https://www.yoshinoya.com/pdf/allergy/", p)
    t, ctx = Table(), ""
    with pdfplumber.open(p) as pdf:
        for i, pg in enumerate(pdf.pages, 1):
            text = nfkc(pg.extract_text() or "")
            if "NUTRITION" in text:
                break                                    # ここから外国語版
            if "メニュー別" not in text or "特定原材料" not in text:
                continue
            t.updated = t.updated or find_date(text, r"(\d{4})年(\d{1,2})月(\d{1,2})日現在")
            for tb in pg.extract_tables():
                cur, first, fill = None, None, {}
                for r in tb:
                    m = header_map(r)
                    if is_header(m):
                        cur, first = m, min(m) - 5       # 栄養成分5列の手前までが名前の欄
                        continue
                    if not cur or (all(c in (None, "") for c in r[:first]) and not any(sym(c) for c in r[first:])):
                        continue
                    for j, c in enumerate(r[:first]):
                        if c is None:                    # None＝上のセルの続き、""＝空欄（親なし）
                            continue
                        for k in [k for k in fill if k >= j]:
                            del fill[k]
                        if c.strip():
                            fill[j] = clean_name(c)
                    left = [fill.get(j, "") for j in range(first)]
                    if first == 4:
                        ctx = left[1] or ctx             # 2枚目は左端の縦書き見出しが崩れるので文脈で補う
                    far = first == 4 and re.search("限定|テイク|専門", ctx)      # 地域限定・持ち帰り専門店
                    t.add(cur, name=" / ".join(x for x in left if x), cat="", marks=marks_of(cur, r), left=left, ctx=ctx,
                          sheet=1 if first == 5 else 3 if far else 2)
    return t


def matsuya(tmp):
    s = soup(get("https://www.matsuyafoods.co.jp/matsuya/safety/allergen.html"))
    t = Table()
    t.updated = find_date(s.get_text(" ", strip=True), r"(\d{4})年(\d{1,2})月(\d{1,2})日現在")
    for tb in s.find_all("table"):
        cur, cat = None, ""
        for tr in tb.find_all("tr"):
            cells = tr.find_all(["th", "td"])
            c = [x.get_text("", strip=True) for x in cells]
            m = header_map(c)
            if is_header(m):
                cur, cat = m, clean_name(re.sub(r"[（(]カロリー.*", "", c[0]))
            elif cur and len(c) > 20:
                t.add(cur, name=cells[0].get_text("\n", strip=True), cat=cat, marks=marks_of(cur, c))
    return t


def marugame(tmp):
    html = get("https://jp.marugame.com/menu/allergic/").decode("utf8")
    d = json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S).group(1))["props"]["pageProps"]
    ids = {h["id"]: allergen(h["name"]) for h in d["allergenHeadersData"]}
    if not all(ids.values()):
        raise ValueError(f"知らない品目: {ids}")
    cats = {c["categoryId"]: c["category"] for c in d["allergenCategoriesData"]}
    t = Table()
    t.updated = d["content"]["updatedAt"][:10]
    for g in d["allergenCategoriesItemData"]:
        for it in g["items"]:
            code = {"1": "●", "4": "◆", "5": ""}         # サイト内部の番号。公式CSVの記号と一致を確認済み
            mk = {a: code.get(str(it.get(k)), "?" + str(it.get(k))) for k, a in ids.items()}
            t.add([c for c in CANON if c in ids.values()], name=clean_name(it["productsName"]), cat=cats[g["categoryId"]],
                  marks={a: v for a, v in mk.items() if v})
    return t


COCOICHI = ["卵", "乳", "小麦", "そば", "落花生", "えび", "かに", "くるみ", "あわび", "いか", "いくら", "オレンジ", "キウイフルーツ", "牛肉",
            "さけ", "さば", "大豆", "鶏肉", "豚肉", "マカダミアナッツ", "もも", "やまいも", "りんご", "ゼラチン", "バナナ", "ごま", "カシューナッツ", "アーモンド"]


def cocoichi(tmp):
    """縦の罫線が途切れている表なので、記号の座標から28列に割り当てる。"""
    p = os.path.join(tmp, "cocoichi.pdf")
    get("https://www.ichibanya.co.jp/menu/pdf/allergy.pdf", p)
    x0, dx = 310.4, (822.45 - 310.4) / 27
    col = lambda c: round(((c["x0"] + c["x1"]) / 2 - x0) / dx)
    mid = lambda c: (c["top"] + c["bottom"]) / 2
    t, checked = Table(), 0
    t.updated = find_date(pdf_text(p), r"(\d{4})年(\d{1,2})月(\d{1,2})日")
    with pdfplumber.open(p) as pdf:
        for pi, pg in enumerate(pdf.pages, 1):
            if "Maker" in (pg.extract_text() or "")[:40]:
                break                                    # 特定店舗向けのページ
            right = [c for c in pg.chars if c["x0"] > 298]
            lines = []
            for c in sorted((c for c in right if c["text"] in "●○◎▲—不明"), key=mid):
                if lines and mid(c) - lines[-1][0] < 4:
                    lines[-1][1].append(c)
                else:
                    lines.append([mid(c), [c]])
            data = []
            for y, cs in lines:
                cols = collections.defaultdict(set)
                for c in cs:
                    if 0 <= col(c) < 28:
                        cols[col(c)].add(c["text"])
                if len(cols) >= 26:
                    data.append((y, cols))
            if not data:
                continue
            if pi > 1:                                   # 見出しの並びが想定どおりか、縦書きの文字を読んで確かめる
                head = collections.defaultdict(list)
                for c in right:
                    if mid(c) < data[0][0] - 6 and re.match(r"[ぁ-んァ-ヶー一-龠()（）|｜]", c["text"]):
                        head[col(c)].append((c["top"], c["text"]))
                got = [allergen(re.sub(r"^[特定原材料に準ずるもの]+(?=.)", "", "".join(x for _, x in sorted(head[k]))) or "") or
                       allergen("".join(x for _, x in sorted(head[k]))) for k in range(28)]
                if got != COCOICHI:
                    raise ValueError(f"{pi}ページ目の品目の並びが想定と違います")
                checked += 1
            words = [w for w in pg.extract_words(x_tolerance=2, y_tolerance=2, extra_attrs=["size"]) if w["x0"] < 158]
            ys = [y for y, _ in data]
            events, taken = [], set()
            for i, (y, cols) in enumerate(data):
                lo = max(y - 9, (ys[i - 1] + y) / 2 if i else 0)
                hi = min(y + 9, (ys[i + 1] + y) / 2 if i + 1 < len(ys) else 9999)
                ws = sorted((w for w in words if lo <= mid(w) < hi), key=lambda w: (round(w["top"] / 3), w["x0"]))
                taken.update(id(w) for w in ws)
                big = max([w["size"] for w in ws] or [0]) - 1.2
                mk = {}
                for k, a in enumerate(COCOICHI):
                    s = cols.get(k, {"空欄"})
                    v = "不明" if s & {"不", "明"} else "".join(sorted(s - {"—"}))
                    if v:
                        mk[a] = v
                events.append((y, 0, clean_name(" ".join(w["text"] for w in ws if w["size"] >= big)), mk))
            events += [(mid(w), 1, w["text"], None) for w in words if id(w) not in taken and w["size"] > 4]
            cat, last = "", -99
            for y, kind, text, mk in sorted(events, key=lambda e: e[0]):
                if kind:
                    cat, last = (text if y - last > 7 else cat + text), y
                else:
                    t.add([a for a in CANON if a in COCOICHI], name=text, cat=clean_name(cat), marks=mk)
    if checked < 5:
        raise ValueError("見出しを確認できたページが少なすぎます")
    return t


def gomihattin(tmp):
    p = os.path.join(tmp, "gomihattin.pdf")
    get(find_link("https://gomihattin.co.jp/allergy/", r"アレルギー[^ ]*\.pdf"), p)
    t, cat = Table(), ""
    t.updated = find_date(pdf_text(p), r"更新日\s*[:：]\s*(\d{4})/(\d{1,2})/(\d{1,2})")
    for pg, cur, r in grid(p):
        if not r[0]:
            continue
        if sum(1 for c in r[1:] if c is None) > 15:      # 区分の見出し行
            cat = clean_name(r[0])
            continue
        # 1つのセルに2商品入っている行は分け、印は両方を合わせたものにする
        mk = {a: "●" if "●" in v else "△" if set(v) == {"△"} else v for a, v in marks_of(cur, r).items()}
        two = any("\n" in (c or "") for c in r[1:30])
        for nm in (r[0].split("\n") if two else [r[0]]):
            t.add(cur, name=clean_name(nm), cat=cat, marks=mk, page=pg)
    return t


ALL = {f.__name__: f for f in (sawayaka, saizeriya, gusto, cocos, bikkuri, sushiro, hamazushi, kurasushi, mcdonalds, mos, kfc, sukiya,
                               yoshinoya, matsuya, nakau, marugame, cocoichi, gomihattin)}
