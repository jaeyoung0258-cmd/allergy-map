"""あとから加えたチェーンの公式表を読む（sources.py と同じ Table の形にする）。"""
import json
import os
import re
import time

import pdfplumber

from common import Row, fill, ALIAS, CANON, IGNORED, Table, allergen, clean_name, find_date, get, marks_of, nfkc, pdf_text, session, squash, sym
from sources import _zensho, find_link, soup

ALIAS.update({"乳及び乳製品": "乳", "小⻨": "小麦", "キウィーフルーツ": "キウイフルーツ", "山芋やまいも": "やまいも"})
# 縦書きで文字の順番が崩れた見出しは、使われている文字の組み合わせで見分ける
LOOSE = {"".join(sorted(k)): v for k, v in {
    "落花生ピーナッツ": "落花生", "落花生ピーナツ": "落花生", "カシューナッツ": "カシューナッツ", "カシュナッツ": "カシューナッツ", "マカダミアナッツ": "マカダミアナッツ", "マカデミアナッツ": "マカダミアナッツ",
    "キウイフルーツ": "キウイフルーツ", "ピスタチオ": "ピスタチオ", "乳及び乳製品": "乳", "アーモンド": "アーモンド", "オレンジ": "オレンジ", "ゼラチン": "ゼラチン"}.items()}


def heading(c):
    """見出しのセル → 品目名。「小麦 Wheat 밀」のように外国語が続くものと、縦書きで順番が崩れたものにも対応する。"""
    c = (c or "").replace("⻨", "麦").replace("⻑", "長")
    if not c:
        return None
    a = allergen(c) or IGNORED.get(squash(c)) or LOOSE.get("".join(sorted(squash(c))))
    if a:
        return a
    ln, s = c.split("\n"), ""
    for x in ln[:6]:
        s += x
        a = allergen(s) or LOOSE.get("".join(sorted(squash(s))))
        if a:
            return a
    return None


def heads(row):
    return {i: a for i, c in enumerate(row) if (a := heading(c))}


def is_head(m, n=7, twice=False):
    """品目名が n 個以上そろった行だけを見出しとみなす。同じ品目が2回出るのは読みまちがいなので外す（twice は例外の表用）。"""
    v = [x for x in m.values() if x in CANON]
    return len(set(v)) >= n and (twice or len(set(v)) == len(v))


def shape(t, rows):
    """表の形（列の数と、左右の端）。"""
    return max(map(len, rows), default=0), t.bbox[0], t.bbox[2]


def alike(a, b):
    return a[0] == b[0] and abs(a[1] - b[1]) < 3 and abs(a[2] - b[2]) < 3


def markish(r, cur):
    """品目の列に、印らしいもの（3文字まで）だけが入っている行か。題名・「特定原材料」と書かれた行・列の番号の行と見分ける。"""
    c = [nfkc(r[i] or "").strip() for i in cur if i < len(r) and (r[i] or "").strip()]
    return bool(c) and all(len(x) <= 3 and not heading(x) for x in c) and sum(x.isdigit() for x in c) * 2 < len(c)


def tables(path, n=7, pages=None, twice=False):
    """罫線つきPDF表を (ページ, 見出しの行, 列対応, 行) で返す。
    表が次のページへ続いているときや、続きの表に見出しがないときは、同じ形（列の数と左右の端）の表の見出しを使う。
    同じページの表を先に探し、なければすぐ前のページのいちばん下の表を使う。"""
    with pdfplumber.open(path) as pdf:
        last = None
        for i, pg in enumerate(pdf.pages, 1):
            if pages and i not in pages:
                continue
            tbs = [(t, t.extract()) for t in pg.find_tables()]
            known = [(shape(t, rows), m, r) for t, rows in tbs for r in rows if is_head(m := heads(r), n, twice)]
            out = []
            for t, rows in tbs:
                me, hs = shape(t, rows), [k for k, r in enumerate(rows) if is_head(heads(r), n, twice)]
                cur = top = None
                if not hs:
                    cur, top = next(((m, r) for s, m, r in known if alike(s, me)), (None, None))
                if (not hs or hs[0]) and not cur and last and last[0] in (i, i - 1) and alike(last[1], me):
                    cur, top = last[2:]
                    if not hs and not any(markish(r, cur) for r in rows):
                        cur = top = None
                for k, r in enumerate(rows):
                    m = heads(r)
                    if is_head(m, n, twice):
                        cur, top = m, r
                    elif cur and (not hs or k > hs[0] or markish(r, cur)):       # 見出しより上の行は、前のページの続きの行だけ
                        out.append((top, cur, r))
                if cur:
                    last = i, me, cur, top
            for top, cur, r in fill(out):
                yield i, top, cur, r


def empty(r):
    return all(not (c or "").strip() for c in r)


def upright(s):
    """縦書きの区分名（1文字ずつ改行）を1行に直す。"""
    return re.sub(r"\s+", "", nfkc(s or ""))


def pdf(tmp, cid, url):
    p = os.path.join(tmp, cid + ".pdf")
    get(url, p)
    return p


# ---------------------------------------------------------------- すかいらーくグループ（ガストと同じ検索ページ）
SKYLARK = {"bamiyan": ("バーミヤン", "170001"), "syabuyo": ("しゃぶ葉", "190010"), "yumean": ("夢庵", "130002"), "jonathan": ("ジョナサン", "020001"),
           "steakgusto": ("ステーキガスト", "010042"), "musashino": ("むさしの森珈琲", "190011"), "aiya": ("藍屋", "130001"), "tonkara": ("とんから亭", "010217"),
           "chawan": ("chawan", "010207"), "totoya": ("魚屋路", "010006"), "laohana": ("La Ohana", "190012")}


def skylark_page(name, brand):
    """すかいらーくの表。続けて別のブランドを開くと、しばらく前のブランドのページが返ることがあるので、題名で確かめて取り直す。"""
    for n in range(10):
        s = soup(get(f"https://allergy.skylark.co.jp/chart?brand={brand}&shop=&usage=1&tab=allergy"))
        if s.title.get_text().split("｜")[1].strip() == name:
            return s
        time.sleep(6)
    raise RuntimeError(f"{name} のページが返ってきません: {s.title.get_text()}")


def skylark(name, brand):
    def f(tmp):
        s, t = skylark_page(name, brand), Table()
        for sec in s.select(".menu-allergy"):
            cat = clean_name(sec.select_one(".js-menu-allergy-header").get_text(" ", strip=True))
            trs = sec.find("table").find_all("tr")
            top = [c.get_text("", strip=True) for c in trs[0].find_all(["th", "td"])]
            cur = heads(top)
            for tr in trs[1:]:
                c = [x.get_text("", strip=True) for x in tr.find_all(["th", "td"])]
                if len(c) > 5:
                    if len(c) != len(top):
                        raise ValueError(f"列の数が合いません: {c[0]}")
                    t.add(cur, name=clean_name(c[0]), cat=cat, marks=marks_of(cur, c))
        return t
    return f


# ---------------------------------------------------------------- ファミレス
def dennys(tmp):
    p = pdf(tmp, "dennys", find_link("https://www.dennys.jp/safety/allergy/", r"/pdf/allergen\.pdf"))
    t = Table()
    t.updated = find_date(pdf_text(p), r"(\d{4})年(\d{1,2})月(\d{1,2})日更新")
    for _, top, cur, r in tables(p, 20):
        nm = clean_name(r[0])
        head = re.match(r"^[●◆▼■★(]", nm) and empty(r[1:])      # 「●メイン」「(セット)」などの小見出し。○に見えてしまうので必ず外す
        if nm and not head:
            t.add(cur, name=nm, cat=clean_name(top[0]), marks=marks_of(cur, r))
    return t


def royalhost(tmp):
    p = pdf(tmp, "royalhost", find_link("https://www.royalhost.jp/safety/product_infomation.html", r"defaultl?_allergen_list"))
    t = Table()
    t.updated = find_date(pdf_text(p), r"(\d{4})/(\d{1,2})/(\d{1,2})")
    for _, top, cur, r in tables(p, 20):
        nm = clean_name(r[0])
        # ※の行は注、①②の行はすぐ上の料理の内訳
        if nm and not nm.startswith("※") and not re.match(r"^\s*[①-⑳]", r[0]) and not empty(r[1:]):
            t.add(cur, name=nm, cat=clean_name(top[0]), marks={a: v for a, v in marks_of(cur, r).items() if len(v) <= 3})
    return t


def joyfull(tmp):
    p = pdf(tmp, "joyfull", "https://www.joyfull.co.jp/cal_pdf/cal.pdf")
    t, cat = Table(), ""
    t.updated = find_date(pdf_text(p), r"(\d{4})年(\d{1,2})月(\d{1,2})日")
    for _, _, cur, r in tables(p, 20):
        nm = clean_name(r[0])
        if nm and empty(r[1:]):                          # 品目の行には必ず栄養成分の数字がある
            cat = nm
        elif nm:
            t.add(cur, name=nm, cat=cat, marks=marks_of(cur, r))
    return t


def sato(tmp):
    p = pdf(tmp, "sato", find_link("https://www.sato-res.com/pages/sato-allergy", r"sato-allergy\.pdf"))
    t, cat = Table(), ""
    t.updated = find_date(pdf_text(p), r"(\d{4})/(\d{1,2})/(\d{1,2})")
    for _, _, cur, r in tables(p, 8):
        cat = clean_name(r[0]) or cat
        if clean_name(r[1]):
            t.add(cur, name=clean_name(r[1]), cat=cat, marks=marks_of(cur, r))
    return t


def bigboy(tmp):
    base = "https://www.bigboyjapan.co.jp/allergen/menu/json/"
    t = Table()
    t.updated = find_date(str(json.loads(get(base + "date.json").decode("utf-8-sig"))[0]), r"(\d{4})\D+(\d{1,2})\D+(\d{1,2})")
    d = json.loads(get(base + "menu.json").decode("utf-8-sig"))
    for x in (d.values() if isinstance(d, dict) else d):
        cur = {k: a for k in x if (a := heading(k))}
        t.add([c for c in CANON if c in cur.values()], name=clean_name(x["メニュー名"]), cat="／".join(x["カテゴリ名"]),
              marks={a: sym(x[k]) for k, a in cur.items() if sym(x[k])}, sauce=x.get("ソース・他") or "", drop=x.get("除外") or "")
    return t


def bronco(tmp):
    p = pdf(tmp, "bronco", find_link("https://www.bronco.co.jp/", r"okosama_allergy\.pdf|アレルギー表"))
    t, cat = Table(), ""
    t.updated = find_date(pdf_text(p), r"更新日\s*(\d{4})/(\d{1,2})/(\d{1,2})")
    for pn, top, cur, r in tables(p, 20):
        cat = clean_name(r[0]) or cat
        if clean_name(r[1]):
            t.add(cur, name=clean_name(r[1]), cat=cat, marks=marks_of(cur, r))
    return t


def sagami(tmp):
    s = soup(get("https://www.sagami.co.jp/menu/allergic/"))
    t, cur = Table(), None
    t.updated = find_date(s.get_text(" "), r"(\d{4})[年./](\d{1,2})[月./](\d{1,2})日?\s*(?:現在|更新)")
    for tr in s.find("table").find_all("tr"):
        c = [x.get_text(" ", strip=True) for x in tr.find_all(["th", "td"])]
        m = heads(c)
        if is_head(m, 20):
            cur, wide = m, len(c)
        elif cur and len(c) > 20:
            if len(c) != wide:
                raise ValueError(f"列の数が合いません: {c[0]}")
            t.add(cur, name=clean_name(c[0]), cat="", marks=marks_of(cur, c))
    return t


# ---------------------------------------------------------------- ゼンショーグループ（すき家と同じ置き場所のPDF）
def zensho_like(brand, name_col):
    """区分が左の列、品名が name_col 列目にある表。"""
    def f(tmp):
        p = pdf(tmp, brand, f"https://images.zensho.co.jp/materials/{brand}/allergen/allergen.pdf")
        t, cat = Table(), ""
        t.updated = find_date(pdf_text(p, 1, 2), r"更新日\s*:?\s*(\d{4})[年/](\d{1,2})[月/](\d{1,2})", r"(\d{4})/(\d{1,2})/(\d{1,2})\s*更新")
        for _, _, cur, r in tables(p, 20):
            nm = clean_name(r[name_col])
            if r[0] and upright(r[0]) not in ("メニュー名", "分類"):
                cat = upright(r[0])
            if nm and nm not in ("メニュー名", "商品名") and not empty(r[min(cur):]):
                t.add(cur, name=nm, cat=cat, marks=marks_of(cur, r))
        return t
    return f


# ---------------------------------------------------------------- 麺・丼・かつ
def ringerhut(tmp):
    """記号は文字ではなくclassで表され（c=●使用 t=△共有 n=なし）、すぐ後ろのコメントに品目名が書かれている。"""
    s = get("https://www.ringerhut.jp/quality/allergy-nutrition_value/").decode("utf-8")
    t, cat = Table(), ""
    t.updated = find_date(s, r"(\d{4})[年/.](\d{1,2})[月/.](\d{1,2})日?\s*(?:現在|更新|時点)")
    for m in re.finditer(r'(?s)id="allergy-(\w+)"|<tr class="menu-elem">(.*?)</tr>', s):
        if m.group(1) is not None:
            cat = m.group(1)
            continue
        cells = re.findall(r'symbol--(\w)"[^>]*>\s*</td>\s*<!--(.*?)-->', m.group(2))
        marks = {heading(a): {"c": "●", "t": "△", "n": ""}.get(k, "?" + k) for k, a in cells}
        if None in marks or len(marks) != len(cells):
            raise ValueError(f"品目名が読めません: {cells}")
        nm = re.sub(r"<[^>]+>", "", re.search(r"(?s)<th[^>]*>(.*?)</th>", m.group(2)).group(1))
        t.add([c for c in CANON if c in marks], name=clean_name(nm), cat=cat, marks={a: v for a, v in marks.items() if v})
    return t


def hanamaru(tmp):
    p = pdf(tmp, "hanamaru", "https://www.hanamaruudon.com/assets/pdf/allergy.pdf")
    t, cat, nm = Table(), "", ""
    t.updated = find_date(pdf_text(p), r"(\d{4})年(\d{1,2})月(\d{1,2})日")
    for pn, _, cur, r in tables(p, 20):
        if clean_name(r[0]):
            cat, nm = clean_name(r[0]), ""
        nm = clean_name(r[1]) or nm
        if nm and not empty(r[3:]):
            t.add(cur, name=nm, cat=cat, marks=marks_of(cur, r), size=clean_name(r[2]), page=pn)
    return t


def noodle(head, nm):
    """資さんうどんの「うどん①」「そば」「細めん」の表は、品名が「かけ」「肉」だけなので、麺の名前を足す。"""
    kind = "そば" if "そば" in head else "細めん" if "細めん" in head else "うどん" if "うどん" in head and not re.search("②|カレー|鍋|焼き", head) else ""
    if not kind or re.search("うどん|そば|つゆ|丼|カレー|飯|セット|盛り", nm):
        return nm
    base, tail = re.fullmatch(r"(.*?)((?:\(.*\))?)", nm).groups()
    return f"{base}({kind}){tail}" if kind == "細めん" else base + kind + tail


def sukesan(tmp):
    """表の上に書かれている題名（うどん①・そば・丼 など）と、表の中の★の行を区分にする。"""
    t = Table()
    for f in ("GM-Allergen.pdf", "Fair-Allergen.pdf"):
        p = pdf(tmp, f[:-4], "https://www.sukesanudon.com/files/uploads/" + f)
        t.updated = t.updated or find_date(pdf_text(p, 1, 3), r"(\d{4})[年/.](\d{1,2})[月/.](\d{1,2})")
        with pdfplumber.open(p) as d:
            for pg in d.pages:
                y, head, tbs = 0, "", [(tb, tb.extract()) for tb in sorted(pg.find_tables(), key=lambda x: x.bbox[1])]
                known = [(shape(tb, rows), m) for tb, rows in tbs for r in rows if is_head(m := heads(r), 8)]
                for tb, rows in tbs:
                    top = pg.crop((0, y, pg.width, max(y + 1, tb.bbox[1]))).extract_text() or ""
                    head = next((clean_name(q) for q in reversed(top.split("\n")) if q.strip() and not q.strip().startswith("◆")), head)
                    own = any(is_head(heads(r), 8) for r in rows)          # カレーの表は品目の見出しが抜けているので、同じページの同じ形の表の見出しを使う
                    y, sec, cur = tb.bbox[3], "", None if own else next((m for s, m in known if alike(s, shape(tb, rows))), None)
                    for r in rows:
                        m = heads(r)
                        if is_head(m, 8):
                            cur = m
                        elif cur and (r[0] or "").strip().startswith("★"):
                            sec = "★" + clean_name(r[0]).lstrip("★ ")
                        elif cur and clean_name(r[1]) and clean_name(r[1]) != "商品名":
                            t.add(cur, name=noodle(head, clean_name(r[1])), cat=head + sec, marks=marks_of(cur, r))
    if not any(r["cat"].startswith("うどん") for r in t.rows):
        raise ValueError("表の題名が読めません")
    return t


def katsuya(tmp):
    url = find_link("https://www.arclandservice.co.jp/katsuya/menu/", r"allergy\.pdf|アレルゲン一覧")
    p = pdf(tmp, "katsuya", url)
    t = Table()
    t.updated = find_date(url, r"/(\d{4})(\d\d)(\d\d)_")          # 表の中に日付がないので、ファイル名の日付を使う
    for _, _, cur, r in tables(p, 20):
        nm = clean_name(r[min(cur) - 1])
        if nm:
            t.add(cur, name=nm, cat="", marks=marks_of(cur, r))
    return t


def tenya(tmp):
    p = pdf(tmp, "tenya", find_link("https://www.tenya.co.jp/menu/", r"allergen-shop\.pdf"))
    t = Table()
    t.updated = find_date(pdf_text(p), r"更新日\s*(\d{4})年(\d{1,2})月(\d{1,2})日")
    for _, top, cur, r in tables(p, 20):
        nm = clean_name(r[0])
        if nm and not empty(r[min(cur):]):
            t.add(cur, name=nm, cat=clean_name(top[0]), marks=marks_of(cur, r))
    return t


def matsunoya(tmp):
    p = pdf(tmp, "matsunoya", find_link("https://www.matsuyafoods.co.jp/matsunoya/safety/allergen.html", r"matsunoya_nutritional\.pdf"))
    t, cat = Table(), ""
    t.updated = find_date(pdf_text(p), r"(\d{4})年(\d{1,2})月(\d{1,2})日")
    for _, _, cur, r in tables(p, 20):
        cat = upright(r[0]) or cat
        if clean_name(r[1]):
            t.add(cur, name=clean_name(r[1]), cat=cat, marks=marks_of(cur, r))
    return t


def kourakuen(tmp):
    """入口が「一覧を開く」というPOSTのボタンだけなので、同じように開く。"""
    r = session.post("https://stores.kourakuen.co.jp/grandmenu/opFiles.php", data={"menu_files": "1"}, timeout=60)
    r.raise_for_status()
    p = os.path.join(tmp, "kourakuen.pdf")
    open(p, "wb").write(r.content)
    t, cat = Table(), ""
    t.updated = find_date(pdf_text(p, 1, 3), r"(\d{4})[年/.](\d{1,2})[月/.](\d{1,2})")
    with pdfplumber.open(p) as d:                        # 2つ目の「アレルゲン一覧表」の表紙から先は、別の店の表
        top = [i for i, pg in enumerate(d.pages, 1) if "メニュー アレルゲン一覧表" in nfkc(pg.extract_text() or "")]
        last = top[1] - 1 if len(top) > 1 else len(d.pages)
    for pn, _, cur, r in tables(p, 20):
        if pn > last:
            break
        k = min(cur)
        cat = upright(r[0]) or cat
        nm = clean_name(r[k - 2])
        if nm and nm != "商品名":
            t.add(cur, name=nm, cat=cat, marks=marks_of(cur, r), page=pn)
    return t


# ---------------------------------------------------------------- 焼肉
def split_rows(path, n=20):
    """コロワイド系の表。隣どうしの行が1つのセルにつながることがあるので、番号の数だけ行に戻す。"""
    for pn, top, cur, r in tables(path, n):
        k0 = min(cur) - 3                                # 番号・区分・商品名の3列。左に空の列が付くページがある
        r = r[k0:]
        cur = {i - k0: a for i, a in cur.items()}
        no = [x for x in (r[0] or "").split("\n") if x.strip()]
        if len(no) < 2:
            yield pn, cur, r
            continue
        parts = [(c or "").split("\n") for c in r]
        for k in range(len(no)):
            one = Row([p[k] if len(p) == len(no) else (p[0] if len(p) == 1 else "\n".join(p)) for p in parts])
            one.bare = r.bare
            yield pn, cur, one


def colowide(cid, page_url, pat):
    def f(tmp):
        p = pdf(tmp, cid, find_link(page_url, pat) if pat else page_url)
        t, cat = Table(), ""
        t.updated = find_date(pdf_text(p), r"(\d{4})年(\d{1,2})月(\d{1,2})日更新", r"表示管理室\s*:\s*(\d{4})/(\d{1,2})/(\d{1,2})")
        for _, cur, r in split_rows(p):
            cat = clean_name(r[1]) or cat
            if clean_name(r[2]):
                t.add(cur, name=clean_name(r[2]), cat=cat, marks=marks_of(cur, r))
        return t
    return f


def amiyaki(tmp):
    p = pdf(tmp, "amiyaki", "https://amiyakitei.jp/pdf/allergy.pdf")
    t, cat, sub = Table(), "", ""
    t.updated = find_date(pdf_text(p), r"(\d{4})年(\d{1,2})月(\d{1,2})日")
    for _, _, cur, r in tables(p, 20, twice=True):       # 「小麦」と「小麦（醤油由来）」の2列がある
        if upright(r[0]):
            cat, sub = upright(r[0]), ""
        sub = upright(r[1]) or sub
        if clean_name(r[2]):
            marks = {}
            for i, a in cur.items():
                if sym(r[i]):
                    marks[a] = "○" if "○" in (sym(r[i]), marks.get(a)) else sym(r[i])
            t.add(cur, name=clean_name(r[2]), cat=cat, sub=sub, memo=clean_name(r[3]), marks=marks)
    return t


# ---------------------------------------------------------------- カフェ・ドーナツ
def misdo(tmp):
    p = pdf(tmp, "misdo", "https://www.misterdonut.jp/m_menu/eiyou/allergy.pdf")
    t, cat = Table(), ""
    t.updated = find_date(re.sub(r"\s", "", pdf_text(p, 1, 2)), r"(\d{4})年(\d{1,2})月(\d{1,2})日現在")
    for _, _, cur, r in tables(p, 20):
        nm = clean_name(r[0])
        if nm.startswith("▼"):
            cat = nm.lstrip("▼")
        elif nm:
            t.add(cur, name=nm, cat=cat, marks=marks_of(cur, r))
    return t


def komeda(tmp):
    """公式のアレルギー検索と同じ問い合わせで、品目ごとに「含む」「含まない」の商品を集める。"""
    api = "https://eu.komeda.co.jp/v1/hp/allergy"
    ids = {x["id"]: heading(x["name"]) for x in json.loads(get(api))["allergies"]}
    if None in ids.values():
        raise ValueError(f"知らない品目: {ids}")
    menu, used = {}, {}
    for i, a in ids.items():
        for flg in (("true", "false") if a == "卵" else ("true",)):
            for c in json.loads(get(f"{api}/search?component_id={i}&component_flg={flg}&brand_id=1"))["categories"]:
                for x in c["menus"]:
                    menu.setdefault(x["id"], (clean_name(x["display_name"]), c["display_name"]))
                    if flg == "true":
                        used.setdefault(x["id"], set()).add(a)
    t = Table()
    for k, (nm, cat) in menu.items():
        t.add([c for c in CANON if c in ids.values()], name=nm, cat=cat, marks={a: "●" for a in used.get(k, ())})
    return t


# ---------------------------------------------------------------- すし・定食
def kappasushi(tmp):
    """公式の表のページが読んでいるJSON。区分・品名のあとに品目が並ぶ。"""
    d = json.loads(get("https://www.kappasushi.jp/master_data/json/tables/allergen/ja.json"))
    t = Table()
    t.updated = max(x["updated_at"] for x in d["tables"])[:10]
    for x in d["tables"]:
        cur = heads([c["label"] for c in x["columns"]])
        if not is_head(cur, 25):
            raise ValueError(f"見出しが読めません: {x['title']}")
        for r in x["rows"]:
            r = [c.get("text") if isinstance(c, dict) else c for c in r]
            if len(r) != len(x["columns"]):
                raise ValueError(f"列の数が合いません: {r[:2]}")
            t.add(cur, name=clean_name(r[1]), cat=x["title"] + "／" + clean_name(r[0]), marks=marks_of(cur, r))
    return t


def yayoiken(tmp):
    """都道府県ごとのページ。東京の表を全国の分とし、静岡の表にない品は「一部地域」とする。沖縄は中身がちがうので別に読む。"""
    def page(no):
        s, out = soup(get(f"https://www.yayoiken.com/menu_list/info/{no}")), []
        t.updated = max(t.updated or "", find_date(s.get_text(" "), r"更新日[:：]\s*(\d{4})/(\d{1,2})/(\d{1,2})"))
        for tb in s.find_all("table"):
            trs = tb.find_all("tr")
            cur = heads([(c.find("img") or {}).get("alt") if c.find("img") else c.get_text(strip=True) for c in trs[0].find_all(["th", "td"])])
            if not is_head(cur, 25):
                continue
            cat = tb.find_previous(["h2", "h3", "h4"]).get_text(" ", strip=True)
            for tr in trs[1:]:
                c = [x.get_text(" ", strip=True) for x in tr.find_all(["th", "td"])]
                if len(c) != 1 + len(cur):
                    raise ValueError(f"列の数が合いません: {c[0]}")
                out.append((cur, clean_name(c[0]), cat, marks_of(cur, c)))
        return out
    t = Table()
    base, some, okinawa = page(13), {(n, c) for _, n, c, _ in page(22)}, page(47)
    for cur, n, cat, m in base:
        t.add(cur, name=n, cat=cat + ("" if (n, cat) in some else "／一部地域"), marks=m, pref=[-47])
    for cur, n, cat, m in okinawa:
        t.add(cur, name=n, cat=cat, marks=m, pref=[47])
    return t


ALL = {
    **{k: skylark(*v) for k, v in SKYLARK.items()},
    "dennys": dennys, "royalhost": royalhost, "joyfull": joyfull, "sato": sato, "bigboy": bigboy, "bronco": bronco, "sagami": sagami,
    "jollypasta": zensho_like("jolly-pasta", 1), "zetteria": zensho_like("zetteria", 2), "yohei": zensho_like("hanayayohei", 1),
    "katsuan": zensho_like("katsuan", 2), "kyubeiya": zensho_like("kyubeiya", 2), "ichiban": zensho_like("jukusei-ichiban", 1),
    "ringerhut": ringerhut, "hanamaru": hanamaru, "sukesan": sukesan, "katsuya": katsuya, "tenya": tenya, "matsunoya": matsunoya, "kourakuen": kourakuen,
    "gyukaku": colowide("gyukaku", "https://www.gyukaku.ne.jp/allergy/", ""),
    "freshness": colowide("freshness", "https://www.freshnessburger.co.jp/pdf/allergy.pdf", ""),
    "amiyaki": amiyaki, "misdo": misdo, "komeda": komeda, "kappasushi": kappasushi, "yayoiken": yayoiken,
}
