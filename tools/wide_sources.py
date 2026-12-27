"""静岡県に店があるチェーンを、できるだけ多く読む（extra_sources.py の続き。Table の形も同じ）。

表の形がふつうのPDFは sheet() に、列の番号と見出しの決まりだけを渡して読む。
形がちがうものだけ、専用の関数を書いてある。
"""
import datetime
import hashlib
import html
import json
import os
import re
import time
import urllib.parse

import pdfplumber

from common import fill, ALIAS, CANON, IGNORED, Table, allergen, clean_name, covered, find_date, get, marks_of, nfkc, pdf_text, session, squash, sym
from extra_sources import ALL28, COPIED, NUTS, add_side, colo, copied, kept, listed, monteroza
from more_sources import empty, heading, heads, is_head, pdf, skylark, split_rows, tables, upright
from sources import find_link, soup

ALIAS.update({"カシュ—ナッツ": "カシューナッツ", "カダミアナッ": "マカダミアナッツ", "カシュナッツ": "カシューナッツ", "アーモンドナッツ": "アーモンド", "乳成分含む": "乳", "マカダミア・ナッツ": "マカダミアナッツ", "とり肉": "鶏肉", "ぶた肉": "豚肉", "ぎゅう肉": "牛肉", "キーウィ": "キウイフルーツ", "ピスタチオナッツ": "ピスタチオ", "麦": "小麦"})
YMD = r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日"
SLASH = r"(\d{4})/(\d{1,2})/(\d{1,2})"
ALL29 = list(CANON)


def newest(text, *pats):
    """ページごとに日付がちがうときは、いちばん新しい日。先の日付（ほっともっとの正月用の表など）は使わない。"""
    today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).date().isoformat()
    return max((q for p in pats for y, m, d in re.findall(p, nfkc(text)) if (q := f"{int(y)}-{int(m):02}-{int(d):02}") <= today), default="")


def raw(page, pattern):
    """リンクが <a> ではなく、ページの中のデータに書かれているとき。"""
    m = re.search(pattern, get(page).decode("utf-8", "ignore").replace("\\u002F", "/").replace("\\/", "/"))
    if not m:
        raise RuntimeError(f"{page} に {pattern} がありません")
    return m.group(0)


def hunt(site, pattern):
    """トップページと、そこからたどれる同じサイトのページから、表の場所を探す。"""
    top = get(site).decode("utf-8", "ignore")
    seen = [site, *dict.fromkeys(urllib.parse.urljoin(site, u) for u in re.findall(r'href="([^"#]+)"', top))]
    for u in [u for u in seen if u.startswith(site) and not re.search(r"\.(css|js|png|jpe?g|ico|xml|svg|webp|json)(\?|$)|/feed|wp-json|wp-content", u)][:40]:
        try:
            m = re.search(pattern, urllib.parse.unquote(top if u == site else get(u, tries=2).decode("utf-8", "ignore")))
        except RuntimeError:
            continue
        if m:
            return urllib.parse.urljoin(site, m.group(0))
    raise RuntimeError(f"{site} に {pattern} が見つかりません")


def link_for(page, shop, pattern):
    """店ごとに表がちがうとき、その店の名前のあとに出てくる最初のリンク。"""
    hit = False
    for x in soup(get(page)).descendants:
        if isinstance(x, str):
            hit = hit or shop in nfkc(x)
        elif hit and x.name == "a" and re.search(pattern, x.get("href") or ""):
            return urllib.parse.urljoin(page, x["href"])
    raise RuntimeError(f"{page} に {shop} の表がありません")


def link_now(page, kind):
    """「11/12～」「12/28～」のように、始まる日の付いた表が並んでいるとき、今日の時点で使われているもの。"""
    today, best = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).date(), None
    for a in soup(get(page)).find_all("a", href=True):
        m, d = re.search(rf"/(\d\d)(\d\d)\d\d_{kind}\.pdf", a["href"]), re.match(r"\s*(\d{1,2})/(\d{1,2})\s*[~～〜]", nfkc(a.get_text(" ")))
        if m and d:
            up = datetime.date(2000 + int(m[1]), int(m[2]), 1)
            start = datetime.date(up.year + (int(d[1]) < up.month - 6), int(d[1]), int(d[2]))
            if start <= today and (not best or start > best[0]):
                best = start, urllib.parse.urljoin(page, a["href"])
    if not best:
        raise RuntimeError(f"{page} に、いま使われている {kind} の表がありません")
    return best[1]


def link(cid, tmp, url):
    """url は PDF の場所か、(載っているページ, リンクの型)、または場所を返す関数。"""
    return pdf(tmp, cid, url if isinstance(url, str) else url() if callable(url) else find_link(*url))


CUT = {"牛": "牛肉", "鶏": "鶏肉", "豚": "豚肉", "カダミアナッツ": "マカダミアナッツ", "ダミアナッツ": "マカダミアナッツ", "シューナッツ": "カシューナッツ", "ーモンド": "アーモンド"}      # 上の行が切れた見出し


def stacked(rows, n):
    """「落・花・生」のように、見出しが上下のセルに分かれている表。はじめの n 行をつなげて読む。"""
    w = max(map(len, rows[:n]))
    top = [upright("".join((r[i] or "") for r in rows[:n] if i < len(r))) for i in range(w)]
    return top, {i: a for i, c in enumerate(top) if (a := heading(CUT.get(c, c)))}


def rows_of(path, n, pages=None, twice=False, stack=0):
    """tables() と同じ形。stack があれば、見出しの行をその数までつなげて、いちばん多く読めるところを見出しにする。"""
    if not stack:
        yield from tables(path, n, pages, twice)
        return
    with pdfplumber.open(path) as d:
        for i, pg in enumerate(d.pages, 1):
            if pages and i not in pages:
                continue
            out = []
            for tb in pg.extract_tables():
                best = max(((sum(x in CANON for x in stacked(tb[k:], j)[1].values()), -j, -k) for k in range(min(4, len(tb))) for j in range(1, stack + 1) if k + j < len(tb)), default=(0, 0, 0))
                k, j = -best[2], -best[1]
                if best[0] >= n:
                    top, cur = stacked(tb[k:], j)
                    if not is_head(cur, n, twice):
                        raise ValueError(f"見出しが読めません: {top}")
                    out += [(top, cur, r) for r in tb[k + j:]]
            for top, cur, r in fill(out):
                yield i, top, cur, r


def sheet(cid, url, name, cat=None, n=20, date=(YMD,), pages=None, skip=None, sec=None, twice=False, fix=None, other=None, sub=None, stack=0, under=None, part=None, mon=None, cover=None, full=None, prep=None):
    """罫線つきの表を読む関数を作る。
    name=品名の列（"left" は印の列のすぐ左）, cat=区分の列（"page" はページ番号, "top" は見出しの行の左端）, sec=区分だけの行の型, skip=載せない行の型,
    other=残りの品目が言葉で書かれた列, sub=品名に足す列, under=その行の中身を上の品に足す列（1品が何行にも分かれている表）, part=読む表の見出し, mon=「2026年11月」のような日付,
    full=other のとき、表が対象にしている品目（書かなければ27品目）, prep=1行ずつの手直し（品名・区分・印を受け取って返す。None なら載せない）,
    cover=ページによって載っている品目がちがうときの、全体の品目（そのページに欄のない品目は「不明」にする）"""
    def f(tmp):
        t, last = Table(), ""
        for no, u in enumerate(url if isinstance(url, list) else [url]):
            p = link(f"{cid}{no or ''}", tmp, u)
            text = pdf_text(p, 1, 99)
            t.updated = max(t.updated, newest(text, *date), max((f"{y}-{int(m):02}" for y, m in re.findall(mon, text)), default="") if mon else "")
            for pn, top, cur, r in rows_of(p, n, pages, twice, stack):
                if part and not re.search(part, clean_name(top[0] or "")):
                    continue
                k = name if name != "left" else next((i for i in range(min(cur) - 1, -1, -1) if clean_name(r[i])), 0)
                nm = clean_name(r[k])
                if cat == "page":
                    last = f"{no + 1}-{pn}" if no else str(pn)
                elif cat == "top":
                    last = clean_name(top[0]) or last
                elif cat is not None and clean_name(r[cat]):
                    last = upright(r[cat])
                bare = empty([c for i, c in enumerate(r) if i != k])
                if nm and (sec and bare and re.search(sec, nm) or sum(r[i] is None for i in cur) > len(cur) * .6):      # 区分だけの行（注意書きの行も、ここで外れる）
                    last = nm if cat != "page" else last
                    continue
                if skip and re.search(skip, nm):
                    continue
                marks = marks_of(cur, r)
                if under is not None and t.rows and not nm and clean_name(r[under]):      # 上の品の続き
                    old = t.rows[-1]["marks"]
                    for a, v in marks.items():
                        old[a] = v + old.get(a, "") if v not in old.get(a, "") else old[a]
                    continue
                if not nm:
                    continue
                if sub is not None and clean_name(r[sub]):
                    nm += f"({clean_name(r[sub])})"
                cov = cur
                if other is not None:                    # 義務の品目は印、ほかの品目は「その他」の列に言葉で書かれている
                    if "?結合" in marks.values():
                        raise ValueError(f"読めない行があります: {nm}")
                    marks = {a: "●" for a in marks}
                    marks.update({a: "●" for a in listed(r[other] or "")})
                    cov = full or ALL28
                if cover:
                    marks = {**{a: "不明" for a in cover if a not in cur.values()}, **marks}
                    cov = cover
                nm, at = fix(nm) if fix else nm, last
                if prep:
                    got = prep(nm, at, marks)
                    if not got:
                        continue
                    nm, at, marks = got
                t.add(cov, name=nm, cat=at, marks=marks)
        return t
    return f


def webtable(tb, cid=""):
    """HTMLの表 → [セルの文字の並び]。rowspan と colspan をほどく。印が画像なら alt を読む。"""
    rows, hang, trs = [], {}, tb.find_all("tr")
    last = {}                                            # rowspan="0" は、そのまとまり（tbody）の最後まで
    for y, tr in enumerate(trs):
        last[id(tr.parent)] = y
    for y, tr in enumerate(trs):
        out, x = [], 0
        for c in tr.find_all(["th", "td"]):
            while (y, x) in hang:
                out.append(hang[(y, x)])
                x += 1
            s = c.get_text(" ", strip=True) or " ".join(i.get("alt") or "" for i in c.find_all("img"))
            w, h = int(c.get("colspan") or 1), int(c.get("rowspan") or 1) or last[id(tr.parent)] - y + 1
            for i in range(w):
                for j in range(1, h):
                    hang[(y + j, x + i)] = s
                out.append(s)
            x += w
        while (y, x) in hang:
            out.append(hang[(y, x)])
            x += 1
        rows.append(out)
    return rows


# ---------------------------------------------------------------- お弁当
PREF47 = ("北海道 青森県 岩手県 宮城県 秋田県 山形県 福島県 茨城県 栃木県 群馬県 埼玉県 千葉県 東京都 神奈川県 新潟県 富山県 石川県 福井県 山梨県 長野県 岐阜県 静岡県 愛知県 三重県 滋賀県 京都府 大阪府 兵庫県 奈良県 和歌山県 "
          "鳥取県 島根県 岡山県 広島県 山口県 徳島県 香川県 愛媛県 高知県 福岡県 佐賀県 長崎県 熊本県 大分県 宮崎県 鹿児島県 沖縄県").split()
KYUSHU = list(range(40, 47))


def by_pref(t, rows, every):
    """rows = {(列, 名前, 区分, 印): 売っている都道府県の番号}。全部の県にある品は限定なし、多くの県にある品は「そこ以外」にして足す。"""
    for (cur, n, cat, marks), ps in rows.items():
        ps = sorted(ps)
        t.add(list(cur), name=n, cat=cat, marks=json.loads(marks), pref=[] if len(ps) == len(every) else ps if len(ps) * 2 <= len(every) else sorted(-p for p in set(every) - set(ps)))


def hottomotto(tmp):
    """都道府県ごとの47ページ。県によって売っている品がちがい、同じ名前でも印がちがうことがあるので、全部読む。"""
    t, rows = Table(), {}
    for no in range(1, 48):
        s = soup(get(f"https://www.hottomotto.com/menu_list/info/{no}", tries=5))
        if PREF47[no - 1] + "のアレルギー" not in s.get_text():
            raise ValueError(f"{PREF47[no - 1]}のページではありません")
        t.updated = max(t.updated, newest(s.get_text(" "), r"更新日\s*[:：]\s*" + SLASH))
        n = 0
        for tb in s.find_all("table"):
            r = webtable(tb)
            cur = heads(r[0])
            if not is_head(cur, 28):
                continue
            cat = clean_name(tb.find_previous("h2").get_text(" ", strip=True))
            for x in r[1:]:
                k = (tuple(covered(cur)), clean_name(x[0]), cat, json.dumps(marks_of(cur, x), ensure_ascii=False, sort_keys=True))
                rows.setdefault(k, set()).add(no)
                n += 1
        if n < 80:
            raise ValueError(f"{PREF47[no - 1]}の表が短すぎます: {n}品")
        time.sleep(.4)
    by_pref(t, rows, range(1, 48))
    return t


# ---------------------------------------------------------------- カフェ
def by_milk(rows):
    """同じ飲み物で、ミルクを変えても表示が同じものは1つにまとめ、ちがうものだけミルクの名前を付ける。rows = [(名前, 区分, ミルク, 印)]"""
    by = {}
    for n, c, m, k in rows:
        by.setdefault((n, c), {}).setdefault(json.dumps(k, sort_keys=True, ensure_ascii=False), []).append(m)
    for (n, c), v in by.items():
        for k, ms in v.items():
            ms = list(dict.fromkeys(x for x in ms if x))
            yield n + (f"({'・'.join(ms)})" if len(v) > 1 and ms else ""), c, json.loads(k)


SB = {"egg": "卵", "milk": "乳", "wheat": "小麦", "buck_wheat": "そば", "peanut": "落花生", "shrimp": "えび", "crab": "かに", "walnut": "くるみ", "almond": "アーモンド", "abalone": "あわび", "cuttlefish": "いか",
      "salmon_roe": "いくら", "orange": "オレンジ", "cashewnut": "カシューナッツ", "kiwi_fruit": "キウイフルーツ", "beef": "牛肉", "sesame": "ごま", "salmon": "さけ", "mackerel": "さば", "soybean": "大豆", "chicken": "鶏肉",
      "banana": "バナナ", "pork": "豚肉", "macadamia_nuts": "マカダミアナッツ", "peach": "もも", "yamaimo": "やまいも", "apple": "りんご", "gelatin": "ゼラチン", "seafood": "魚介類"}
SB_MILK = {"default": "", "no_change": "そのまま", "milk": "ミルク", "low_fat": "低脂肪", "non_fat": "無脂肪", "soy": "豆乳", "almond": "アーモンドミルク", "oat": "オーツミルク", "breve": "ブレベ"}


def starbucks(tmp):
    d = json.loads(get("https://product.starbucks.co.jp/allergy/json/allergens.json"))["STARBUCKS"]
    t, rows = Table(), []
    for kind, shops in d.items():
        for shop in shops.values():
            if shop["selling_store_name_ja"] != "regular":
                continue
            u = shop["last_updated"]
            t.updated = max(t.updated, f"{u[:4]}-{u[4:6]}-{u[6:]}")
            for c in shop["categories"].values():
                cat = f"{kind}|{clean_name(c['category_name_ja'])}"
                for g in c["menu_groups"]:
                    nm = clean_name(re.sub(r"<[^>]+>", "", html.unescape(g["product_name_ja"])))
                    for a in g.get("allergen_by_milk") or g.get("allergens") or [g]:
                        k = {SB[x]: "●" for x, v in a.items() if x in SB and v}
                        if len([x for x in a if x in SB]) != 29:
                            raise ValueError(f"品目の数が変わりました: {nm}")
                        m = a.get("_milk_type") or ""
                        if m and m not in SB_MILK:
                            raise ValueError(f"知らないミルクです: {m}")
                        rows.append((nm, cat, SB_MILK.get(m, ""), k))
    for n, c, k in by_milk(rows):
        t.add(ALL_M, name=n, cat=c, marks=k)
    return t


TULLYS = {"egg": "卵", "milk": "乳", "wheat": "小麦", "buckwheat": "そば", "peanut": "落花生", "shrimp": "えび", "crab": "かに", "walnut": "くるみ", "almond": "アーモンド", "abalone": "あわび", "squid": "いか",
          "salmon_roe": "いくら", "orange": "オレンジ", "cashew_nut": "カシューナッツ", "kiwi": "キウイフルーツ", "beef": "牛肉", "sesame": "ごま", "salmon": "さけ", "mackerel": "さば", "soybean": "大豆", "chicken": "鶏肉",
          "banana": "バナナ", "pork": "豚肉", "macadamia_nut": "マカダミアナッツ", "peach": "もも", "yam": "やまいも", "apple": "りんご", "gelatin": "ゼラチン", "seafood": "魚介類"}


def tullys(tmp):
    t, rows = Table(), []
    for kind in ("food", "drink"):
        d = json.loads(get(f"https://api.tullys.co.jp/api/allergies/{kind}"))
        t.updated = max(t.updated, find_date(d["updated"], YMD))
        for x in d["items"]:
            a = {**x["allergens"]["primary"], **x["allergens"]["secondary"]}
            if {k.replace("allergy_", "") for k in a} != set(TULLYS) or set(a.values()) - {0, 1}:
                raise ValueError(f"品目か印が変わりました: {x['names']['display']}")
            nm = clean_name(re.sub(r"<[^>]+>", "", html.unescape(html.unescape(x["names"]["display"]))))
            rows.append((nm, f"{kind}|{clean_name(x['item_category'].split('／')[0])}", clean_name(x["attributes"]["milk_type"]), {TULLYS[k.replace("allergy_", "")]: "●" for k, v in a.items() if v}))
    for n, c, k in by_milk(rows):
        t.add(ALL_M, name=n, cat=c, marks=k)
    return t


def doutor(shop):
    def f(tmp):
        t = Table()
        for kind in ("food", "drink"):
            s = soup(get(f"https://allergy.doutor.co.jp/allergy_check/{shop}/allergy/{kind}/"))
            t.updated = max(t.updated, newest(s.get_text(" "), "更新日[:：]" + YMD))
            for tb in s.find_all("table"):
                r = webtable(tb)
                k = next(i for i, x in enumerate(r) if is_head(heads(x), 28))
                cur = heads(r[k])
                for x in r[k + 1:]:
                    if len(x) != len(r[k]):
                        raise ValueError(f"列の数が合いません: {x[:4]}")
                    nm = clean_name(re.sub(r"[A-Za-z][A-Za-z ,.'&()/~-]{6,}$", "", nfkc(x[2])))
                    if nm and "Egg" not in x:
                        t.add(cur, name=nm, cat=f"{kind}|{clean_name(x[0])}", memo=clean_name(x[1]), marks=marks_of(cur, x))
        only = {}
        for r in t.rows:                                   # 「ミックスサンド(九州)」は九州だけの品。ふつうの「ミックスサンド」は、九州のほかの品になる
            if m := re.search(r"\s*\((九州・沖縄|九州|沖縄|北海道)\)$", r["name"]):
                r["name"], r["pref"] = r["name"][:m.start()], {"九州": KYUSHU, "沖縄": [47], "九州・沖縄": KYUSHU + [47], "北海道": [1]}[m.group(1)]
                only.setdefault(r["name"], set()).update(r["pref"])
        for r in t.rows:
            if r["name"] in only and not r.get("pref"):
                r["pref"] = sorted(-p for p in only[r["name"]])
        return t
    return f


# ---------------------------------------------------------------- ピザ
def dominos(tmp):
    t, cur = Table(), None
    mark = {"ContainAllergen": "●", "MayContainAllergen": "▲", "MayContainAllergenInStoreProcess": "▽", "DoesNotContainAllergen": ""}
    for kind in ("pizzas", "sides"):
        s = soup(get(f"https://www.dominos.jp/allergen-{kind}-information/"))
        for tb in s.find_all("table"):
            top = ""
            for tr in tb.find_all("tr"):
                c = tr.find_all(["th", "td"])
                m = heads([x.get_text("", strip=True) for x in c])
                if is_head(m, 28):
                    cur = m
                    continue
                if len(c) < 29:
                    top = clean_name(tr.get_text(" ", strip=True)) or top
                    continue
                nm = clean_name(c[0].get_text(" ", strip=True))
                crust = clean_name(c[1].get_text(" ", strip=True)) if len(c) > 29 else ""
                top = nm or top
                marks = {}
                for x in c[-28:]:                        # 品目は、列ではなくセルの title に書かれている
                    a = allergen(x.get("title") or "")
                    if a not in cur.values():
                        raise ValueError(f"品目が分かりません: {top} {x.get('title')}")
                    k = next((v[len("AllergenStatus_"):] for v in x["class"] if v.startswith("AllergenStatus_")), "不明")
                    if mark.get(k, k):
                        marks[a] = mark.get(k, k)
                t.add(cur, name=top, cat=kind, memo=crust, marks=marks)
    return t


# ---------------------------------------------------------------- ラーメン・そば
def rairaitei(tmp):
    """品名と「」で囲んだ品目が、文字で並んでいる。"""
    s = soup(get("https://www.rairaitei.co.jp/allergy/"))
    t = Table()
    for dl in s.select("dl.allergy_list"):
        cat = clean_name(dl.find_previous("h3").get_text(" ", strip=True)).strip("[] ")
        for dt in dl.find_all("dt"):
            dd = dt.find_next_sibling()
            if dd.name != "dd":
                raise ValueError(f"品目がありません: {dt.get_text()}")
            x = nfkc(dd.get_text(" ", strip=True))
            w = re.findall("「([^」]+)」", x)
            if not w and not re.search("なし|ありません|^[-ー]?$", x):
                raise ValueError(f"読めない品目です: {x}")
            t.add(ALL28, name=clean_name(dt.get_text(" ", strip=True)), cat=cat, marks={a: "●" for a in listed("・".join(w))})
    return t


def ichiran(tmp):
    s = soup(get("https://ichiran.com/ramen/allergie.html"))
    r = webtable(s.find("table"))
    k = next(i for i, x in enumerate(r) if is_head(heads(x), 28))
    cur, t, last = heads(r[k]), Table(), "メニュー"
    for x in r[k + 1:]:
        if not x:
            continue
        nm = clean_name(x[0])
        if len(set(x)) == 1 or not nm:                   # 「■メニュー」などの小見出し
            last = nm.strip("■") or last
            continue
        t.add(cur, name=nm, cat=last, marks=marks_of(cur, x))
    return t


def ippudo_url():
    """ページの中身が別のファイルに入っているので、その場所を組み立ててから探す。"""
    h = get("https://www.ippudo.com/menu").decode("utf-8").replace("\\u002F", "/")
    base = re.search(r'snapshot_path:"([^"]+)"', h).group(1)
    page = re.search(r'id:"menu",position:\{[^}]*\},type:"page",uuid:"([^"]+)"', h).group(1)
    v = re.findall(r"https://storage\.googleapis\.com/studio-design-asset-files/[^\"\\]+?\.pdf", get(f"{base}page-views/{page}.json").decode("utf-8"))
    return v[0]


def beardpapa_url():
    """商品のページから開く。"""
    for u in dict.fromkeys(re.findall(r'href="(https://www\.beardpapa\.jp/lineup/\d+/)"', get("https://www.beardpapa.jp/").decode("utf-8"))):
        m = re.search(r'https://www\.beardpapa\.jp/[^"\s]*?BP_allergy\d+\.pdf', get(u).decode("utf-8"))
        if m:
            return m.group(0)
    raise RuntimeError("アレルギー表のリンクがありません")


# ---------------------------------------------------------------- 罫線で読めない表（文字の位置から読む）
MARKS = set("●○◎△▲■□〇◯★☆※")


def chars_of(pg, x0, x1, y0=0, y1=99999, gap=3):
    """lines_of と同じだが、となりの語とくっつくときのために、1文字ずつの位置で切り分ける。"""
    out = []
    for c in sorted((c for c in pg.chars if x0 <= c["x0"] < x1 and y0 <= (c["top"] + c["bottom"]) / 2 < y1), key=lambda c: (c["top"] + c["bottom"]) / 2):
        y = (c["top"] + c["bottom"]) / 2
        if out and abs(out[-1][0] - y) < gap:
            out[-1][1].append(c)
        else:
            out.append([y, [c]])
    return [(y, t) for y, v in out if (t := clean_name("".join(c["text"] for c in sorted(v, key=lambda c: c["x0"]))))]


def lines_of(pg, x0=0, x1=9999, y0=0, y1=99999, gap=3, tol=2):
    """ページの語を、高さが同じものごとに1行にまとめる → [(高さ, 文字列)]"""
    out = []
    for w in sorted((w for w in pg.extract_words(keep_blank_chars=True, x_tolerance=tol) if x0 <= w["x0"] < x1 and y0 <= (w["top"] + w["bottom"]) / 2 < y1), key=lambda w: (w["top"] + w["bottom"]) / 2):
        y = (w["top"] + w["bottom"]) / 2
        if out and abs(out[-1][0] - y) < gap:
            out[-1][1].append(w)
        else:
            out.append([y, [w]])
    return [(y, clean_name(" ".join(w["text"] for w in sorted(v, key=lambda w: w["x0"])))) for y, v in out]


def head_by_pos(pg, x0, y0, y1, pitch, x1=9999):
    """縦書きや折り返しの見出しを、横の位置が近い文字ごとにまとめて品目名にする → {横の位置: 品目}"""
    cols = []
    for c in sorted((c for c in pg.chars if x0 <= c["x0"] < x1 and y0 <= (c["top"] + c["bottom"]) / 2 < y1 and c["text"].strip()), key=lambda c: (c["x0"] + c["x1"]) / 2):
        x = (c["x0"] + c["x1"]) / 2
        if cols and x - cols[-1][0] < pitch * .5:
            cols[-1][1].append(c)
            cols[-1][0] = x
        else:
            cols.append([x, [c]])
    out = {}
    for x, v in cols:
        t = squash("".join(c["text"] for c in sorted(v, key=lambda c: (round(c["top"]), c["x0"]))))
        a = allergen(t) or IGNORED.get(t) or heading(t)
        if a:
            out[sum((c["x0"] + c["x1"]) / 2 for c in v) / len(v)] = a
    return out


def rows_by_pos(pg, cols, names, y0, y1=99999, pitch=10, gap=3, tol=2, byte=False):
    """品名の行と、同じ高さの印を組にする → [(高さ, 品名, {品目: 印})]。どの品名にも合わない印や、どの列にも合わない印があれば止める。"""
    rows = [[y, t, {}] for y, t in (chars_of(pg, *names, y0, y1, gap) if byte else lines_of(pg, *names, y0, y1, gap, tol)) if t]
    for c in pg.chars:
        y, x = (c["top"] + c["bottom"]) / 2, (c["x0"] + c["x1"]) / 2
        if nfkc(c["text"]) not in MARKS or not y0 <= y < y1 or x < min(cols) - pitch or x > max(cols) + pitch:
            continue
        k = min(cols, key=lambda q: abs(q - x))
        r = min(rows, key=lambda r: abs(r[0] - y), default=None)
        if abs(k - x) > pitch * .5 or not r or abs(r[0] - y) > 8:
            raise ValueError(f"印の位置が合いません: {r and r[1]} {x:.0f} {y:.0f}")
        r[2][cols[k]] = nfkc(c["text"]).replace("〇", "○").replace("◯", "○") + r[2].get(cols[k], "")
    return rows


def texts(pg, names, where, y0=0, y1=99999, gap=3):
    """品目が文字で書かれた表 → [(高さ, 品名, 品目の文)]。品目の行は、いちばん近い品名に付ける。"""
    rows = [[y, t, ""] for y, t in lines_of(pg, *names, y0, y1, gap) if t]
    for y, t in lines_of(pg, *where, y0, y1, gap):
        if rows:
            r = min(rows, key=lambda r: abs(r[0] - y))
            r[2] += t
    return rows


EN = {"Egg": "卵", "Milk": "乳", "Wheat": "小麦", "Shrimp": "えび", "Cashew": "カシューナッツ", "Crab": "かに", "Walnut": "くるみ", "Buck": "そば", "Peanuts": "落花生", "Almonds": "アーモンド", "Abalone": "あわび", "Squid": "いか",
      "Orange": "オレンジ", "Kiwi": "キウイフルーツ", "Beef": "牛肉", "Sesame": "ごま", "Mackerel": "さば", "Soybeans": "大豆", "Chicken": "鶏肉", "Banana": "バナナ", "Pork": "豚肉", "Peach": "もも", "Apple": "りんご", "Gelatin": "ゼラチン"}


def chars_by_y(pg, x0, x1, y0=0):
    """横の範囲にある文字を、高さごとにまとめて、左から並べる。"""
    ys = {}
    for c in pg.chars:
        if x0 <= c["x0"] < x1 and c["top"] > y0:
            ys.setdefault(round((c["top"] + c["bottom"]) / 2), []).append(c)
    return [(y, "".join(c["text"] for c in sorted(v, key=lambda c: c["x0"]))) for y, v in sorted(ys.items())]


def coffeekan(tmp):
    """珈琲館。罫線がなく、見出しの日本語も重なって読めないので、英語の見出しと、品名の日本語の行の位置を使う。"""
    p = pdf(tmp, "coffeekan", "https://c-united.co.jp/coffeekan/products/pdf/khk_kcal.pdf")
    t = Table()
    with pdfplumber.open(p) as d:
        t.updated = newest(" ".join(w["text"] for w in d.pages[0].extract_words() if w["top"] < 240), YMD)
        for pg in d.pages:
            ws = [w for w in pg.extract_words() if w["text"] in EN and w["x0"] > 340]
            top = min(w["top"] for w in ws if w["text"] == "Wheat")
            cols = {w["x0"] + 5: EN[w["text"]] for w in ws if abs(w["top"] - top) < 8}
            step = sorted(cols)
            for a, near, off in (("いくら", "いか", 1), ("さけ", "ごま", 1), ("マカダミアナッツ", "豚肉", 1), ("やまいも", "もも", 1)):      # 2段に分かれている見出し
                x = next(k for k in step if cols[k] == near)
                cols[x + 10.1 * off] = a
            if len(cols) != 28:
                raise ValueError(f"見出しの数が合いません: {len(cols)}")
            jp = lambda x0, x1: [(y, q) for y, q in chars_by_y(pg, x0, x1, 262) if re.search("[ぁ-んァ-ヶ一-龠]", q)]
            names = jp(172, 268)
            side = []                                    # 左の区分。日本語と英語が何行かに分かれているので、ひとかたまりにする
            for y, q in chars_by_y(pg, 126, 153, names[0][0] - 6):
                if side and y - side[-1][1] < 8 and not (re.search("[ぁ-んァ-ヶ一-龠]", q) and re.search("[A-Za-z]{3}", side[-1][3]) and "季節" not in side[-1][2]):
                    side[-1][1], side[-1][3] = y, q
                    side[-1][2] += " " + q if re.search("[ぁ-んァ-ヶ一-龠]", q) else ""
                else:
                    side.append([y, y, q, q])
            mid = [y + 2 for y, _ in names]              # 1行は日本語と英語の2段なので、まん中は日本語の少し下
            cut = [mid[0] - 5.2] + [(u + v) / 2 for u, v in zip(mid, mid[1:])] + [mid[-1] + 5.2]
            y0, edge = cut[0], []                        # 区分の名前は、つながったマスのまん中にあるので、上から順に下の端が決まる
            for u, v, q, _ in side:
                y1 = u + v - y0
                y0 = min(cut, key=lambda k: abs(k - y1))
                if abs(y0 - y1) > 9:
                    raise ValueError(f"区分の高さが合いません: {q} {y1:.0f}")
                edge.append((y0, q))
            if edge[-1][0] != cut[-1]:
                raise ValueError(f"区分の数が合いません: {edge[-1]} {cut[-1]}")
            for y, nm in names:
                m = {}
                for c in pg.chars:
                    if c["text"] == "●" and c["x0"] > 340 and -2 < (c["top"] + c["bottom"]) / 2 - y < 6:
                        x = min(cols, key=lambda k: abs(k - (c["x0"] + c["x1"]) / 2))
                        if abs(x - (c["x0"] + c["x1"]) / 2) > 5:
                            raise ValueError(f"印の位置が分かりません: {nm}")
                        m[cols[x]] = "●"
                t.add(cols, name=clean_name(nm), cat=clean_name(next(q for e, q in edge if y + 2 < e)), marks=m)
    return t


def goemon(tmp):
    p = pdf(tmp, "goemon", find_link("https://www.yomenya-goemon.com/menu/", r"allergylist\d+\.pdf"))
    t, base = Table(), None
    t.updated = newest(pdf_text(p, 1, 9), YMD, SLASH)
    with pdfplumber.open(p) as d:
        for pg in d.pages:
            ys = sorted(w["top"] for w in pg.extract_words() if w["text"] == "番" and w["x0"] < 60)      # 見出しのある高さ
            for i, y in enumerate(ys):
                cols = head_by_pos(pg, 395, y - 62, y + 46, 19)
                if not base:                             # 列の位置はどの表も同じ。はじめの見出しにそろえて、読みそこねた品目がないようにする
                    base = cols
                    if len(set(cols.values())) != 29:
                        raise ValueError(f"見出しが読めません: {cols}")
                if any(min(abs(x - k) for k, v in base.items() if v == a) > 3 for x, a in cols.items()) or len(cols) < 26:
                    raise ValueError(f"見出しの位置が変わりました: {pg.page_number}ページ")
                cat = clean_name(" ".join(q for h, q in lines_of(pg, 30, 390, y - 90, y - 55)))
                end = ys[i + 1] - 92 if i + 1 < len(ys) else pg.height
                for h, nm, m in rows_by_pos(pg, base, (78, 350), y + 46, end, 19):
                    t.add(base, name=nm, cat=cat, marks=m)
    return t


def kairikiya(tmp):
    """見出しは絵だけなので、並びは「小麦・えび・卵・…」という注意書きの文から読む。右と左に2つの表が並んでいる。"""
    p = pdf(tmp, "kairikiya", "https://www.kairikiya.co.jp/allergen.pdf")
    text = pdf_text(p, 1, 9)
    t = Table()
    t.updated = newest(text, YMD, SLASH)
    order = [allergen(x) for x in re.search(r"\((小麦・[^()]+)\)", text).group(1).split("・")]
    if len(order) != 9 or None in order:
        raise ValueError(f"品目の並びが読めません: {order}")
    with pdfplumber.open(p) as d:
        for pg in d.pages:
            for tb in pg.extract_tables():
                if len(tb[0]) not in (10, 20):
                    continue
                for k in range(0, len(tb[0]), 10):
                    for r in tb[1:]:
                        nm = clean_name("".join(x for x in (r[k] or "").split("\n") if re.search("[ぁ-んァ-ヶ一-龠]", x)))
                        if nm:
                            t.add(order, name=nm, cat="左" if k == 0 else "右", marks={a: v for a, c in zip(order, r[k + 1:k + 10]) if (v := sym(c))})
    return t


def shoan(tmp):
    """鐘庵。そばとうどんの2つの表が横に並んでいる。"""
    p = pdf(tmp, "shoan", "https://shoan.co.jp/allergen.pdf")
    t = Table()
    t.updated = newest(pdf_text(p), YMD + "現在")
    with pdfplumber.open(p) as d:
        pg = d.pages[0]
        for x0, x1 in ((0, 395), (395, 842)):
            cols = head_by_pos(pg, x0 + 120, 62, 78, 34, x1)
            if sorted(cols.values()) != sorted(["卵", "乳", "小麦", "そば", "落花生", "えび", "かに"]):
                raise ValueError(f"見出しが読めません: {cols}")
            for y, nm, m in rows_by_pos(pg, cols, (x0, x0 + 125), 80, 440, 20):
                t.add(cols, name=nm.replace(" ", ""), cat="", marks=m)
    return t


def pizza(url, cid):
    """シカゴピザとナポリの窯（同じ会社の表）。列の間かくが決まっている。"""
    order = "えび かに くるみ 小麦 そば 卵 乳 落花生 アーモンド あわび いか いくら オレンジ カシューナッツ キウイフルーツ 牛肉 ごま さけ さば 大豆 鶏肉 バナナ 豚肉 マカダミアナッツ もも やまいも りんご ゼラチン".split()

    def f(tmp):
        p = pdf(tmp, cid, url)
        t = Table()
        t.updated = newest(pdf_text(p, 1, 9), YMD)
        with pdfplumber.open(p) as d:
            for pg in d.pages:
                mu = [c for c in pg.chars if c["text"] in "麦⻨" and c["top"] < 90 and c["x0"] > 205]
                if not mu or "アレルゲン情報" not in nfkc(pg.extract_text()):
                    continue
                x = (mu[0]["x0"] + mu[0]["x1"]) / 2
                cols = {x + 12.5 * (i - 3): a for i, a in enumerate(order)}
                head = "".join(c["text"] for c in pg.chars if c["top"] < 72 and abs((c["x0"] + c["x1"]) / 2 - (x + 12.5 * 16)) < 6)
                if "大" not in head and "豆" not in head and "ば" not in head and "ま" not in head:
                    raise ValueError("見出しの位置が変わりました")
                for y, nm, m in rows_by_pos(pg, cols, (0, 205), 76, pg.height, 12.5):
                    t.add(order, name=nm, cat=str(pg.page_number), marks=m)
        return t
    return f


def wendys(tmp):
    p = pdf(tmp, "wendys", ("https://wendys-firstkitchen.co.jp/calorie/pdf/allergy_collabo_pdf.pdf"))
    t, cat = Table(), ""
    t.updated = newest(pdf_text(p, 1, 9), YMD, SLASH)
    with pdfplumber.open(p) as d:
        for pg in d.pages:
            mu = [c for c in pg.chars if c["text"] in "麦⻨" and c["x0"] > 220 and any(q["text"] == "小" and abs(q["x0"] - c["x0"]) < 2 and 0 < c["top"] - q["top"] < 20 for q in pg.chars)]
            if not mu:
                continue
            y = mu[0]["top"]
            cols = {k: v for k, v in head_by_pos(pg, 222, y - 14, y + 34, 14.6).items() if k < 632}
            if len(cols) < 28:
                continue
            for h, nm, m in rows_by_pos(pg, cols, (0, 222), y + 34, pg.height, 14.6):
                if not m and not re.search(r"\d", "".join(q for _, q in lines_of(pg, 632, 842, h - 4, h + 4))):
                    cat = nm
                    continue
                t.add(cols, name=nm, cat=cat, marks=m)
    return t


def listpdf(cid, url, names, where, cats=None, date=(YMD, SLASH), y0=0, skip=None, jp=False, cov=ALL28, none=r"^[-ー―]*$|^無$|^なし$", sec=None, pages=None, after=None, fix=None):
    """品名と「卵・乳・小麦」という文だけの表。names=品名の横の範囲, where=品目の文の横の範囲, cats=区分の横の範囲, y0=表の始まる高さ（2ページ目からは上の端から）"""
    def f(tmp):
        t = Table()
        for no, u in enumerate(url if isinstance(url, list) else [url]):
            p, cat = link(f"{cid}{no or ''}", tmp, u), ""
            t.updated = max(t.updated, newest(pdf_text(p, 1, 99), *date))
            with pdfplumber.open(p) as d:
                for pg in d.pages:
                    if pages and pg.page_number not in pages:
                        continue
                    top = y0 if pg.page_number == 1 else 0
                    if after:                            # 見出しの最後の行の下から
                        top = max((h for h, q in lines_of(pg, *where) if re.search(after, q)), default=0) + 4
                        if top == 4:
                            raise ValueError(f"見出しが見つかりません: {pg.page_number}ページ")
                        cat = next((q.strip("■") for _, q in lines_of(pg, y1=top) if q.startswith("■")), cat)
                    side = lines_of(pg, *cats) if cats else []
                    for y, nm, al in texts(pg, names, where, top):
                        if side and min(abs(h - y) for h, _ in side) < 4:
                            cat = min(side, key=lambda q: abs(q[0] - y))[1]
                        if jp and not re.search("[ぁ-んァ-ヶ一-龠]", nm) or skip and re.search(skip, nm):
                            continue
                        al = re.sub(r"※一部|が含まれます|[\d,]+\s*kcal", "", al).strip("・ ")
                        if sec and re.search(sec, nm) or not al:
                            cat = nm.strip("【】■ ")
                            continue
                        w = [x for x in re.split(r"[、・,/()\s]+", al) if x and not re.match(none, x)]
                        t.add(cov, name=fix(nm) if fix else nm, cat=cat, marks={a: "●" for a in listed("・".join(w))} if w else {})
        return t
    return f


def bricco(tmp):
    """カインズのフードコート。左に文字で、右に印で、同じことが2回書かれているので、両方を読んで突き合わせる。"""
    p = pdf(tmp, "bricco", "https://cafe-bricco.cainz.com/allergy/foodservice")
    t, cat = Table(), ""
    with pdfplumber.open(p) as d:
        for pg in d.pages:
            t.updated = max(t.updated, newest("\n".join(q for _, q in lines_of(pg, y1=40)), r"(\d{4})\.(\d{1,2})\.(\d{1,2})"))
            mu = next(c for c in pg.chars if c["text"] in "麦⻨" and 370 < c["x0"] < 400 and c["top"] < 60)
            cols = {}
            for w in pg.extract_words():
                a = allergen(w["text"])
                if a and abs(w["top"] - mu["top"]) < 3 and w["x0"] > 315:
                    cols[(w["x0"] + w["x1"]) / 2] = a
            for a, x in (("落花生", 457), ("カシューナッツ", 477), ("キウイフルーツ", 592), ("マカダミアナッツ", 779)):      # 3段に分かれている見出し
                cols[float(x)] = a
            if len(set(cols.values())) != 29:
                raise ValueError(f"見出しが読めません: {cols}")
            words = texts(pg, (0, 121), (121, 318), 56)
            marks = {round(y): m for y, _, m in rows_by_pos(pg, cols, (0, 121), 56, pg.height, 19)}
            for y, nm, al in words:
                if nm.startswith("【") or not al:
                    cat = nm.strip("【】 ")
                    continue
                w = [x for x in re.split(r"[、・,/()\s]+", al) if x and not re.match(r"^[-ー―]*$|^なし$", x)]
                said, seen = listed("・".join(w)) if w else set(), {a for a, v in marks[round(y)].items() if v}
                # 文と印が食いちがうときは、どちらかにあれば使っているとみなす
                t.add(cols, name=nm, cat=cat, marks={**{a: "●" for a in said | seen}})
    return t


def machida(tmp):
    """町田商店。マスの中に何品も並んでいるので、文字の位置から読む。"""
    p = pdf(tmp, "machida", "https://machidashoten.com/allergy/")
    t = Table()
    t.updated = newest(pdf_text(p, 1, 9), YMD, SLASH)
    with pdfplumber.open(p) as d:
        pg = d.pages[0]
        y = next(w["top"] for w in pg.extract_words() if w["text"] == "商品名")
        cols = head_by_pos(pg, 120, y - 21, y + 25, 14.8)
        if len(cols) != 28:
            raise ValueError(f"見出しが読めません: {len(cols)} {[a for a in ALL28 if a not in cols.values()]}")
        for h, nm, m in rows_by_pos(pg, cols, (0, 122), y + 25, pg.height, 14.8):
            if re.match(r"\d+\D", nm):
                t.add(cols, name=re.sub(r"^\d+\s*", "", nm), cat="", marks=m)
    return t


def vorno(tmp):
    """ヴォーノ・イタリア。丸が文字ではなく図形なので、図形の位置から読む。"""
    p = pdf(tmp, "vorno", raw("https://buono-web.com/", r"https?://buono-web\.com/[^\"'\s]*?allergen[^\"'\s]*?\.pdf"))
    t, cat = Table(), ""
    m = re.search(r"_(20\d\d)(\d\d)\.pdf", raw("https://buono-web.com/", r"https?://buono-web\.com/[^\"'\s]*?allergen[^\"'\s]*?\.pdf"))
    t.updated = f"{m.group(1)}-{m.group(2)}" if m else ""
    cov = ["卵", "乳", "小麦", "えび", "かに", "落花生", "そば"]
    with pdfplumber.open(p) as d:
        for pg in d.pages:
            cat = next((q.strip("【】") for _, q in lines_of(pg, y1=45) if q.startswith("【")), cat)
            head = None
            for box in pg.find_tables():
                rows = box.extract()
                k = next((i for i, r in enumerate(rows) if sum(1 for c in r if allergen(c or "") or squash(c or "") in ("海老", "乳製品")) >= 6), None)
                if k is not None:
                    head = box.rows[k].cells[-7:], box.bbox
                elif not head or abs(box.bbox[0] - head[1][0]) > 3 or abs(box.bbox[2] - head[1][2]) > 3:
                    continue                                          # 見出しのない「サラダ」の表は、上の表と列がそろっている
                cells, left = head[0], head[0][0][0] - 3
                cat = next((q.strip("【】") for _, q in reversed(lines_of(pg, y0=box.bbox[1] - 40, y1=box.bbox[1])) if q.startswith("【")), cat)
                for r, line in list(zip(rows, box.rows))[0 if k is None else k + 1:]:
                    nm, y0, y1 = next(((x, q[1], q[3]) for c, q in reversed(list(zip(r, line.cells))) if q and q[0] < left and (x := clean_name(c or ""))), ("", 0, 0))      # 区分のセルは何行にもまたがるので、高さは品名のセルで決める
                    nm = re.sub(r"^\(cid:\d+\)肉", "挽肉", nm)             # 「挽」だけ、文字の番号しか入っていない
                    if not nm or "(cid:" in nm:
                        continue
                    marks = {}
                    for a, c in zip(cov, cells):
                        n = sum(1 for q in pg.curves if c[0] < (q["x0"] + q["x1"]) / 2 < c[2] and y0 < (q["top"] + q["bottom"]) / 2 < y1 and q["width"] > 5)
                        if n:
                            marks[a] = "○"
                    memo = [clean_name(c) for c, q in zip(r, line.cells) if q and q[0] >= left and clean_name(c or "")]
                    if "※" in "".join(memo):                           # 「日替わりのため、詳しくはスタッフに」
                        marks = {a: "不明" for a in cov}
                    elif memo:                                        # 「牡蠣」など、文字で書かれているもの
                        nm += "(" + "・".join(memo) + "入り)"
                    t.add(cov, name=nm, cat=cat, marks=marks)
    return t


def happyvalley(tmp):
    """欄は小麦粉・乳製品・玉子・甲殻類・肉・ナッツ。デザートの表だけ、甲殻類が酒類に、肉がナッツに変わるので、見出しの行ごとに列を読み直す。
    ナッツは、備考に「ピーナッツ」とあれば落花生だけ。何も書かれていなければ、どのナッツも使っているものとして扱う。"""
    p = pdf(tmp, "happyvalley", "https://www.happyvalley.website/pdf/allergylist.pdf")
    t, cat, cov = Table(), "", ["卵", "乳", "小麦", "えび", "かに", "落花生", *NUTS]
    m = re.search(r"(20\d\d)\.(\d{1,2})", pdf_text(p))
    t.updated = f"{m.group(1)}-{int(m.group(2)):02}" if m else ""
    KIND = {"小麦粉": "小麦", "乳製品": "乳", "玉子": "卵", "甲殻類": "甲殻類", "肉": "肉", "ナッツ": "ナッツ", "酒類": "酒類"}
    with pdfplumber.open(p) as d:
        for pg in d.pages:
            heads, memo = [], lines_of(pg, 0, 9999)
            for w in pg.extract_words():
                k = KIND.get(nfkc(w["text"]).replace("⻨", "麦"))
                if k:
                    y = (w["top"] + w["bottom"]) / 2
                    if not heads or abs(heads[-1][0] - y) > 5:
                        heads.append((y, {}))
                    heads[-1][1][(w["x0"] + w["x1"]) / 2] = k
            heads.sort(key=lambda h: h[0])
            if any(not {"小麦", "乳", "卵"} <= set(h.values()) for _, h in heads) or not any("ナッツ" in h.values() for _, h in heads):
                raise ValueError(f"見出しが読めません: {heads}")
            for (y, cols), (end, _) in zip(heads, heads[1:] + [(pg.height, None)]):
                for h, nm, m in rows_by_pos(pg, cols, (46, 255), y - 6, end - 6, 34, byte=True):
                    if abs(h - y) < 8:                    # 見出しの行に、区分の名前が書かれている
                        cat = nm.strip("【】 ")
                        continue
                    note = " ".join(q for g, q in memo if abs(g - h) < 4)
                    k = {a: "●" for a in m if a in cov}
                    if "甲殻類" in m:
                        k.update({"えび": "●", "かに": "●"})
                    if "ナッツ" in m:
                        k.update({a: "●" for a in (["落花生"] if "ピーナッツ" in note.replace(nm, "", 1) else ["落花生", *NUTS])})
                    t.add(cov, name=nm, cat=cat, marks=k)
    return t


def kisoji(tmp):
    """木曽路。時期ごとにPDFが分かれているので、案内のPDFからリンクをたどって全部読み、印は合わせる。"""
    top = pdf(tmp, "kisoji", "https://navi.kisoji.co.jp/html/pdf/allergen-kisoji.pdf")
    with pdfplumber.open(top) as d:
        urls = list(dict.fromkeys(a["uri"] for pg in d.pages for a in pg.annots if (a.get("uri") or "").endswith(".pdf")))
    t = Table()
    for i, u in enumerate(urls or ["https://navi.kisoji.co.jp/html/pdf/allergen-kisoji.pdf"]):
        p, cat = pdf(tmp, f"kisoji{i}", u), ""
        t.updated = max(t.updated, newest(pdf_text(p, 1, 9), YMD, SLASH))
        for pn, _, cur, r in tables(p, 20):
            nm = clean_name(r[0])
            if nm.startswith("<"):
                cat = nm.strip("<>")
            elif nm and not all(r[k] is None for k in cur):
                t.add(cur, name=nm, cat=cat, marks=marks_of(cur, r))
    return t


def pietro(tmp):
    """印の代わりに、品目の名前が書かれている表。"""
    t = Table()
    for i, x in enumerate(("restaurant", "lunch", "dinnermenu")):
        p, cat = link(f"pietro{i}", tmp, ("https://www.pietro.co.jp/pickup/menuallergylist", rf"\d+_allergy_{x}\.pdf")), x
        t.updated = max(t.updated, newest(pdf_text(p, 1, 9), YMD, SLASH))
        for _, _, cur, r in tables(p, 27):
            nm = clean_name(r[1]) if len(r) > 1 else ""
            if all(r[k] is None for k in cur):
                if "▼" in (r[0] or ""):
                    cat = clean_name(r[0]).strip("▼ ")
                continue
            if nm:
                t.add(cur, name=nm, cat=f"{x}|{cat}", marks={a: v if v == "?結合" else "●" for a, v in marks_of(cur, r).items()})
    return t


def htmltable(url, updated=None, skip=None, every=False):
    """Webページの表。見出しの行に品目名が並んでいるもの。区分は、すぐ前の見出し。"""
    def f(tmp):
        s = soup(get(url))
        t = Table()
        t.updated = newest(s.get_text(" "), *(updated or (YMD,)))
        for tb in s.find_all("table"):
            r = webtable(tb)
            k = next((i for i, x in enumerate(r[:4]) if is_head(heads(x), 20)), None)
            if k is None:
                continue
            cur, h = heads(r[k]), tb.find_previous(["h2", "h3", "h4"])
            for x in r[k + 1:]:
                nm = clean_name(x[0]) if x else ""
                if nm and len(x) == len(r[k]) and not (skip and re.search(skip, nm)):
                    t.add(cur, name=nm, cat=clean_name(h.get_text(" ", strip=True)) if h else "", marks=marks_of(cur, x))
        return t
    return f


def bk_url():
    """メニューのページにある「栄養成分・アレルゲン情報」のPDFの場所を、サイトと同じ問い合わせで調べる。"""
    q = {"header": {"result": True, "error_code": "", "error_text": "", "info_text": "", "message_version": "", "login_session_id": "", "trcode": "BKJ0310", "cdCallChnn": "02"}, "body": {"infoType": "02"}}
    r = session.post("https://www.burgerking.co.jp/burgerking/BKJ0310.json", data={"message": json.dumps(q)}, headers={"Referer": "https://www.burgerking.co.jp/menu"}, timeout=60)
    return re.search(r"https://www\.burgerking\.co\.jp/images/org/pdf/[^\"]+?\.pdf", r.text.replace("\\/", "/")).group(0)


def burgerking(tmp):
    """品名のマスに何行も入っていることがあるので、品名は行の高さから読む。"""
    p = pdf(tmp, "burgerking", bk_url())
    t, cat = Table(), ""
    t.updated = newest(pdf_text(p), r"最終更新日\s*(\d{4})\.(\d{1,2})\.(\d{1,2})")
    with pdfplumber.open(p) as d:
        for pg in d.pages:
            words = pg.extract_words(keep_blank_chars=True, x_tolerance=2)
            for box in pg.find_tables():
                cur = None
                for r, line in zip(box.extract(), box.rows):
                    m = heads(r)
                    if is_head(m, 28):
                        cur, right = m, line.cells[2][0]
                        continue
                    if not cur or not re.fullmatch(r"[\d,.]+", (r[2] or "").strip()):      # 重さの数字がある行だけが商品
                        if cur and "メニュー" in (r[0] or ""):
                            cat = clean_name(r[0])
                        continue
                    y0, y1 = line.cells[2][1], line.cells[2][3]
                    v = sorted((w for w in words if 100 < w["x0"] < right - 1 and y0 <= (w["top"] + w["bottom"]) / 2 < y1), key=lambda w: (round(w["top"]), w["x0"]))
                    nm = clean_name("".join(w["text"] for w in v))
                    if not nm:
                        raise ValueError(f"品名が読めません: {r[:6]}")
                    t.add(cur, name=nm, cat=cat, marks=marks_of(cur, r))
    return t


def dipper(tmp):
    """ディッパーダン。ページごとに列の位置がちがうので、どの行にもあるカロリーの数字を目印にする。"""
    t = Table()
    for i, x in enumerate((r"crepe\d+\.pdf", r"other\d+\.pdf", r"drink\d+\.pdf")):
        p = link(f"dipper{i}", tmp, ("https://dipperdan.jp/allergen/", rf"/img/allergen/{x}"))
        t.updated = max(t.updated, newest(pdf_text(p, 1, 9), SLASH))
        with pdfplumber.open(p) as d:
            for pg in d.pages:
                ws = pg.extract_words()
                ti = next((q.strip("■") for _, q in lines_of(pg, y1=90) if q.startswith("■")), "")
                head = next(w for w in ws if w["text"].startswith("表示義務"))
                done = set()
                for w in ws:
                    if not re.fullmatch(r"([\d,]+)?kcal", w["text"]) or w["top"] < head["top"] or round(w["top"]) in done:
                        continue
                    done.add(round(w["top"]))
                    y = (w["top"] + w["bottom"]) / 2
                    near = sorted((q for q in ws if abs((q["top"] + q["bottom"]) / 2 - y) < 5), key=lambda q: q["x0"])
                    num = [i for i, q in enumerate(near) if re.fullmatch(r"([\d,]+)?(kcal)?", q["text"]) and q["x0"] > 120]      # サイズごとにカロリーが2つ並ぶ行もある
                    nm = clean_name(" ".join(q["text"] for q in near[:num[0]]))
                    al = [z for q in near[num[-1] + 1:] for z in re.split(r"[、・,\s]+", nfkc(q["text"])) if z and not re.match(r"^[-ー―]+$", z)]
                    nm = re.sub(r"^(クレープ|ドリンク)\s+(?=\S)", "", nm)
                    if nm:
                        t.add(ALL_M, name=nm, cat=ti, marks={a: "●" for a in listed("・".join(al))} if al else {})
    return t


def olive(tmp):
    """オリーブの丘。アレルゲン検索のページが読んでいるデータを、そのまま使う。"""
    base = "https://allergen-web.olivenooka.jp/101/"
    al = {x["id"]: allergen(re.sub(r"[(（].*", "", x["name"])) or IGNORED.get(squash(x["name"])) for x in json.loads(get(base + "allergen.json"))}
    cat = {x["id"]: clean_name(x["name"]["ja"]) for x in json.loads(get(base + "category.json"))}
    t = Table()
    t.updated = json.loads(get(base + "generation.json"))[0]["production_published_at"][:10]
    cov = [a for a in CANON if a in al.values()]
    for x in json.loads(get(base + "menu.json")):
        if not x["is_visible"] or not x["allergen_display_flag"]:
            continue
        marks = {}
        for a in x["allergen_data"]:
            v = OLIVE.get(a["type"], str(a["type"]))
            if v and al.get(a["id"]):
                marks[al[a["id"]]] = v
        t.add(cov, name=clean_name(x["menu_name"]["ja"]), cat=cat.get(x["main_category"], ""), marks=marks)
    return t


def bagel_note(n, c, m):
    """品名に「原材料の一部は卵・くるみを使用した設備で製造しています」と書かれているときは、その品目に △ を付ける。"""
    q = re.search(r"※\s*原材料の一部は(.+?)を使用した設備で製造", n)
    if "設備" in n and not q:
        raise ValueError(f"注意書きが読めません: {n}")
    for a in listed(q.group(1)) if q else ():
        m.setdefault(a, "△")
    q = "クリームチーズサンド" if c == "クリームチーズサンド" else "クリームチーズ" if "クリームチーズ" in c else "マフィン" if "マフィン" in c else "ミニベーグル" if "ミニ" in c else "ベーグル" if "ベーグル" in c else ""      # どの区分にも「プレーン」がある
    return re.sub(r"\s*※.*$", "", f"{q} {n}" if q and q not in n else n).strip(), c, m


def gindaco_name(n, c, m):
    """「ソース」「あずき」のような短い品名に、何の味かを足す。区分は縦書きで文字の順がくずれているので、入っている文字で見分ける。"""
    k = set(re.sub(r"[()・ー]", "", c))
    q = "たこ焼" if c == "たこ焼" else "薄皮たい焼" if c == "薄皮たい焼" else "クロワッサンたい焼" if {"ク", "ロ", "ワ", "サ"} <= k else "たい焼ぼー" if c == "ぼーたこ焼" else "かき氷" if "かき氷" in c else "アイス" if c.startswith("アイス") else ""
    n = re.sub(r"^(【[^】]*】)\s*", r"\1", n)
    return (f"{q} {n}" if q and not n.startswith("【") else n), ("付属品" if "付" in k and "属" in k else c), m


def kushikatsu(tmp):
    """串カツ田中。ピスタチオの欄は「確認中」なので、載っていない品目として扱う。"""
    t = sheet("kushikatsu", "https://www.kushi-tanaka.com/img/files/up/allergen/kushikatsu.pdf", 0, "page", twice=True, cover=ALL29)(tmp)
    for r in t.rows:
        r["marks"].pop("ピスタチオ", None)
    t.cov = [a for a in t.cov if a != "ピスタチオ"]
    return t


ALL_M = [a for a in CANON if a != "ピスタチオ"]      # いまの28品目（マカダミアナッツを含む）
OLIVE = {0: "", 13: "△", 14: "△", 15: "●"}          # 13・14 は、画面で「混入の可能性」に数えられている
MAP28 = "https://www.saint-marc-hd.jp/allergy_check/files/co/allergen/"


def kineya_text(cid, no, pattern):
    """グルメ杵屋の店の「グランドメニュー別 カロリー/アレルギー 一覧表」。区分のマスが何行分もつながっているので、左の横線で区切り、品名と印は高さで組にする。"""
    def f(tmp):
        p, t = pdf(tmp, cid, find_link(f"https://gourmet-kineya.co.jp/brands/menu/{no}", pattern)), Table()
        t.updated = newest(pdf_text(p, 1, 3), YMD)
        with pdfplumber.open(p) as d:
            for pg in d.pages:
                if "一覧表" not in nfkc("".join(c["text"] for c in pg.chars)):          # 後ろのページは、外国語のメニューの画像
                    continue
                cut = sorted({round(e["top"]) for e in pg.edges if e["orientation"] == "h" and e["x0"] < 60 and e["x1"] - e["x0"] > 20 and e["top"] > 60})
                cut = [y for i, y in enumerate(cut) if not i or y - cut[i - 1] > 3]          # はじめの2本は見出しの上と下
                end = min((y for y, x in lines_of(pg, 0, 600, cut[1]) if re.search(r"^※店舗|ご注意|^一覧表をご覧|^\d+ ?/ ?\d+ ?ページ", x)), default=float(pg.height))          # 表の下の注意書きかページ番号
                cut = [y for y in cut if y < end - 3] + [end]
                cols = head_by_pos(pg, 355, cut[0], cut[1], 24)
                if len(cols) != 8:
                    raise ValueError(f"見出しが読めません: {cols}")
                rows = [[y, n, {}] for y, n in lines_of(pg, 94, 284, cut[1], cut[-1]) if n and not n.startswith("※")]
                sec = lines_of(pg, 40, 94, cut[1], cut[-1])
                for c in pg.chars:
                    y, x = (c["top"] + c["bottom"]) / 2, (c["x0"] + c["x1"]) / 2
                    if nfkc(c["text"]) not in MARKS or x < 355 or not cut[1] < y < cut[-1]:
                        continue
                    k, r = min(cols, key=lambda q: abs(q - x)), min(rows, key=lambda r: abs(r[0] - y))
                    if abs(k - x) > 9 or abs(r[0] - y) > 8:
                        raise ValueError(f"印の位置が合いません: {r[1]} {x:.0f} {y:.0f}")
                    r[2][cols[k]] = "●"
                for y, n, m in rows:
                    a, b = max(v for v in cut if v < y), min(v for v in cut if v > y)
                    c = "".join(x for v, x in sec if a < v < b)
                    n = re.sub(r"\s*※.*$", "", n).replace("―", "ー")
                    t.add(cols, name=f"{c} {n}" if c == "フライドチキン" else n, cat=c, marks=m)
        return t
    return f


GLYPHS = json.load(open(os.path.join(COPIED, "glyphs.json"), encoding="utf-8"))


def glyph(t, strict=True):
    """文字が番号（フォントの中の並び順）のまま入っているPDF。仮名は並び順どおり、漢字は tools/copied/glyphs.json の対応で文字に戻す。"""
    def one(m):
        n = int(m.group(1))
        c = chr(n - 11370) if 23723 <= n <= 23805 else chr(n - 11368) if 23817 <= n <= 23909 else GLYPHS.get(str(n))
        if not c and strict:
            raise ValueError(f"対応の分からない文字があります: {n}")
        return c or "?"
    return re.sub(r"\(cid:(\d+)\)", one, t or "")


def karubitaisho(tmp):
    """カルビ大将。2ページ目からは文字が番号のまま入っている。表の並びは onyasai などと同じ（番号・区分・品名・印）。"""
    p, t = pdf(tmp, "karubitaisho", find_link("https://www.kalubi-taisho.com/menu/3896/", r"uploads/[0-9a-f]{32}\.pdf アレルゲン情報$")), Table()
    t.updated = max((f"{y}-{int(m):02}-{int(d):02}" for y, m, d in re.findall(r"最終更新.\s*.\s*(\d{4})/(\d{1,2})/(\d{1,2})", nfkc(pdf_text(p, 1, 1)))), default="")
    with pdfplumber.open(p) as d:
        for pg in d.pages:
            bars = [(q["top"] + q["bottom"]) / 2 for q in pg.lines + pg.curves if (q.get("linewidth") or 0) >= 8 and q["width"] > pg.width * .5]      # 太い線で消してある品は載せない
            for box in pg.find_tables():
                tb = box.extract()
                h = next((i for i, r in enumerate(tb) if any(squash(glyph(c, False)) == "メニュー名" for c in r)), None)
                if h is None:
                    raise ValueError("見出しの行がありません")
                cur = {i: a for i, c in enumerate(tb[h]) if i > 2 and (a := allergen(squash(glyph(c))))}
                if len(cur) != 28:
                    raise ValueError(f"見出しが読めません: {len(cur)}")
                for r, line in zip(tb[h + 1:], box.rows[h + 1:]):
                    n = clean_name(glyph(r[2]))
                    if n and not any(line.bbox[1] - 2 < y < line.bbox[3] + 2 for y in bars):
                        t.add(cur, name=re.sub(r"_+\s*$", "", n).replace("_", " "), cat=clean_name(glyph(r[1])), marks={a: v for i, a in cur.items() if (v := sym(glyph(r[i])))})
    return t


ICONS = "小麦 そば 卵 乳 落花生 えび かに くるみ 大豆 牛肉 豚肉 鶏肉 ゼラチン あわび いか さけ さば いくら オレンジ キウイフルーツ もも りんご バナナ ごま カシューナッツ アーモンド マカダミアナッツ やまいも".split()
ICON = "a5a7adf5d1416be939d87fa0ebef157d0331b19a89c9cd5fda329ecfddfb5f7463060f8624376d0788ed6e83f735a4f9bb248259ff54ec1c"


def ichikakuya(tmp):
    """壱角家。見出しは絵だけなので、絵の並びが読み取ったときと同じかを確かめてから使う。空港や球場の店だけの表は読まない。"""
    p, t = pdf(tmp, "ichikakuya", "https://gardengroup.co.jp/allergy/ichikakuya.pdf"), Table()
    t.updated = newest(pdf_text(p, 1, 9), YMD)
    with pdfplumber.open(p) as d:
        for pg in d.pages:
            head = nfkc("".join(c["text"] for c in pg.chars))
            pic = "".join(hashlib.md5(i["stream"].rawdata).hexdigest()[:4] for i in sorted(pg.images, key=lambda i: i["x0"]))
            if "空港" in head or "球場" in head:
                continue
            if pic != ICON:
                raise ValueError("見出しの絵の並びが変わりました")
            tb = max(pg.extract_tables(), key=len)
            k = next(i for i, r in enumerate(tb) if clean_name(r[0]) == "メニュー名" or clean_name(r[1] or "") == "メニュー名")
            cur, last = dict(enumerate(ICONS, 2)), ""
            for r in tb[k + 1:]:
                last = clean_name(r[0]) or last
                if len(r) != 30:
                    raise ValueError(f"列の数が合いません: {len(r)}")
                if clean_name(r[1]):
                    t.add(cur, name=clean_name(r[1]), cat=last, marks=marks_of(cur, r))
    return t


def pics(*pattern):
    """画像の表のページから、画像の名前の並びを取り出す関数を作る。名前に日付や版が入っているので、差し替わると名前も変わる。"""
    def f(h):
        h = urllib.parse.unquote(html.unescape(h))
        return list(dict.fromkeys(x.split("/")[-1] for p in pattern for x in re.findall(p, h)))
    return f


def pdf_mark(h):
    """メニューのページにある「アレルギー」のPDF（全体が画像）。9〜17MBあるので、大きさと先頭の部分だけで、中身が同じかを見る。"""
    u = next(a["href"] for a in soup(h).find_all("a", href=True) if "アレルギー" in a.get_text())
    r = session.get(u, headers={"Range": "bytes=0-65535"}, timeout=60)
    r.raise_for_status()
    return [r.headers["Content-Range"].split("/")[-1] if r.status_code == 206 else str(len(r.content)), hashlib.sha1(r.content[:65536]).hexdigest()]


CHANPON = "https://chanpontei.com/allergy/", pics(r"/アレルゲン表_[\d_]+-scaled\.png")
TENKAIPPIN = "https://www.tenkaippin.co.jp/allergy_e/", pics(r"/uploads/\d{4}/\d\d/[^\"' ]*?(?:allergy|アレルギー)[^\"' ]*?\.png(?=[\"'])")
KINEYA = "https://gourmet-kineya.co.jp/brands/menu/1", pdf_mark
ORAGA = "https://gourmet-kineya.co.jp/brands/menu/10", pdf_mark


def shiroku_at(cid, page, need, side):
    """四六時中のうち、表が別になっている店。形は extra_sources.shiroku と同じ（9品目は印、ほかの品目は言葉）。need=表の外に書かれている、だしやたれの名前。side=小鉢の注の番号。"""
    def f(tmp):
        p, t, cat = pdf(tmp, cid, find_link(f"https://www.aeoneaheart.co.jp/special/{page}/", "店内飲食")), Table(), ""
        t.updated = newest(pdf_text(p, 1, 9), YMD + "現在")
        for _, _, cur, r in tables(p, 7):
            nm = clean_name(r[0])
            if nm.startswith("【") and empty(r[1:]):
                cat = nm.strip("【】")
            elif nm:
                t.add(ALL28, name=nm, cat=cat, marks={**marks_of(cur, r), **{a: "●" for a in listed(r[max(cur) + 1])}})
        notes = re.findall(r"^\s*(\S+?)\((?:[\d.]+)(?:g|ml|cc)(?:あたり)?\)\s*アレルゲン\s*:\s*(\S+)", nfkc(pdf_text(p, 1, 9)), re.M)
        if not need <= {n for n, _ in notes}:
            raise ValueError(f"だしとたれの表示が読めません: {notes}")
        for n, al in notes:
            t.add(ALL28, name=n, cat="別に付くもの", marks={a: "●" for a in listed(al)})
        return add_side(t, {side: "お浸し$"})
    return f


JP = re.compile(r"[ぁ-んァ-ヶ一-龠]")


def nanas(tmp):
    """ナナズグリーンティー。品目は「小麦、乳、大豆/Wheat, Milk…」と言葉で書かれている。大きさや温度で中身が同じ行は1つにまとめ、ミルクと豆乳のようにちがうときだけ名前に足す。"""
    page, rows, t = "https://www.nanasgreentea.com/pages/calories-and-allergy-infomation", [], Table()
    kinds = {"milk": "ミルク", "soy": "豆乳", "HOT": "温", "ICED": "冷", "COLD": "冷"}
    for k, pat in enumerate((r"期間限定メニュー.スイーツ", r"期間限定メニュー.フード", r"001_GM_drink", r"002_GM_sweets", r"003_GM_softserve")):
        p = pdf(tmp, f"nanas{k}", find_link(page, pat))
        t.updated = max(t.updated, newest(pdf_text(p, 1, 9), YMD))
        with pdfplumber.open(p) as d:
            for pg in d.pages:
                for tb in pg.extract_tables():
                    h = next((i for i, r in enumerate(tb) if any("アレルゲン" in (c or "") for c in r)), None)
                    if h is None:
                        raise ValueError("見出しがありません")
                    w = next(i for i, c in enumerate(tb[h]) if "アレルゲン" in (c or ""))
                    word = lambda c: clean_name("".join(x for x in (c or "").split("\n") if JP.search(x)).split("/")[0])
                    cat = name = ""
                    last = [""] * w
                    for r in tb[h + 1:]:
                        if not (r[w] or "").strip():                       # 単位の行
                            continue
                        cat = word(r[0]) or cat
                        if word(r[1]):
                            if name == "" and rows:                       # 品名が、何行かのまとまりの途中に書かれている表
                                rows[:] = [(word(r[1]), *x[1:]) if x[0] == "" else x for x in rows]
                            name, last = word(r[1]), last if name == "" else [""] * w
                        last = [last[i] if c is None or not c.strip() else c for i, c in enumerate(r[:w])]
                        v = [word(c) or kinds.get((c or "").strip(), "") for c in last[2:]]
                        seven = re.search(r"\(ごま ?※\)|（ごま ?※）", nfkc(r[w]).replace("\n", ""))                       # 別添えの七味唐がらしに入っているごま
                        a = listed(re.sub(r"[(（]ごま ?※[)）]", "", nfkc("".join(x for x in r[w].split("\n") if JP.search(x)))).split("/")[0])
                        rows.append((("ソフトクリーム " if k == 4 and "ソフト" not in name else "") + name, {0: "季節.", 1: "季節.", 2: "ドリンク.", 3: "", 4: "ソフトクリーム."}[k] + cat, next((x for x in reversed(v) if x), ""),
                                     {**{x: "●" for x in a}, **({"ごま": "●"} if seven else {})}))
    for n, c, m in by_milk([(re.sub(r"\u200b|\s*※$", "", n), *x) for n, *x in rows]):
        t.add(ALL28, name=n, cat=c, marks=m)
    return t


def tengu(tmp):
    """天狗（和食れすとらん）。「選んだ品目を使っていないメニュー」を返す公式の検索を、28品目ぶん調べて、出てこなかった品目を「使っている」とする。"""
    t, no = Table(), {}
    names = [i["value"] for i in soup(get("https://www.teng.co.jp/allergy/")).find_all("input", {"name": "allergen[]"})]
    want = {n: allergen(squash(n)) for n in names}
    if len(want) != 28 or None in want.values():
        raise ValueError(f"品目が読めません: {want}")
    for n, a in want.items():
        r = session.post("https://www.teng.co.jp/allergy/allergensearch.php", data={"brand": "2", "allergen[]": [n]}, timeout=60)
        r.raise_for_status()
        s = soup(r.content)
        if "和食れすとらん" not in s.get_text() or f"{n}が" not in re.sub(r"\s", "", s.get_text()):
            raise ValueError(f"検索の結果が開けません: {n}")
        no[a] = {(clean_name(x.h3.get_text()), clean_name(i.get_text())) for x in s.select("section.allergen-list") for i in x.find_all("li")}
        time.sleep(.3)
    for c, n in sorted(set().union(*no.values())):
        t.add(list(want.values()), name=re.sub(r"^単 (.*)", r"\1(単品)", n), cat=c, marks={a: "●" for a, v in no.items() if (c, n) not in v})
    return t


def manneken(tmp):
    """マネケン。1列目がカロリー、2列目が商品名。区分だけの行は、全部の列がつながっている。"""
    s, t, last = soup(get("https://www.manneken.co.jp/menu/info/allergy")), Table(), ""
    t.updated = newest(nfkc(s.get_text(" ")), YMD + "現在")
    tb = webtable(s.find("table"))
    h = next(i for i, r in enumerate(tb) if "商品名" in r)
    cur = {i: a for i, c in enumerate(tb[h]) if i > 1 and (a := allergen(squash(re.sub(r"[(（].*", "", c))))}
    if len(cur) != 29:
        raise ValueError(f"見出しが読めません: {len(cur)}")
    for r in tb[h + 1:]:
        if len(set(r)) == 1 and r:
            last = clean_name(r[0])
        elif len(r) == len(tb[h]) and clean_name(r[1]):
            t.add(cur, name=clean_name(r[1]), cat=last, marks=marks_of(cur, r))
    return t


def kamadoya(tmp):
    """本家かまどや。表がマスの並び（1品が、名前・栄養5つ・8品目）で書かれている。"""
    s, t = soup(get("https://www.honkekamadoya.co.jp/allergensearch/")), Table()
    head = [x.get_text(strip=True) for x in s.select("#ingredientListHead .komoku")][5:]
    cur = {i: allergen(squash(x)) for i, x in enumerate(head)}
    if len(cur) != 8 or None in cur.values():
        raise ValueError(f"見出しが読めません: {head}")
    for x in s.select("#ingredientList rt"):          # ふりがな
        x.decompose()
    row = []
    for x in [*s.select("#ingredientList > div"), None]:
        if x is None or "name" in x["class"]:
            if row:
                if len(row) != 14:
                    raise ValueError(f"マスの数が合いません: {row[0]} {len(row)}")
                t.add(cur, name=clean_name(row[0]), cat="", marks=marks_of(cur, row[6:]))
            row = []
        if x is not None:
            row.append(x.get_text(" ", strip=True) if "name" not in x["class"] else x.get_text("", strip=True))
    return t


def heartbread_url(kind):
    """お知らせの中の「カロリー・アレルゲン表一覧」にあるPDF（パンとクッキーの2つ）。"""
    page = find_link("https://www.heart-bread.com/news", "カロリー・アレルゲン表")
    for a in soup(get(page)).find_all("a", href=True):
        if a["href"].endswith(".pdf") and a.parent.get_text(" ", strip=True).startswith(kind):
            return a["href"].replace("http:", "https:")
    raise RuntimeError(f"{kind} の表がありません")


def heartbread(tmp):
    """□は「未確認」。欄のない5品目は、表の下の注意書き（※1）に「いずれの商品にも含まれておりません」とある。"""
    t = sheet("heartbread", [lambda x=x: heartbread_url(x) for x in ("パン", "クッキー")], 1, "page", date=(YMD,), prep=lambda n, c, m: (n, c, {a: "不明" if v == "□" else v for a, v in m.items()}))(tmp)
    note = re.search(r"※1、(.{0,140}?)いずれの商品にも含まれておりません", re.sub(r"\s", "", pdf_text(os.path.join(tmp, "heartbread.pdf"), 1, 9)))
    if note:
        t.cov = list(t.cov) + [a for a in ALL29 if a not in t.cov and a in note.group(1)]
    return t


def joined(f, *pairs):
    """1つのセルに2つの品名があって、印が何行にもまたがっている表。となり合う2品を1つにして、印を足し合わせる。"""
    def g(tmp):
        t = f(tmp)
        for a, b in pairs:
            i = next((i for i, r in enumerate(t.rows[:-1]) if r["name"] == a and t.rows[i + 1]["name"] == b), None)
            if i is not None:
                x, y = t.rows[i], t.rows.pop(i + 1)
                x["name"] = f"{a}・{b}"
                x["marks"] = {k: (x["marks"].get(k) or "") + (y["marks"].get(k) or "") for k in {**x["marks"], **y["marks"]}}
        return t
    return g


YUDE = sheet("yudetaro", ("https://yudetaro.jp/menu", r"/yude_calorie\d+\.pdf"), 2, 0, n=7)


def yudetaro(tmp):
    """ゆで太郎と、同じ店の中にあるもつ次郎。表のPDFは別々。もつ次郎のない店は、yudetaro1（ゆで太郎の表だけ）にしている。"""
    t = YUDE(tmp)
    m = sheet("motsujiro", ("https://yudetaro.jp/menu", r"/motsu_calorie\d{6}\.pdf"), 2, 0, n=7)(tmp)
    if set(m.cov) != set(t.cov):
        raise ValueError("ゆで太郎ともつ次郎で、載っている品目がちがいます")
    for r in m.rows:
        t.rows.append({**r, "cat": "もつ次郎：" + r["cat"]})
    t.updated = max(t.updated, m.updated)
    return t


def ginsara(tmp):
    """店ごとに表のPDFがある。静岡県の4店は、沼津・三島が東日本の表、浜松の2店が東海の表。片方だけにある品には店の名前を付ける。"""
    t, by = Table(), {}
    for area, shop in (("沼津・三島の店", "0205"), ("浜松の店", "0174")):
        p = pdf(tmp, f"ginsara{shop}", f"https://www.ginsara.jp/support/menu/{shop}.pdf")
        t.updated, cat = max(t.updated, newest(pdf_text(p, 1, 1), YMD)), ""
        for _, _, cur, r in tables(p, 20):
            cat = upright(r[0]) or cat
            n = clean_name((r[1] or "") + re.match(r"\D*", r[2] or "").group(0))      # 長い名前は、となりのカロリーの欄にはみ出している
            if n:
                by.setdefault((n, cat), {})[area] = (cur, {a: "●" if "●" in v else "?結合" if v == "?結合" else "" for a, v in marks_of(cur, r).items()})
    names = {}
    for (n, _), v in by.items():
        names.setdefault(n, set()).update(v)
    for (n, cat), v in by.items():
        for area, (cur, m) in v.items():
            t.add(cur, name=n if len(names[n]) == 2 else f"{area}：{n}", cat=cat, marks=m)
    return t


# ---------------------------------------------------------------- 静岡県の店（続き）
def stamina(tmp):
    """すたみな太郎（食べ放題）。使っている品目は、欄ではなく言葉で並んでいる。右の欄は、工場で混ざる可能性。
    店の種類ごとに○の欄がある。ふつうの店と PREMIUM BUFFET の2つの欄を見て、片方だけの品には印を付ける（静岡西店はふつうの店、浜松西インター店は PREMIUM BUFFET）。"""
    p = link("stamina", tmp, ("https://staminataro.jp/menu/", r"アレルゲン情報"))
    t = Table()
    t.updated = newest(pdf_text(p, 1, 1), r"(\d{4})\.(\d{1,2})\.(\d{1,2})\s*現在")
    with pdfplumber.open(p) as d:
        rows = [r for pg in d.pages for tb in pg.extract_tables() for r in tb]
    top = [clean_name(c) for c in rows[0]]
    a, b, k, m = top.index("すたみな太郎"), top.index("すたみな太郎PREMIUMBUFFET"), next(i for i, c in enumerate(top) if c.startswith("特定原材料")), next(i for i, c in enumerate(top) if "混入の可能性" in c)
    words = lambda cells: {x for c in cells if clean_name(c) and clean_name(c) != "米" for x in listed(c)}
    for r in rows:
        nm = clean_name(r[1])
        if clean_name(r[0]) == "分類" or not nm or re.search(r"※(?!店舗).{1,6}限定", nm):      # 「※大垣店限定」など、ほかの県の店だけの品
            continue
        west, pre = (bool(sym(r[i])) for i in (a, b))
        if not west and not pre:
            continue
        nm = re.sub(r"\s*※店舗店?限定$", "(一部の店)", nm)
        t.add(ALL28, name=nm, cat=clean_name(r[0]) + ("" if west and pre else "｜ふつうの店" if west else "｜PREMIUM BUFFET"), marks={**{x: "▲" for x in words(r[m:])}, **{x: "●" for x in words(r[k:m])}})
    return t


def gratefuls(tmp):
    """印は文字ではなく図形。塗りつぶしの丸は使っているもの、白い丸は抜いてもらえるもの（何を抜くかは、表の右に書いてある）。"""
    p = link("gratefuls", tmp, ("https://gratefuls.co.jp/menu.php", r"allergy_\d{6}\.pdf"))
    t = Table()
    with pdfplumber.open(p) as d:
        pg = d.pages[0]
        tb = pg.find_tables()[0]
        body = tb.extract()
        cur = heads(body[0])
        dots = [c for c in pg.curves + pg.rects if 5 < c["x1"] - c["x0"] < 14 and abs((c["x1"] - c["x0"]) - (c["bottom"] - c["top"])) < 1]
        n, words = 0, [w for w in pg.extract_words() if w["x0"] > tb.bbox[2]]
        for r, box in zip(body[1:], tb.rows[1:]):
            marks, (y0, y1) = {}, (box.bbox[1], box.bbox[3])
            for i, al in cur.items():
                x0, _, x1, _ = box.cells[i]
                hit = [c for c in dots if x0 < (c["x0"] + c["x1"]) / 2 < x1 and y0 < (c["top"] + c["bottom"]) / 2 < y1]
                if hit:
                    n, marks[al] = n + len(hit), "●" if any(c["fill"] and c["non_stroking_color"] not in ((0, 0, 0, 0), (1, 1, 1), (1,), 1) for c in hit) and not any(c["stroke"] and not c["fill"] for c in hit) else "○"
            off = "・".join(w["text"] for w in words if y0 < (w["top"] + w["bottom"]) / 2 < y1)
            t.add(cur, name=clean_name(r[0]), cat="", memo=f"{off}は抜ける" if off and "○" in marks.values() else "", marks=marks)
        if n < len(body) or n != len([c for c in dots if tb.bbox[0] < c["x0"] < tb.bbox[2] and tb.rows[1].bbox[1] < c["top"] < tb.bbox[3]]):
            raise ValueError("印の丸の数が合いません")
    m = re.search(r"allergy_(\d\d)(\d\d)(\d\d)", find_link("https://gratefuls.co.jp/menu.php", r"allergy_\d{6}\.pdf"))
    t.updated = f"20{m[1]}-{m[2]}-{m[3]}"
    return t


def pisola(tmp):
    """番号の付いた行が料理。1ページ目のキッズの欄だけは、番号のない行に、その料理の中身（パスタ・ベーコンなど）が分けて書かれている。"""
    p = link("pisola", tmp, ("https://pisola.jp/allergy", r"allergy_list\.pdf"))
    t = Table()
    t.updated = newest(pdf_text(p, 1, 99), YMD)
    for pn, top, cur, r in tables(p, 20):
        nm = clean_name(r[1])
        if nm and (clean_name(r[0]) or pn > 1):
            t.add(cur, name=nm, cat=clean_name(top[1]), marks=marks_of(cur, r))
    return t


def ootoya(tmp):
    """大戸屋。店ごとのページに、料理ごとの品目が絵（alt に品目名）で並んでいる。静岡県の3店をまとめ、どこか1店でも使っていれば使っているとみなす。"""
    t, by = Table(), {}
    for shop, no in (("静岡清水店", 27355), ("ウェルディ長泉店", 27457), ("サントムーン柿田川店", 28811)):
        s = soup(get(f"https://www.ootoya.com/menu_list/info/allergy/{no}"))
        if shop[:2] not in s.get_text() or "28品目" not in s.get_text():
            raise ValueError(f"{shop} のページではありません")
        tabs = [b.get_text(strip=True) for b in s.select(".c-tab-01 .c-form-button-01__normal")]
        if len(tabs) != len(s.find_all("table")):
            raise ValueError(f"表と見出しの数が合いません: {tabs}")
        for cat, tb in zip(tabs, s.find_all("table")):
            for tr in tb.find_all("tr"):
                td = tr.find("td")
                if not td:
                    continue
                al = {allergen(i["alt"]) for i in td.find_all("img")}
                if None in al:
                    raise ValueError(f"知らない品目です: {[i['alt'] for i in td.find_all('img')]}")
                k = (clean_name(tr.find("th").get_text(" ", strip=True)), cat)
                by.setdefault(k, {})[shop] = al
    for (n, c), v in by.items():
        t.add(ALL28, name=n, cat=c, marks={a: "●" for x in v.values() for a in x})
    return t


def sunosuke(tmp):
    """沼津すし之助。寿司は「品目ごとに、使っているネタ」、そのほかは「料理ごとに、使っている品目」で書かれている。どこにも名前のないネタは、表からは分からないので載せない。"""
    s = soup(get("https://www.sushi-no-suke.com/allergy/"))
    t, by = Table(), {}
    t.updated = newest(s.get_text(" "), r"更新日\s*[:：]\s*(\d{4})-(\d\d)-(\d\d)")
    neta, side = s.find_all("table")[:2]
    items = lambda c: [x for y in c.get_text("\n", strip=True).split("\n") if (x := clean_name(y).lstrip("・").strip())]
    cov = {"えび", "かに", "小麦", "卵", "乳", "落花生", "大豆", "くるみ", "ゼラチン", "あわび", "いか", "いくら", "ごま", "さけ", "さば", "りんご"}      # 1つ目の表の見出しと「その他」の品目
    for tr in neta.find_all("tr")[1:]:
        th, td = tr.find_all(["th", "td"])[:2]
        a = re.sub(r"\(.*", "", clean_name(th.get_text(" ", strip=True))).strip()
        if a == "その他":
            if {allergen(x) for x in items(td)} != {"あわび", "いか", "いくら", "ごま", "さけ", "さば", "りんご"}:
                raise ValueError("「その他」の品目が変わりました")
            continue
        if allergen(a) not in cov:
            raise ValueError(f"知らない品目です: {a}")
        for n in items(td):
            if n in ("–", "-", "ー"):
                continue
            more = re.search(r"\((.+?)も含む\)", n)
            n = re.sub(r"\s*\((.+?も含む|トッピング部分)\)", "", n)
            by.setdefault(("寿司", n), set()).update({allergen(a), *(listed(more[1]) if more else ())})
    for tr in side.find_all("tr")[1:]:
        th, td = tr.find_all(["th", "td"])[:2]
        n, x = clean_name(th.get_text(" ", strip=True)), nfkc(td.get_text("\n", strip=True))
        found = {b for w in ("小麦", "卵", "乳成分", "大豆", "鶏肉", "えび", "いか", "さば", "りんご", "リンゴ") if w in x for b in [allergen(w)]}
        if n == "アイス各種":                               # 「ゆずシャーベットはアレルギー品目含まず」とある
            if "ゆずシャーベットはアレルギー品目含まず" not in x or "【バニラ・抹茶・チョコアイス】" not in x:
                raise ValueError("アイスの書き方が変わりました")
            n = "アイス(バニラ・抹茶・チョコ)"
            by[("一品", "ゆずシャーベット")] = set()
        by[("一品", n + {"アジフライ": "(タルタル・中濃ソース込み)", "野菜サラダ": "(ドレッシング・マヨネーズ込み)"}.get(n, ""))] = found
    for (c, n), al in by.items():
        t.add([a for a in CANON if a in cov], name=n, cat=c, marks={a: "●" for a in al if a in cov})
    return t


def yakitateya(tmp):
    """焼きたて屋。メニューのページに、使っている品目が言葉で書かれている。対象の品目数は書かれていないので、名前の出てくる品目だけを「載っている」とする。"""
    s, rows = soup(get("https://www.yakitateya.com/food")), []
    for x in s.select(".p-foodlist__item"):
        al = x.select_one(".p-foodlist__allergen")
        al.select_one(".p-foodlist__label").extract()
        rows.append((clean_name(x.select_one(".p-foodlist__name").get_text(" ", strip=True)), clean_name(x.find_previous("h2").get_text(" ", strip=True)), listed(al.get_text(" ", strip=True))))
    t, cov = Table(), [a for a in CANON if any(a in al for _, _, al in rows)]
    for n, c, al in rows:
        t.add(cov, name=n if c == "お好み焼" else f"{c} {n}", cat=c, marks={a: "●" for a in al})
    return t


def ishimatsu(tmp):
    """石松餃子。3種類の餃子の品目が言葉で書かれている（29品目が対象）。餃子の皮は、そばと同じ施設で作っている。"""
    s, t = soup(get("https://1402.jp/menu.html")), Table()
    if "計29品目を対象" not in clean_name(s.get_text(" ")):
        raise ValueError("対象の品目の書き方が変わりました")
    for x in s.select("div.item"):
        dd = x.find("dd")
        first = nfkc(dd.get_text("\n", strip=True)).split("※")
        t.add(ALL29, name=clean_name(x.find("h3").get_text(" ", strip=True)), cat="", marks={**({"そば": "▲"} if "そばと同じ施設" in "".join(first[1:]) else {}), **{a: "●" for a in listed(first[0])}})
    return t


SHAT = {"cake-cut": "小物ケーキ", "cake-dec": "デコレーションケーキ", "cake-mei": "デコレーションケーキ", "chld-puf": "シュークリーム", "chld-rol": "ロールケーキ", "chld-cup": "プリン・カップスイーツ", "chld-jpn": "和スイーツ", "wst-fncr": "焼き菓子", "wst-buse": "焼き菓子", "wst-baum": "焼き菓子",
        "wst-rusk": "焼き菓子", "wst-jele": "ゼリー", "wst-othr": "焼き菓子", "bake-pie": "焼きたて菓子", "ice-bar": "アイス", "ice-corn": "アイス", "ice-cup": "アイス", "ice-mona": "アイス", "ice-othr": "アイス", "ice-cake": "アイスケーキ", "chc-swt": "チョコレート", "chc-othr": "チョコレート",
        "jpn-moch": "和菓子", "jpn-manj": "和菓子", "jpn-mona": "和菓子", "jpn-cup": "和菓子", "jpn-dora": "和菓子", "jpn-rice": "米菓", "jpn-rw": "和菓子", "jpn-othr": "和菓子", "pan-bred": "パン", "pan-othr": "パン", "D-pizza": "冷凍ピザ", "D-curry": "カレー", "frz-lcrb": "糖質カット", "frz-othr": "冷凍食品",
        "drk-smth": "飲みもの", "drk-ygrt": "ヨーグルト", "drk-juc": "飲みもの"}


def chateraise(tmp):
    """シャトレーゼ。商品ごとのページの「アレルギー表示（特定原材料等）」を読む。詰め合わせ・お酒と、別ブランドの YATSUDOKI は載せない。
    ページの数が多いので、update.py では週に1回だけ読む。"""
    top, t, items = "https://www.chateraise.co.jp", Table(), {}
    low = set(re.findall(r'href="/ec/g/g(\w+)/"', get(top + "/ec/r/rnallergy/").decode("utf-8").split("block-goods-list", 1)[-1]))
    for c, cat in SHAT.items():
        page = 1
        while True:
            h = soup(get(f"{top}/ec/c/c{c}{'' if page == 1 else f'_p{page}'}/"))
            box = h.select_one(".block-goods-list, .block-category-list--goods") or h
            for a in box.select("a.js-enhanced-ecommerce-goods-name[href*='/ec/g/g']"):
                items.setdefault(re.search(r"/ec/g/g(\w+)/", a["href"]).group(1), cat)
            page += 1
            time.sleep(.3)
            if not h.find("a", href=re.compile(rf"/ec/c/c{re.escape(c)}_p{page}/")):
                break
    for no, cat in items.items():
        h = soup(get(f"{top}/ec/g/g{no}/"))
        dt = next((x for x in h.select("dl.block-goods-item-info--spec dt") if x.get_text(strip=True).startswith("アレルギー表示")), None)
        name = h.select_one("h1")
        time.sleep(.3)
        if not dt or not name:                           # スプーンなど、表示のない商品
            continue
        s = dt.find_next("dd").get_text(" ", strip=True)
        t.add(ALL28, name=clean_name(name.get_text(" ", strip=True)), cat=cat + ("｜アレルギー対応" if no in low else ""), marks={a: "●" for a in listed(s)})
    return t


KEBAB = {"68ee527b8880a": "鶏肉", "65e5a8fc2c425": "卵", "65e5a8fe88b83": "りんご", "65e5a8d9158fa": "小麦", "65e5a95a0ddf0": "大豆", "65e5a8fd5b611": "ごま", "65e5a8fcc45e8": "牛肉", "65e5ac8d71ee4": "乳", "65e5acd21aff6": "落花生", "65e5adb6afce0": "オレンジ"}


def megakebab(tmp):
    """メガケバブ。料理ごとに、品目の絵が並んでいる。絵のファイル名と品目の対応は、目で見て決めた。知らない絵があれば止める。"""
    s, t = soup(get("https://megakebab.com/menu")), Table()
    for tb in s.find_all("table"):
        cat = ""
        for tr in tb.find_all("tr"):
            c = tr.find_all(["th", "td"])
            pic = [re.search(r"/img(\w+)\.", i["src"]).group(1) for x in c[1:] for i in x.find_all("img")]
            nm = clean_name(c[0].get_text(" ", strip=True)) if c else ""
            if not pic:
                cat = nm if nm and nm != "使用素材" and len([x for x in c if x.get_text(strip=True)]) == 1 else cat
                continue
            if set(pic) - set(KEBAB):
                raise ValueError(f"知らない絵です: {set(pic) - set(KEBAB)}")
            t.add([a for a in CANON if a in KEBAB.values()], name=re.sub(r"\s+[A-Z][A-Za-z /]+$", "", nm), cat=cat, marks={KEBAB[x]: "●" for x in pic})
    return t


ALL = {
    "hottomotto": hottomotto, "starbucks": starbucks, "tullys": tullys, "doutor": doutor("doutor_coffee_shop"), "excelsior": doutor("excelsior_caffe"), "doutorkitchen": doutor("doutor_kitchen"), "dominos": dominos,
    "stmarc": sheet("stmarc", MAP28 + "alle_cafe.pdf", 0, n=8, other=9, full=ALL_M), "kamakura": sheet("kamakura", MAP28 + "alle_kamakura.pdf", 0, n=8, other=9, full=ALL_M), "olive": olive,
    "ueshima": sheet("ueshima", ("https://www.ueshima-coffee-ten.jp/menu/", r"calorie_allergen_ueshima\d+\.pdf"), 0, date=(YMD, SLASH)),
    "pronto": sheet("pronto", [("https://www.pronto.co.jp/commitment.html", rf"/pdf/\d+_{x}\.pdf") for x in ("cafe-food", "cafe-pasta", "bar-food", "cafe-drink")], 0, "page", skip="^Salmon"),
    "subway": sheet("subway", "https://subway.co.jp/documents/pdf/allergy.pdf", 0, "top", under=1, sub=None),
    # ラーメン・そば
    "yamaokaya": sheet("yamaokaya", "https://www.yamaokaya.com/data/allergies.pdf", 0, "page", n=16),
    "denmaru": sheet("denmaru", "https://images.zensho.co.jp/materials/gmfoods/allergen/allergen.pdf", 2, 0),
    "kagetsu": sheet("kagetsu", ("https://www.kagetsu.co.jp/menu/allergen/", r"/\d{6}_allergen\.pdf"), 0, skip="^テイクアウト (サイド|トッピング)"),
    "tadokoro": sheet("tadokoro", "https://misoya.net/allergy.pdf", 0, n=8, sec=r"^【"),
    "sugakiya": sheet("sugakiya", "https://sugakico.co.jp/pdf/information/sugakiya_allergen.pdf", 0, "page", pages=[1, 6], prep=lambda n, c, m: (n, c, m) if set("".join(m.values())) <= set("●□") else None),
    "rairaitei": rairaitei, "ichiran": ichiran, "ippudo": sheet("ippudo", ippudo_url, 0, "page", pages=[1]), "ramenexpress": sheet("ramenexpress", ippudo_url, 0, "page", pages=[4]),
    "ajisen": sheet("ajisen", "https://www.aji1000.co.jp/assets/media/allergy-list.pdf", 1),
    "yudetaro": yudetaro, "yudetaro1": YUDE,
    "yokozuna": joined(sheet("yokozuna", "https://www.4527.com/menu/allergy.pdf", 1, 0, under=2, mon=r"(\d{4})年(\d{1,2})月現在", prep=lambda n, c, m: (n, "トッピング" if c in ("ト", "ッピ", "ン", "グ") else c, m)), ("ぴり辛餃子", "黒豚餃子")),
    "makotoya": sheet("makotoya", "https://www.makotofood.co.jp/img/allergen2015.pdf", 1, 0, pages=[1], skip="^メニュー名$"),
    "ogiso": sheet("ogiso", "https://www.ogiso-seifunjo.com/assets/pdf/allergen.pdf", 1, 0, n=8, other=11),
    # 中華・お好み焼き・ステーキなど
    "osakaohsho": sheet("osakaohsho", "https://www.osaka-ohsho.com/menu/pdf/allergen.pdf", 1, 0, stack=3, skip="^※", cover=ALL_M, date=(r"(\d{4})年(\d{1,2})月(\d{1,2})日現在",)),
    "dohtonbori": sheet("dohtonbori", "https://www.dohtonbori.com/calorie_allergen.pdf", 1, 0, n=8),
    "okonomihonpo": sheet("okonomihonpo", "https://www.okonomiyaki-honpo.jp/allergy/okonomiyaki-honpo-allergy.pdf", 1, 0, n=8, date=(SLASH,)),
    **{c: kept(c) for c in ("king", "yuzuan", "marugen", "yakikaru", "pizzala", "pizzahut")},      # 日本の中からしか見られないサイトの表（scripts で読んで tools/copied に置いてある）
    "stamina": stamina, "gratefuls": gratefuls, "pisola": pisola, "ootoya": ootoya, "sunosuke": sunosuke, "yakitateya": yakitateya, "ishimatsu": ishimatsu, "megakebab": megakebab, "chateraise": chateraise,
    "nogami": sheet("nogami", ("https://nogaminopan.com/faq/qa_allergie/", r"アレルギー物質一覧表"), 2, 0),
    "uoman": monteroza("846", "横濱魚萬"), "bungo": monteroza("872", "豊後高田どり酒場"), "bariyasu": monteroza("874-2", "白木屋×バリヤス酒場"), "kabaya": monteroza("865", "かば屋"),
    "ohsho": copied("ohsho", "https://www.ohsho.co.jp/menu/allergy/", lambda h: [hashlib.sha1(get("https://www.ohsho.co.jp/menu/allergy/img/allergy.jpg")).hexdigest()]),
    "kandon": copied("kandon", "https://kandon.jp/allergies/", lambda h: [hashlib.sha1(get(urllib.parse.quote(html.unescape(re.search(r'https://kandon\.jp/wp-content/uploads/[^"]+?アレルギー表[^"]+?\.jpg', h).group(0)), safe=":/%"))).hexdigest()]),
    "torisho": copied("torisho", "https://nis-torisho.com/", lambda h: [hashlib.sha1(get("https://nis-torisho.com/img/menu/allergic_items.jpg")).hexdigest()]),
    "pearl": copied("pearl", "http://www.pearllady.jp/menu_crepe.html", lambda h: [hashlib.sha1(get("http://www.pearllady.jp/" + re.search(r"pdf/pl_allergens_crepe_\w+\.pdf", h).group(0))).hexdigest()]),
    "longhu": sheet("longhu", "https://www.longhu-dining.jp/menu/pdf/longhu_foodinfo.pdf", 2, 0),
    "yurakuya": sheet("yurakuya", "https://www.yurakuya.jp/menu/pdf/yurakuya_foodinfo.pdf", 2, 0),
    "pepper": sheet("pepper", "https://pepperlunch.com/jp/allergysheet.pdf", 0, "page", pages=[1, 2], date=(YMD, SLASH)),
    "sutadon": sheet("sutadon", ("https://sutadonya.com/menu/", r"allergen\d*\.pdf"), 1, 0),
    "gkshokudo": lambda tmp: colo(pdf(tmp, "gkshokudo", "https://gyukakuyakinikushokudou.ne.jp/pdf/allergen.pdf"), r"確認日\s*:\s*" + SLASH),
    "gogocurry": sheet("gogocurry", ("https://www.gogocurry.com/pages/menu", r"cdn\.shopify\.com.*20\d\d.*\.pdf"), 0, date=(SLASH,)),
    "pomu": sheet("pomu", [("https://www.pomunoki.com/AllergyInformation.html", r"G-Menu_AllergyInfo_\d+v?\d*\.pdf"), ("https://www.pomunoki.com/AllergyInformation.html", r"limited-Menu_AllergyInfo_\w+\.pdf")], 3, 0, date=(r"(\d{4})年(\d{2})月(\d{2})日",)),
    "vansan": sheet("vansan", ("https://vansan-ltd.jp/menu/", r"_allergy\.pdf"), 1),
    "hannosuke": sheet("hannosuke", ("https://oishes.com/allergy/", r"allergy_table_bfm\.pdf"), 0),
    "ginsara": ginsara,
    "uogashi": sheet("uogashi", ("https://www.uogashizushi.co.jp/takuhai/", r"/uploads/\d{4}/\d\d/[0-9a-f]{32}\.pdf"), 1),
    # 甘いもの・軽食
    "gindaco": sheet("gindaco", lambda: raw("https://www.gindaco.com/menu/", r"https://files\.microcms-assets\.io/[^\"\\\s]*?\.pdf"), 1, 0, prep=gindaco_name),
    "takohai": sheet("takohai", ("https://tako-hai.jp/allergy", r"\.pdf アレルギー"), 1, 0, twice=True),
    "karin": sheet("karin", "https://k-karin.jp/wp/wp-content/uploads/allergy.pdf", 1, 0),
    "beardpapa": sheet("beardpapa", beardpapa_url, 0, date=(SLASH,)),
    "gongcha": sheet("gongcha", "https://www.gongcha.co.jp/wp-content/themes/gongcha/pdf/gongcha_Allergy_Energy_and_Caffeine.pdf", 1, 0, date=(YMD, SLASH)),
    "afternoontea": sheet("afternoontea", [lambda x=x: link_now("https://www.afternoon-tea.net/tearoom/menu/allergy-info/", x) for x in ("standard", "seasonal")], 1, 2, date=(SLASH,)),
    "bagel": sheet("bagel", "https://bagelbagel.jp/products/bbweb_calorie_allergen.pdf", 1, 0, prep=bagel_note),
    "konas": sheet("konas", ("https://www.konas-coffee.com/allergy/", r"Kona%27s|Kona's"), 0),
    "vdf": sheet("vdf", [("https://www.viedefrance.co.jp/menus/", rf"VDF_cal_{x}") for x in ("bread", "sandwich")], 2, "page", n=8, other=11),
    "coffeekan": coffeekan, "goemon": goemon, "kairikiya": kairikiya, "shoan": shoan, "wendys": wendys,
    "domdom": listpdf("domdom", "https://domdomhamburger.com/images/menu/menu_calorie.pdf", (15, 200), (268, 595), after="表示義務", skip="^品名|一覧表"),
    "gabuchiki": listpdf("gabuchiki", "https://gabuchiki.com/pdf/allergy_list_restaurant.pdf", (25, 190), (190, 595), after=r"作成", pages=[1], cov=CANON, date=(r"(\d{4})\.(\d{1,2})\.(\d{1,2})作成",)),
    "floresta": listpdf("floresta", "https://www.floresta-doughnuts.jp/menu/nutrition.pdf", (45, 170), (430, 595), y0=262),
    "dipper": dipper,
    "burgerking": burgerking,
    "machida": machida, "kisoji": kisoji, "pietro": pietro, "vorno": vorno, "happyvalley": happyvalley, "bricco": bricco,
    "bannai": sheet("bannai", lambda: hunt("https://ban-nai.com/", r"[^\"'\s]*/wp-content/uploads/[^\"'\s]*?アレルギー[^\"'\s]*?\.pdf"), 1, 0, n=15, skip="^0$"),
    "hamayu": sheet("hamayu", ("https://www.hamayuu.co.jp/menu/", r"Hallergy\.pdf"), 1, 0, n=8),
    "sojibo": sheet("sojibo", ("https://gourmet-kineya.co.jp/brands/menu/8", r"sojibo_.*\.pdf"), 1, 0, n=8),
    "karayama": sheet("karayama", ("https://www.arclandservice.co.jp/karayama/menu/", r"karayama.*allergy\.pdf"), 1, 0, date=(SLASH,)),
    "karayoshi": skylark("から好し", "010221"),
    "mingei": htmltable("https://www.ajino-mingei.co.jp/menu/allergic/", (YMD + "更新",)), "nihonichi": htmltable("https://www.nihonichi.jp/products/allergy/"), "torina": htmltable("https://tripro.co.jp/allergy/", (SLASH + "更新",)),
    "kushikatsu": kushikatsu,
    "karubitaisho": karubitaisho, "ichikakuya": ichikakuya, "shijan": kineya_text("shijan", 34, r"/pdf/shijan\w+ "), "kanoya": kineya_text("kanoya", 15, r"/pdf/kanoya\w+ "),
    "chanpon": copied("chanpon", *CHANPON), "tenkaippin": copied("tenkaippin", *TENKAIPPIN), "kineya": copied("kineya", *KINEYA), "oraga": copied("oraga", *ORAGA),
    "nanas": nanas, "tengu": tengu, "kamadoya": kamadoya, "manneken": manneken,
    "shirokuc": shiroku_at("shirokuc", "ohitsu_allergyC", {"白だし"}, "4"), "shirokud": shiroku_at("shirokud", "ohitsu_allergyD", {"白だし"}, "4"), "tempra": shiroku_at("tempra", "tempra_allergy", set(), "2"),
    "ishigamaya": sheet("ishigamaya", "https://www.kichiri.co.jp/allergen/e-ishigama.pdf", 0, n=9),
    "heartbread": heartbread,
    "sakura": lambda tmp: colo(pdf(tmp, "sakura", link_for("https://www.tonkatsu-sakura.jp/location/", "イオンモール浜松志都呂", r"allergen\.pdf")), r"確認日\s*:\s*" + SLASH),
    "ajisakura": lambda tmp: colo(pdf(tmp, "ajisakura", link_for("https://www.tonkatsu-sakura.jp/location/", "イオンモール浜松市野", r"allergen\.pdf")), r"確認日\s*:\s*" + SLASH),
}
