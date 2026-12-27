"""お店のサイトに、料理ごとに書かれている品目を読む（wide_sources.py の続き。Table の形も同じ）。

表ではなく「アレルギー：小麦・卵」のような文で書かれているものが多い。サイトの人が見えなくした部分（HTML のコメント）は使わない。
"""
import csv
import hashlib
import io
import json
import re
import time
import urllib.parse

import pdfplumber
from bs4 import Comment

import wide_sources as W
from common import ALIAS, CANON, Table, allergen, clean_name, get, nfkc
from extra_sources import ALL28, copied, kept, listed
from more_sources import pdf
from sources import soup
from wide_sources import ALL29, ALL_M, MAP28, YMD, by_pref, link, newest, sheet

ALIAS.update({"ながいも": "やまいも", "長いも": "やまいも", "牛": "牛肉", "豚": "豚肉", "鶏": "鶏肉"})
EIGHT_ = ["卵", "乳", "小麦", "落花生", "そば", "えび", "かに", "くるみ"]
SAYS = re.compile(r"アレルギー\s*[:：/／]")


def page(url, tries=6):
    """ページの、見えている部分だけ。小さなお店のサイトは、ときどき接続が切れるので、何度か試す。"""
    s = soup(get(url, tries=tries))
    for c in s.find_all(string=lambda x: isinstance(x, Comment)):
        c.extract()
    return s


def words(text):
    """「※アレルギー：ウニ餡：卵・小麦」→ 品目の集まり。「スタッフにお尋ねください」のように品目が書かれていなければ None。"""
    s = SAYS.split(nfkc(text), maxsplit=1)[-1].split("※")[0].strip()
    if re.search(r"[^・、/(]+\([^()]*[・、][^()]*\)", s):            # 「ネギトロ(小麦・いくら)/サーモン(小麦・さけ)」のように、味ごとに書かれているとき
        s = "・".join(re.findall(r"\(([^()]*)\)", s))
    if re.search("スタッフ|店員|確認|尋ね", s):
        return None
    return listed(re.sub(r"^[^:・、]{1,8}:", "", s).strip(" 。"))


def flat(x):
    return clean_name(x.get_text(" ", strip=True)) if x else ""


# ---------------------------------------------------------------- 熱海・御殿場のお店
def osakana(url, note=None):
    """熱海おさかな食堂の6店（同じ会社の店）。作りは店ごとに少しちがうが、どれも料理の名前のすぐあとに「アレルギー：…」とある。同じ名前の料理が2回出てくるときは合わせる。"""
    dish = lambda e: e.name == "dt" or bool({"title_menu", "submenu_text"} & set(e.get("class") or []))
    head = lambda e: e.name in ("h2", "h3", "h4") and not dish(e) and (flat(e) or any(i.get("alt") for i in e.find_all("img")))
    title = lambda e: (flat(e) or " ".join(i.get("alt", "") for i in e.find_all("img"))) if e else ""

    def f(tmp):
        s, t, rows = page(url), Table(), {}
        if note and note not in nfkc(s.get_text()):
            raise ValueError("対象の品目の書き方が変わりました")
        for x in s.find_all(string=SAYS):
            own = x.find_parent(class_="submenu_text")
            q = own or x.find_previous(dish)
            sec, big = title(x.find_previous(head)), title(x.find_previous(lambda e: e.name == "h2" and head(e)))
            if not q or re.search("drink|ドリンク|飲み物|サワー|酒|焼酎|ビール|ハイボール|ワイン|ホッピー", sec, re.I):
                continue
            name = clean_name(next(z for z in q.stripped_strings)) if own else flat(q)
            dt = q.find_parent("dl").find("dt") if "submenu_text" in (q.get("class") or []) else None
            if dt and re.search("串", flat(dt)):
                name = f"{flat(dt).split('(')[0]} {name}"
            sec = "トッピング" if dt and flat(dt).startswith("トッピ") else sec + ("・朝" if "朝" in big and "朝" not in sec else "")
            if "singleitem" in (q.parent.get("class") or []):        # 「釜飯単品」は、すぐ上の料理の単品
                name = f"{flat(q.find_previous('dt'))}({name})"
            name = ("持ち帰り " if "テイクアウト" in big else "") + re.sub(r"\s*アレルギー.*$", "", name)
            al, box = words(x), x.find_parent(["dd", "li", "p", "dt", "div"])
            if al is None or not name:                                # 日によって魚が変わる刺身など
                continue
            c, m = rows.setdefault(name, [sec, {}])
            m.update({a: "●" for a in al})
            if "混ざる漁法" in nfkc(box.parent.get_text()) and "しらす" in nfkc(name).replace("シラス", "しらす"):      # しらすに、えび・かに・いかの子が混ざる
                for a in ("えび", "かに", "いか"):
                    m.setdefault(a, "▲")
            if "丼ぶりのアレルギーは" in nfkc(box.parent.get_text()) and "セット" in name:      # 選ぶ丼の分は書かれていない
                for a in ALL28:
                    m.setdefault(a, "不明")
        raw = re.compile(r"丼|どんぶり|刺身|お造り|刺盛り|コブ絞め|カルパッチョ")
        for n, (c, m) in rows.items():                     # 席でかけるしょうゆの分が入っているかは、書かれていない
            t.add(ALL28, name=n, cat=c + ("・生もの" if raw.search(n) and "小麦" not in m else ""), marks=m)
        return t
    return f


def atamipurin(tmp):
    s, t = page("https://www.atami-purin.com/"), Table()
    for li in s.find_all("li"):
        x, h = li.find(string=SAYS), li.find("h3")
        if x and h:
            t.add(ALL28, name=re.sub(r"\(ふろ\)", "", clean_name(" ".join(z for z in h.stripped_strings))), cat="プリン", marks={a: "●" for a in words(x)})
    return t


def atamiyogurt(tmp):
    s, t = page("https://www.atami-yogurt.com/menu/"), Table()
    for d in s.select(".item"):
        x = d.find(string=SAYS)
        if x:
            a, b = flat(d.select_one(".text01")), flat(d.select_one(".text02"))
            t.add(ALL28, name=f"{a} {b}".strip(), cat="ヨーグルト", marks={w: "●" for w in words(x)})
    return t


# ---------------------------------------------------------------- 県内に多いお店
def chikuya(tmp):
    """知久屋。商品ごとのページの「特定原材料等」。80ページほどあるので、update.py では週に1回だけ読む。"""
    s, t, todo = page("https://www.chikuya.co.jp/menu/"), Table(), {}
    for a in s.select("a[href*='/menu/']"):
        if a.find("p") and (h := a.find_previous(class_="menu_term_title")):
            todo.setdefault(a["href"], (flat(a), flat(h)))
    for u, (n, c) in todo.items():
        ul = page(u).select_one("ul.allergies-list")
        time.sleep(.6)
        if ul is None:
            raise ValueError(f"「特定原材料等」がありません: {n}")
        al = [flat(li) for li in ul.find_all("li") if flat(li)]
        marks = {a: "●" for x in al for a in listed(re.sub(r"[(（]魚介類[)）]", "", x))}
        # 欄が空の商品がある（肉じゃがなど）。「使っていない」のか書かれていないだけなのか分からないので、不明にする
        t.add(ALL28, name=re.sub(r"^＜.*?＞", "", n), cat=c, marks=marks if al else {a: "不明" for a in ALL28})
    return t


def waratako(tmp):
    """笑たこ。「本品に含まれるアレルギー物質」が、どれも特定原材料の中から書かれている。"""
    s, t = page("https://waratako.com/menu/"), Table()
    for x in s.find_all("dt", string=re.compile("本品に含まれるアレルギー物質")):
        name = x.find_parent("dl").find_parent("dl").find("dt")
        t.add(["小麦", "卵", "乳"], name=flat(name), cat="たこ焼き", marks={a: "●" for a in listed(flat(x.find_next("dd")))})
    return t


HAMA = "https://docs.google.com/spreadsheets/d/1xOHQPCM3N_nKJIv8r2xY1Leb0t3VrCPrFrf59U9yBcw/export?format=csv&gid="


def hamataro(shops):
    """浜松餃子の浜太郎。公式のページから、店ごとの表（Google スプレッドシート）が公開されている。"""
    def f(tmp):
        gids = dict(re.findall(r'gid=(\d+)#gid=\d+"[^>]*>\s*([^<]+)', get("https://www.hamatarou.jp/foodallergy/").decode("utf-8", "ignore")))
        t, seen = Table(), 0
        for gid, title in gids.items():
            if not re.search(shops, title) or "コース" in title:
                continue
            rows, cat, seen = list(csv.reader(io.StringIO(get(HAMA + gid).decode("utf-8")))), "", seen + 1
            i = next(i for i, r in enumerate(rows) if "商品名" in r)
            cols = {j: W.allergen(c) or W.IGNORED.get(c) for j, c in enumerate(rows[i]) if j > 1 and c.strip()}
            if None in cols.values() or len([a for a in cols.values() if a in CANON]) != 27:
                raise ValueError(f"見出しが変わりました: {rows[i]}")
            for r in rows[i + 1:]:
                cat = clean_name(r[0]) or cat
                if (n := clean_name(r[1])) and not n.startswith("※"):
                    t.add([a for a in CANON if a in cols.values()], name=n, cat=cat, marks={a: W.sym(r[j]) for j, a in cols.items() if j < len(r) and W.sym(r[j])})
        if not seen:
            raise ValueError("表へのリンクが見つかりません")
        return t
    return f


# ---------------------------------------------------------------- 1〜3店のお店
KAMA = ["卵", "乳", "小麦", "そば", "落花生", "えび", "かに", "あわび", "いか", "いくら", "オレンジ", "キウイフルーツ", "牛肉", "くるみ", "さけ", "さば", "大豆", "鶏肉", "豚肉", "まつたけ", "もも", "やまいも", "りんご", "ゼラチン", "バナナ", "カシューナッツ", "ごま"]


def kamafuku(tmp):
    """釜福。見出しが絵なので、列の並びは目で見て決めた。絵が変わったら止める。"""
    p, t, cat = pdf(tmp, "kamafuku", "https://www.kamafuku.com/wp-content/themes/gumi/img/kamafuku.allergy_info.pdf"), Table(), ""
    with pdfplumber.open(p) as d:
        pg = d.pages[0]
        rows = pg.extract_tables()[0]
        top = sorted((i for i in pg.images if i["top"] < 95), key=lambda i: i["x0"])
        key = hashlib.sha1(b"".join(i["stream"].get_rawdata() for i in top)).hexdigest()
        if key != "c0e611c3261c30702d5fed213e0a4d589971d77a" or any(len(r) != 31 for r in rows):
            raise ValueError(f"見出しが変わりました: {key}")
        for r in rows[1:]:
            n = clean_name(r[2])
            if n:
                no = clean_name(r[1])
                t.add([a for a in KAMA if a in CANON], name=n, cat=no, marks={a: W.sym(c) for a, c in zip(KAMA, r[4:]) if W.sym(c) and a in CANON})
    return t


def lapoppo(tmp):
    s, t = page("https://lapoppo.com/allergy/"), Table()
    for tr in s.find_all("tr"):
        c = [flat(x) for x in tr.find_all(["th", "td"])]
        if len(c) == 2 and c[0] not in ("", "商品名"):
            t.add(ALL28, name=c[0], cat="", marks={a: "●" for a in listed(c[1].replace("－", "ー"))})
    return t


def sanmarco(tmp):
    """カレーハウス サンマルコ。料理ごとのページの「特定原材料等28品目」。よその店だけの料理は載せない。"""
    top, t, seen = "https://sanmarco.tonkatu-kyk.co.jp/menu/", Table(), set()
    for kind in ("", "?type=takeout"):
        for a in page(top + kind).find_all("a", href=True):
            u, h = urllib.parse.urljoin(top, a["href"]), a.find_previous("h3")
            if "詳細" not in a.get_text() or u in seen or "店舗限定" in flat(h):
                continue
            seen.add(u)
            s = page(u)
            time.sleep(1)
            dt, h1 = s.find("dt", string=re.compile("特定原材料等28品目")), s.find(["h1", "h2"], string=lambda x: x and nfkc(x).strip() not in ("メニュー", ""))
            only = re.search(r"【販売店舗】(.{0,60})|販売店舗\s*[:：](.{0,60})", nfkc(s.get_text(" ")))
            if not dt or only and "全店" not in only.group(0) and "浜松" not in only.group(0):
                continue
            box = a
            while len(flat(box)) < 8 or flat(box) == "詳細を見る":
                box = box.parent
            n = re.sub(r"\s*詳細を見る.*$", "", flat(box))
            t.add(ALL28, name=re.sub(r"^【店舗限定】", "", n), cat=flat(h), marks={x: "●" for x in listed(flat(dt.find_next("dd")))})
    return t


def cozy(tmp):
    """銀座コージーコーナー。商品ごとのページの「アレルゲン情報」。○=使用 △=製造施設で使用（9品目だけ）。別添の飾りにだけ入っている品目は◇にする。
    100ページほどあるので、update.py では週に1回だけ読む。"""
    top, t, items = "https://www.cozycorner.co.jp", Table(), {}
    first = page(top + "/product/")
    cats = {}
    for a in first.select("a[href]"):
        m = re.search(r"/product/(\w+)/$", a["href"])
        if m and "限定店舗" not in a.get_text():
            cats.setdefault(m.group(1), flat(a))
    for c, name in cats.items():
        for a in page(f"{top}/product/{c}/").select("a[href]"):
            m = re.search(r"/product/(\w+)/(\d+)\.html", a["href"])
            if m:
                items.setdefault(m.groups(), name)
        time.sleep(.5)
    for a in first.select("a[href]"):                          # ディズニーの商品のように、分類の一覧がなく、直接つながっているもの
        m = re.search(r"/product/(\w+)/(\d+)\.html", a["href"])
        if m:
            items.setdefault(m.groups(), "季節の商品")
    for (c, no), cat in items.items():
        s = page(f"{top}/product/{c}/{no}.html")
        time.sleep(.5)
        tb, h = s.select_one("table.tokutei.pc-only"), s.find("h1")
        if not tb or not h:                                    # ろうそくなど
            continue
        tr = [[flat(x) for x in r.find_all("td")] for r in tb.find_all("tr")]
        marks = {allergen(a): m for a, m in zip(tr[0], tr[2]) if m not in ("ー", "-", "")}
        assert len(tr[0]) == 9 and all(allergen(a) for a in tr[0]) and set(marks.values()) <= {"○", "△", "◯", "〇"}, (c, no, tr[:3])
        note = ""
        for r in tb.find_all("tr"):
            th, td = r.find("th"), r.find("td", class_="cols")
            if th and td and "準ずる" in th.get_text():
                [x.extract() for x in td.find_all("a")]
                marks.update({a: "○" for a in listed(flat(td))})
            elif th and td and "備考" in th.get_text():
                note = flat(td)
        m = re.fullmatch(r"([^。]+?)は別添の(\S+?)に使用しています。?", note)
        if m:
            marks.update({a: "◇" for a in listed(m.group(1))})
        t.add(ALL29, name=flat(h), cat=cat + (f"｜別添の{m.group(2)}" if m else ""), marks=marks)
    return t


def flo(tmp):
    """FLO PRESTIGE PARIS。商品ごとのページの「特定原材料及びそれに準ずるもの」。静岡県の2店はケーキとデリカの店なので、カフェとジェラートの商品は読まない。
    120ページほどあるので、update.py では週に1回だけ読む。"""
    top, t, items = "https://www.flojapon.co.jp", Table(), {}
    for c, name in {"patisserie": "ケーキ", "tarte": "タルト", "yakigashi": "焼菓子", "canneles": "カヌレ", "deli": "デリカ", "olive": "デリカ", "salad": "サラダ", "decoration": "飾り"}.items():
        u, n = f"{top}/products/search/{c}", 1
        while u and n < 9:
            s = page(u)
            for x in s.select(".search-result-cell"):
                if a := x.select_one('a[href*="/item_"]'):
                    items.setdefault(a["href"], (name, flat(x)))
            n += 1
            u = next((urllib.parse.urljoin(top, a["href"]) for a in s.select(".ible-pager a") if a.get_text(strip=True) == str(n)), None)
            time.sleep(.5)
    for h, (cat, text) in items.items():
        s = page(top + h)
        time.sleep(.5)
        th, box = s.find("th", string=re.compile("名称")), s.select_one(".raw_materials")
        if not th or not box or "完売" in text:
            continue
        ls = [flat(x) for x in box.select("li")]                # 「※はちみつを使用している製品があります」のような注意書きは外す
        ls = [x for x in (re.sub(r"※.*", "", x).strip() for x in ls) if x]
        assert ls and "特定原材料" in box.find_previous("h2").get_text(), h
        m = re.search(r"取扱店舗\s*(\S+)", flat(s))
        cat += "".join(f"｜{k}" for k in ("季節限定", "限定店舗") if k in text) + f"｜{m.group(1) if m else ''}"
        t.add(ALL_M, name=flat(th.find_next("td")), cat=cat, marks={a: "●" for x in ls for a in listed(x)})
    return t


def caneat(cid):
    """アレルギー表示のサービス「CAN EAT」で公開している表。公開ページが読みこむものと同じデータを使う。「要確認」の品は、全部の品目を不明にする。"""
    def f(tmp):
        api, t = f"https://api.allergy-management.caneat.jp/v1/public/customers/{cid}", Table()
        cats = {c["id"]: c["name"] for c in json.loads(get(api + "/menu-categories"))["data"]}
        d, day = json.loads(get(api + "/menus")), ""
        assert d["paging"]["total"] == len(d["data"]) > 20, d["paging"]
        for m in sorted(d["data"], key=lambda m: min((o["order"] for o in m["ordersByCategory"]), default=0)):
            cat = "・".join(cats[i] for i in m["publishedCategoryIds"] if i in cats)
            if not cat:
                continue
            marks = {a["name"]: "●" for a in m["allergens"]}
            t.add(ALL_M, name=m["name"], cat=cat, marks=marks if m["status"] == "CONFIRMED" else {**{a: "不明" for a in ALL_M}, **marks})
            day = max(day, m["updatedAt"][:10])
        t.updated = day
        return t
    return f


def matrix(s):
    """見出しの行と記号の行が組になった表（不二家）→ {品目: 記号}"""
    out = {}
    for tb in s.select("table.table__matrix"):
        a, b = [flat(x) for x in tb.select("thead th")], [flat(x) for x in tb.select("tbody td")]
        assert len(a) == len(b) and all(allergen(x) for x in a), (a, b)
        out.update({allergen(x): y for x, y in zip(a, b)})
    return out


def fujiya(tmp):
    """不二家の洋菓子店。商品ごとのページの「アレルギー情報」。8品目は表、20品目は文。
    100ページほどあるので、update.py では週に1回だけ読む。"""
    top, t, items, seen, todo = "https://www.fujiya-peko.co.jp", Table(), {}, set(), ["/cake/sweets.html", "/cake/gift.html", "/cake/coldsweets.html", "/cake/nama_donut.html", "/cake/100yen_chou.html", "/cake/emojinoko.html", "/cake/shinsyun_sweets.html", "/cake/ichigo_fair.html"]
    first = page(top + "/cake/")
    todo += sorted({a["href"] for a in first.select("a[href]") if re.fullmatch(r"/cake/\w+(/\w+)?\.html", a["href"]) and not re.search("character|item", a["href"])})
    while todo:
        u = todo.pop(0)
        if u in seen:
            continue
        seen.add(u)
        s = page(top + u)
        time.sleep(.5)
        name = re.split(r"\s*[|｜]\s*", flat(s.title))[0]
        for a in s.select("a[href]"):
            if re.fullmatch(r"/cake/item/\d+\.html", a["href"]):
                items.setdefault(a["href"], name)
            elif re.fullmatch(u[:-5] + r"/\w+\.html", a["href"]):      # 分類の下の分類
                todo.append(a["href"])
    for u, cat in items.items():
        s = page(top + u)
        time.sleep(.5)
        h, sub = s.select_one("h1.cake-item-detail-heading1__title"), s.find("h3", string=re.compile("準ずるもの"))
        marks = matrix(s)
        if not h or not marks or not sub:                      # ろうそくやグッズなど
            continue
        body = flat(sub.find_next("p"))
        marks.update({a: "○" for a in ([] if re.search("使用して(おり|い)ません", body) else listed(body))})
        t.add([*EIGHT_, *[a for a in ALL28 if a not in EIGHT_]], name=flat(h), cat=cat, marks={a: m for a, m in marks.items() if m not in ("－", "-", "ー", "")})
    return t


def jiichiro(tmp):
    """治一郎。商品ごとのページの「特定原材料等（29品目）」。店舗限定の品は、店の名前を後ろに付ける。詰め合わせは、中身の全部をまとめて1つにする。"""
    top, t, seen = "https://jiichiro.com/products/", Table(), set()
    say = re.compile("特定原材料等")
    pick = lambda x: listed(re.sub(r"備考.*?(?=【|$)|【[^】]*】|(シュガー|ショコラ|ラズベリー)\s*[:：]", "・", say.split(nfkc(x), maxsplit=1)[-1].replace("(29品目)", "")).strip("・ "))
    for a in page(top).select("a[href]"):
        if not re.fullmatch(r"https://jiichiro\.com/products/\d+/", a["href"]) or a["href"] in seen:
            continue
        seen.add(a["href"])
        s = page(a["href"])
        time.sleep(.5)
        kind = flat(s.select_one("h1.p-products-detail-fv__ttl"))
        for e in s.find_all(string=say):
            box, h = e.parent.parent, e.find_previous("h2", class_="wp-block-heading")
            if kind != "店舗限定":
                t.add(ALL29, name=kind, cat="お菓子", marks={x: "●" for x in pick(flat(box))})
            elif re.search("大平台|掛川|静岡|遠鉄", flat(h)):          # よその県の店だけの品は載せない
                shop, name = re.fullmatch(r"(.+?)限定\s+(.+)", flat(h)).groups()
                t.add(ALL29, name=f"{name}({shop})", cat="店舗限定", marks={x: "●" for x in pick(flat(box))}, pref=[22])
    return t


def feed(url):
    """Shopify の商品の一覧（products.json）。[(商品名, 説明の文)]"""
    out = []
    for p in json.loads(get(url + "/products.json?limit=250", tries=6))["products"]:
        out.append((clean_name(p["title"]), flat(soup((p["body_html"] or "").encode("utf-8")))))
    return out


def sekishuan(tmp):
    """石舟庵（伊豆の菓子店）。オンラインショップの商品の説明に「アレルギー 小麦・卵・大豆」とある。お茶は載せない。同じ菓子の、個数だけがちがう箱は1つにまとめる。"""
    t, seen = Table(), {}
    for n, x in feed("https://shop.sekishuan.co.jp"):
        m = re.search(r"アレルギー\s*(\S+)", x)
        n = re.sub(r"\s*\(?\d+\s*[個ヶ切]れ?入?\)?\s*(黒糖\d+個・よもぎ\d+個)?$", "", n).strip()
        if not m or re.search("ぐり茶|^万代の春|迎春菓", n):          # 詰め合わせは、中身が箱によってちがう
            continue
        a = frozenset() if m.group(1) == "なし" else frozenset(listed(m.group(1).replace("白桃", "もも")))
        if seen.setdefault(n, a) != a:
            raise ValueError(f"同じ名前で品目がちがいます: {n}")
    for n, a in seen.items():
        t.add(ALL28, name=n, cat="お菓子", marks={x: "●" for x in a})
    return t


def quilfaitbon(tmp):
    """キルフェボン。オンラインストア（店頭受け取りの予約も同じページ）の「〈アレルギー表示〉(28品目中)…」。"""
    t, seen = Table(), set()
    for n, x in feed("https://www.quil-fait-bon.com"):
        m = re.search(r"アレルギー表示[〉>]\s*\(28品目中\)\s*([^\s＊*〈<]+)", x)
        if m and "オンラインストア限定" not in n and n not in seen:
            seen.add(n)
            t.add(ALL28, name=n, cat="ケーキ", marks={a: "●" for a in listed(m.group(1))})
    return t


def tagonotsuki(tmp):
    """田子の月（静岡県の東部と中部の菓子店）。オンラインショップの、1種類だけの商品のページにある「アレルギー特定原材料等」。▲=同じ工場で作る商品に入っている品目"""
    top, t, seen = "https://tagonotsuki.jp", Table(), set()
    for c in (3, 4, 5, 9, 25, 26, 27, 28, 29, 30, 31, 32, 33, 46, 63, 65, 77, 40):          # 商品の種類ごとの一覧（40 は月がわりのもなか）
        for a in page(f"{top}/view/category/ct{c}").select("a[href*='/view/item/']"):
            n = re.sub(r"\s*\d+\s*(個|本|枚|袋)入?\.?$|【冷蔵商品】|\.$", "", clean_name(a.get_text(" ", strip=True))).strip()
            if not n or n in seen or re.search("詳細|[&＆]|銘菓撰|ギフト|予約|セット|熨斗|詰", n):
                continue
            seen.add(n)
            x = flat(page(top + "/view/item/" + re.search(r"item/(\d+)", a["href"]).group(1)))
            time.sleep(.5)
            m = re.search(r"アレルギー特定原材料等】\s*(\S+)\s*(?:本品製造工場では、(\S+?)を含む製品を生産)?", x)
            if not m:
                raise ValueError(f"アレルギーの欄が見つかりません: {n}")
            use = set() if m.group(1) in ("無し", "なし") else listed(m.group(1))
            mix = listed(m.group(2).replace("小麦粉", "小麦")) if m.group(2) else set()
            t.add(ALL28, name=n, cat="月がわり" if c == 40 else "お菓子", marks={**{b: "▲" for b in mix}, **{b: "●" for b in use}})
        time.sleep(.3)
    return t


CRIE = "卵 乳 小麦 えび カシューナッツ かに くるみ そば 落花生 アーモンド あわび いか いくら オレンジ キウイフルーツ 牛肉 ごま さけ さば 大豆 鶏肉 バナナ 豚肉 マカダミアナッツ もも やまいも りんご ゼラチン".split()


def crie(tmp):
    """カフェ・ド・クリエ。罫線のない表なので、見出しの「卵」から「大豆」までの間を等分して列を決め、印の位置と照らす。
    4・5ページは地方ごとの献立で、1ページに2つの地方が上下に並んでいる。"""
    h = get("https://c-united.co.jp/crie/calorie/", tries=5).decode("utf-8")
    url = max(re.findall(r"/crie-maison/crie/calorie/pdf/\d{6}_crie_calorie\.pdf", h))
    p, t = pdf(tmp, "crie", "https://c-united.co.jp" + url), Table()
    y = re.search(r"/(\d\d)(\d\d)(\d\d)_", url).groups()
    t.updated = f"20{y[0]}-{y[1]}-{y[2]}"
    area = {4: (list(range(2, 15)), list(range(21, 40))), 5: (list(range(40, 47)), [1, 47])}      # 関東・東北、東海・関西・中四国／九州、北海道・沖縄（甲信越と北陸は、どこに入るか書かれていない）
    local = {}
    with pdfplumber.open(p) as d:
        for no, pg in enumerate(d.pages, 1):
            ws = [{"x": w["x0"], "y": (w["top"] + w["bottom"]) / 2, "t": nfkc(w["text"])} for w in pg.extract_words()]
            head = {w["t"]: w["x"] for w in ws if 55 < w["y"] < 85}
            egg, step, cal = head["卵"], (head["大豆"] - head["卵"]) / 19, head["エネルギー"]
            if [k for k in CRIE if k in head and abs((head[k] - egg) / step - CRIE.index(k)) > .45]:
                raise ValueError("見出しの位置が合いません")
            rows = sorted(w["y"] for w in ws if w["y"] > 100 and cal - 8 < w["x"] < cal + 25 and re.fullmatch(r"[\d,.]+", w["t"]))
            name, dots = {q: [] for q in rows}, {q: {} for q in rows}
            for w in ws:
                q = min(rows, key=lambda q: abs(q - w["y"]))
                if w["y"] < 100 or abs(q - w["y"]) > 6:
                    continue
                if w["t"] == "●":
                    k = round((w["x"] - egg) / step)
                    if abs((w["x"] - egg) / step - k) > .3:
                        raise ValueError("印の位置が列と合いません")
                    dots[q][CRIE[k]] = "●"
                elif (194 if no > 3 else 150) < w["x"] < cal - 12:
                    name[q].append(w)
            if no in (4, 5):
                side = "".join(w["t"] for w in sorted(ws, key=lambda w: (round(w["y"]), w["x"])) if w["x"] < 150 and 100 < w["y"])
                if not (("関東・東北" in side and "東海・関西・中四国" in side) if no == 4 else "九州地区" in side and "北海道" in side):
                    raise ValueError(f"{no}ページの地方の分け方が変わりました: {side[:60]}")
            first, part = None, 0
            for q in rows:
                ts = [w["t"] for w in sorted(name[q], key=lambda w: w["x"])]
                jp = [i for i, x in enumerate(ts) if re.search("[ぁ-んァ-ヶ一-龠]", x)]
                end = jp[-1] + 1 if jp else len(ts)             # 日本語の名前が図になっている品は、英語の名前のまま載せる
                size = ts[end] if end < len(ts) and re.fullmatch("[RLS]|XL", ts[end]) else ""
                n = re.sub(r"(?<=[ぁ-んァ-ヶ一-龠)])\s*[A-Z][a-z]+( [A-Za-z&-]+)*(?=\s*※|$)", "", clean_name(" ".join(ts[:end])))
                n = (n + (" " + size if size else "")).lstrip("★")
                if no in (4, 5):
                    first, part = first or n, part + (n == first)      # 同じ品からまた始まったら、次の地方
                    m = re.search(r"\((東海|関西・中四国)\)$", n)
                    ps = {"東海": [21, 22, 23, 24], "関西・中四国": list(range(25, 40))}[m.group(1)] if m else area[no][part]
                    k = (tuple(CRIE), n[:m.start()] if m else n, "フード", json.dumps(dots[q], ensure_ascii=False, sort_keys=True))
                    local.setdefault(k, set()).update(ps)
                    continue
                t.add(CRIE, name=n, cat="ドリンク" if no <= 3 else "フード", marks=dots[q])
            if no in (4, 5) and part != 1:
                raise ValueError(f"{no}ページの地方が2つに分かれません")
    by_pref(t, local, [p for a in area.values() for b in a for p in b])
    return t


def maisen(tmp):
    """とんかつ まい泉（百貨店の売り場）。商品ごとのページの「特定原材料等28品目」。60ページほどあるので、update.py では週に1回だけ読む。"""
    top, t, items = "https://mai-sen.com/delica/", Table(), []
    for n in range(1, 12):
        try:
            s = page(top if n == 1 else f"{top}page/{n}/", tries=2)
        except RuntimeError:
            break
        new = [a["href"] for a in s.select("a[href]") if re.fullmatch(re.escape(top) + r"(?!page/)[^/?]+/", a["href"]) and a["href"] not in items]
        if not new:
            break
        items += dict.fromkeys(new)
        time.sleep(.4)
    for u in items:
        s = page(u)
        time.sleep(.4)
        dt, h = s.find("dt", string=re.compile("特定原材料等")), s.select_one("h1.itemSingleHero__title")
        if dt and h:
            t.add(ALL28, name=flat(h), cat="惣菜", marks={a: "●" for a in listed(flat(dt.find_next("dd")))})
    return t


def yonehachi(tmp):
    """おこわ米八。おこわと弁当の説明にある「アレルギー特定原材料等/小麦・大豆」。詰めるおこわで中身が変わる品は載せない。"""
    t = Table()
    for path, cat in (("okowa/", "おこわ"), ("item/season_okowa/", "季節のおこわ"), ("standard/", "弁当"), ("item/season/", "季節の弁当")):
        for e in page("https://www.yonehachi.co.jp/" + path).find_all(string=re.compile("アレルギー特定原材料等/")):
            box, x = e.find_parent("div", class_=["des", "span_8"]), clean_name(str(e)).split("/", 1)[1]
            if not box or "種類によって" in x:
                continue
            name = flat(box.find_previous_sibling() if "des" in box["class"] else box.find("div"))
            t.add(ALL28, name=re.sub(r"\s*-\s*(秋冬|春夏)限定\s*[-–]$", "", name), cat="季節の" + cat if "限定" in name else cat, marks={a: "●" for a in ([] if x == "なし" else listed(x))})
    return t


def cafea(tmp):
    """カフェ エー（ネッツトヨタ静岡のカフェ）。料理ごとに「アレルギー情報」が並んでいる。"""
    s, t = page("https://cafe-a.jp/menu/"), Table()
    for d in s.select(".item"):
        h, ul = d.select_one(".headline"), d.select("ul.allergy")
        if h and ul:                                      # 品目の書かれていない商品（表示がないのか、使っていないのか分からない）は載せない
            n, c = flat(h), re.sub(r"^[A-Za-z ]+", "", flat(d.find_previous("h2")))
            t.add(ALL28, name=f"{n}({c})" if c in ("バトンケーキ", "マフィン", "ジェラート", "フラッペ", "フロート") and c not in n else n, cat=c, marks={a: "●" for u in ul for li in u.find_all("li") for a in listed(flat(li))})
    return t


def steppin(tmp):
    """ステッピンカフェ 千代田店。「アレルギー表示」の欄が空白の商品は、店に聞くように書かれているので載せない。"""
    rows, t = [], Table()
    for tb in page("http://www.steppin.jp/shop_chiyoda.html").find_all("table"):
        head = [flat(x) for x in tb.find_all("th")]
        if "アレルギー表示" not in head or "商品名" not in head:
            continue
        i, j = head.index("商品名"), head.index("アレルギー表示")
        for tr in tb.find_all("tr"):
            c = [flat(x) for x in tr.find_all("td")]
            if len(c) > max(i, j) and c[j]:
                rows.append((re.sub(r"(人気No,1|女子人気No,1|オススメ|NEW)\s*", "", c[i]).strip(), flat(tb.find("caption")).split("/")[0].strip(), listed(c[j])))
    cov = [a for a in CANON if any(a in al for _, _, al in rows)]
    for n, c, al in rows:
        t.add(cov, name=n, cat=c, marks={a: "●" for a in al})
    return t


def pal2(tmp):
    """浜名湖パルパルの「ぱくぱく大食堂」。●は使っているもの、▲は混ざるかもしれないもの。"""
    url = page("https://pal2.co.jp/topics/allergy").find("a", href=re.compile(r"\.pdf"), string=re.compile("こちら"))["href"]
    return sheet("pal2", url, 0, n=20, pages=[1], date=(YMD,))(tmp)


ALL = {
    **{c: sheet(c, MAP28 + f, 0, n=8, other=9, full=ALL_M) for c, f in {        # サンマルクグループの店
        "tensei": "28alle_tensei.pdf", "shoronpo": "alle_taiwan.pdf", "doriasweets": "alle_Cdoria.pdf", "doria": "alle_doria.pdf", "kurashiki": "alle_kurasikiko-hi-.pdf"}.items()},
    "tsubakian": sheet("tsubakian", MAP28 + "alle_kamakura.pdf", 0, n=8, other=9, full=ALL_M, prep=lambda n, c, m: (n.replace("≪ぎをん椿庵≫", ""), c, m) if "≪ぎをん椿庵≫" in n else None),      # 鎌倉パスタと同じ表の、椿庵の印がある料理
    "osakanadai": osakana("https://www.osakana-daishokudo.com/", "アレルギー28品目の"), "osakanagpo": osakana("https://www.osakana-gpo.com/"), "osakanagin": osakana("https://www.osakana-atami.com/"), "osakanabis": osakana("https://www.osakana-bistro.com/"),
    "osakanadon": osakana("https://www.osakanadon-atami.com/"), "osakanahan": osakana("https://www.osakana-hanare.com/"),
    "atamipurin": atamipurin, "atamiyogurt": atamiyogurt, "chikuya": chikuya, "waratako": waratako, "hamataro": hamataro("半田山店"), "hamataroeki": hamataro("駅前店"),
    **{c: sheet(c, ("https://kazokutei.co.jp/pages/allergen-kzt", p), 0, n=8) for c, p in {"sampoan": r"files/\d{4}\.\d+\.\d+\.pdf", "kazokuan": r"allergen-kzt-surugawan\w*\.pdf", "kaisenkazoku": r"allergen-kzt-kaisendon\w*\.pdf"}.items()},
    "kamafuku": kamafuku, "lapoppo": lapoppo, "sanmarco": sanmarco, "cozy": cozy, "fujiya": fujiya, "jiichiro": jiichiro, "sekishuan": sekishuan, "quilfaitbon": quilfaitbon, "yonehachi": yonehachi, "maisen": maisen, "crie": crie, "tagonotsuki": tagonotsuki, "shunkado": kept("shunkado"),
    "becks": sheet("becks", ("https://foods.jr-cross.co.jp/topics/archives/post_5.html", r"\.pdf"), 0, n=20, sec=r"◆"),
    "kamatora": sheet("kamatora", "https://www.kamatora.jp/support/menu/0205.pdf", 1, 0), "pal2": pal2, "cafea": cafea, "steppin": steppin, "flo": flo, "gourmetyatai": caneat("0r2V0dXRUlVPBUfKp4hq"),
}
