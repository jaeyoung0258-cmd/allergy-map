"""静岡県に店があるチェーンと、地元のお店の公式表を読む（more_sources.py と同じく Table の形にする）。

京昌園と感動の肉と米は、公式の表が画像なので、読み取った中身を tools/copied/ に置いてある。
毎日の更新では、公式ページの画像が差し替わっていないかだけを確かめ、変わっていたら止まって前回のデータを残す。
"""
import hashlib
import json
import os
import re
import time
import unicodedata
import urllib.parse

import pdfplumber

from common import ALIAS, CANON, IGNORED, Table, allergen, clean_name, find_date, get, marks_of, nfkc, pdf_text, squash, sym
from more_sources import empty, heads, is_head, pdf, split_rows, tables, upright
from sources import find_link, soup

ALIAS.update({"Cナッツ": "カシューナッツ", "玉子": "卵", "乳・乳成分": "乳"})
COPIED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "copied")
ALL28 = [a for a in CANON if a not in ("マカダミアナッツ", "ピスタチオ")]      # 2025年までの表示の対象（義務8品目と推奨20品目）
NUTS = ["くるみ", "カシューナッツ", "アーモンド", "マカダミアナッツ", "ピスタチオ"]


def listed(s):
    """「小麦・卵・さば（鯖）」のように品目を並べた文 → 品目の集まり。知らない言葉があれば止める。"""
    out = set()
    s = re.sub(r"\([^()・、]*\)", " ", nfkc(s))         # 「さば（鯖）」の言いかえ。「えび・小麦（大豆・豚肉）」のかっこは、区切りとみなす
    know = lambda w: allergen(w) or IGNORED.get(squash(w)) or ("魚介類" if re.search("魚介|魚肉|魚醤|魚エキス", w) else None)
    ws = [w for w in re.split(r"[・、,，/／()\s]+", s) if w and w not in ("なし", "ー", "-", "該当なし")]
    while ws:
        w = ws.pop(0)
        a = know(w)
        if not a and ws and (a := know(w + ws[0])):        # 「オレン／ジ」のように、マスの中で折り返しているとき
            ws.pop(0)
        if not a and len(w) > 1:                           # マスからはみ出して「オレン」で切れているとき。1つに決まるものだけ
            hit = {know(k) for k in ALIAS if k.startswith(w)}
            a = hit.pop() if len(hit) == 1 else None
        if not a:
            raise ValueError(f"知らない品目です: {w}")
        out.add(a)
    return out


# ---------------------------------------------------------------- 静岡の地元のお店
def dondon(tmp):
    p = pdf(tmp, "dondon", find_link("https://dondon.co.jp/menu/", r"kuroco.*原材料に関する表示"))
    t = Table()
    t.updated = find_date(pdf_text(p), r"(\d{4})年(\d{1,2})月(\d{1,2})日時点")
    with pdfplumber.open(p) as d:                        # ページごとに「季節商品」「定番商品」「添付調味料」に分かれている
        kind = [re.search("季節商品|定番商品|添付調味料", nfkc(x.extract_text() or "")).group() for x in d.pages]
    for pn, _, cur, r in tables(p, 7):
        if clean_name(r[1]):
            t.add(cur, name=clean_name(r[1]), cat=kind[pn - 1], marks=marks_of(cur, r))
    return t


def tenjinya_page(h):
    """商品ページ → (商品名, 種類, 「アレルギー特定原材料」のあとに書かれた文)。書かれていなければ空文字。"""
    s = soup(h)
    path = [clean_name(x.get_text(" ", strip=True)) for x in s.select('[property="itemListElement"]')]
    title, main = s.select_one("h1.menu-title"), s.select_one("div.main")
    if not title or not main:                            # 案内だけのページ
        return ["", "", ""]
    name, text = clean_name(title.get_text(" ", strip=True)), nfkc(main.get_text("\n", strip=True))
    m = re.search(r"アレルギー特定原材料\s*(?:※?\s*\(\)内は特定原材料に準ずるもの)?\s*[:：]?\s*(※なし|[^※]*?)\s*(?:※|サイズ|\Z)", text)
    said = re.sub(r"\s+", " ", m.group(1)) if m else ""
    return [name, path[2] if len(path) > 2 else "", said + ("（8品目のみ）" if said and "8品目のうち" in text else "")]


def tenjinya(tmp):
    """商品ごとのページに書かれている。ページが多いので、前に読んだ分は tools/copied/ に置き、サイトマップの日付が変わったページだけを読み直す。"""
    have = json.load(open(os.path.join(COPIED, "tenjinya.json"), encoding="utf-8")) if os.path.exists(os.path.join(COPIED, "tenjinya.json")) else {}
    mod = dict(re.findall(r"<loc><!\[CDATA\[https://tenjinya\.com/menu/([\w-]+)\]\]></loc>\s*<lastmod><!\[CDATA\[([^\]]+)", get("https://tenjinya.com/sitemap.xml").decode("utf-8")))
    now = list(dict.fromkeys(re.findall(r'href="https://tenjinya\.com/menu/([\w-]+)/?"', get("https://tenjinya.com/menu").decode("utf-8"))))
    t = Table()
    for k in now:
        if k not in have or have[k][0] != mod.get(k):
            have[k] = [mod.get(k)] + tenjinya_page(get("https://tenjinya.com/menu/" + k))
            time.sleep(0.5)
        _, name, kind, said = have[k]
        if not said:
            continue
        short = "（8品目のみ）" in said
        used = set() if said.startswith("※なし") else listed(said.replace("（8品目のみ）", ""))
        t.add(ALL28, name=name, cat=kind, marks={**({a: "不明" for a in ALL28 if a not in CANON[:8]} if short else {}), **{a: "●" for a in used}})
    if os.environ.get("KEEP"):                           # 手元で読み直したときに、置いてある分も新しくする
        json.dump({k: have[k] for k in now}, open(os.path.join(COPIED, "tenjinya.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    return t


def from_copy(cid):
    """読み取って tools/copied に置いてある表。x=読めない品目"""
    d, t = json.load(open(os.path.join(COPIED, cid + ".json"), encoding="utf-8")), Table()
    t.updated, t.fetched = d["updated"], d.get("read", "")
    for r in d["rows"]:
        t.add(d["cov"], name=r["n"], cat=r["c"], memo=r.get("m", ""), marks={**{a: "不明" for a in r.get("x", [])}, **{a: s for s in ("▲", "●") for a in r.get(s, [])}})
    return d, t


def copied(cid, page, same):
    """画像の表。公式ページの画像が、読み取ったときと同じかを確かめてから、読み取ってある中身を使う。"""
    def f(tmp):
        d, t = from_copy(cid)
        if same(get(page).decode("utf-8", "ignore")) != d["images"]:
            raise ValueError("公式の表の画像が変わりました。読み取り直しが必要です")
        return t
    return f


def kept(cid):
    """日本の中からの利用だけを受け付けているサイトの表。毎晩の更新は日本の外で動くので取りに行かず、
    日本のブラウザーで開いて読んだときの中身を使う。アプリには、読んだ日を取り込みの日として出す。"""
    return lambda tmp: from_copy(cid)[1]


def kshoen_images(h):
    return sorted({re.sub(r"-\d+x\d+(?=\.png)", "", os.path.basename(u)) for u in re.findall(r"https://k-shoen\.com/wp-content/uploads/[\w/.-]+?SnapCrab[\w.-]+?\.png", h)})


def niku_images(h):
    """差し替えのたびに画像の置き場所が変わるので、場所と中身の両方で見る。"""
    u = re.search(r'//cdn\.peraichi\.com/userData/[\w-]+/img/([\w-]+)/[^"]*?\.(?:jpe?g|png)', h)
    return [u.group(1), hashlib.sha1(get("https:" + u.group(0))).hexdigest()]


def sumire(tmp):
    p = pdf(tmp, "sumire", find_link("https://y-smile.co.jp/", r"pdf/allergy\d*\.pdf"))
    t, cat = Table(), ""
    m = re.search(r"allergy(\d{4})(\d\d)", find_link("https://y-smile.co.jp/", r"pdf/allergy\d*\.pdf"))
    t.updated = f"{m.group(1)}-{m.group(2)}" if m else ""
    for _, top, cur, r in tables(p, 20):
        none = next(i for i, c in enumerate(top) if squash(c or "") == "無し")
        nm, marks = clean_name(r[1]), marks_of(cur, r)
        cat = clean_name(r[0]) or cat
        if not nm:
            continue
        if bool(marks) == bool(sym(r[none])):            # 「無し」の丸と品目の丸は、どちらか一方だけのはず。合わない行は載せない
            continue
        t.add(cur, name=nm, cat=cat, marks=marks)
    return t


# ---------------------------------------------------------------- 静岡にも店があるチェーン
def onyasai(tmp):
    return colo(pdf(tmp, "onyasai", "https://www.onyasai.com/pdf/allergy.pdf"), r"商品開発部門確認日\s*:\s*(\d{4})/(\d{1,2})/(\d{1,2})")


def tokubei(tmp):
    return colo(pdf(tmp, "tokubei", find_link("https://www.nigirinotokubei.com/", r"/uploads/[0-9a-f]{32}\.pdf")), r"更新日\s*:\s*(\d{4})/(\d{1,2})/(\d{1,2})")


def colo(p, *dates):
    t, cat = Table(), ""
    t.updated = max((f"{y}-{int(m):02}-{int(d):02}" for x in dates for y, m, d in re.findall(x, pdf_text(p, 1, 99))), default="")      # ページごとに日付がちがうので、新しいほう
    for _, cur, r in split_rows(p):
        cat = clean_name(r[1]) or cat
        if clean_name(r[2]):
            t.add(cur, name=clean_name(r[2]), cat=cat, marks=marks_of(cur, r))
    return t


def asakuma(tmp):
    p = pdf(tmp, "asakuma", find_link("https://www.asakuma.co.jp/quality.html", r"images/allergy-\d+\.pdf"))
    t, cat = Table(), ""
    m = re.search(r"(\d{4})年(\d{1,2})月改訂", pdf_text(p))
    t.updated = f"{m.group(1)}-{int(m.group(2)):02}" if m else ""
    for _, _, cur, r in tables(p, 20):
        cat = clean_name(r[0]) or cat
        nm = clean_name(r[1])
        if nm:
            t.add(cur, name=re.sub(r"\s*゙", "", nm), cat=cat + ("／ランチ" if "ランチ" in (r[2] or "") else ""), marks=marks_of(cur, r))
    return t


def ikinari(tmp):
    p = pdf(tmp, "ikinari", find_link("https://ikinaristeak.com/", r"uploads/allergyinfo\.pdf"))
    t = Table()
    t.updated = find_date(pdf_text(p), r"(\d{4})年(\d{1,2})月(\d{1,2})日現在")
    for _, top, cur, r in tables(p, 20):
        nm = re.sub(r"^[12](?=\D)", "", clean_name(r[0]))      # 品名の前の「①」「②」は、産地などの注の番号
        if nm:
            t.add(cur, name=nm, cat=clean_name(top[0]), marks=marks_of(cur, r))
    return t


def toriki(tmp):
    p = pdf(tmp, "toriki", find_link("https://torikizoku.co.jp/menu/", r"toriki_allergie\.pdf"))
    t = Table()
    t.updated = find_date(pdf_text(p), r"更新日\s*:\s*(\d{4})年(\d{1,2})月(\d{1,2})日")
    for _, _, cur, r in tables(p, 20):
        k = min(cur)
        nm = clean_name(r[k - 1])
        if not nm or re.search("メニュー名", nm) or sum(len(v) > 3 for v in marks_of(cur, r).values()) > 3:      # 見出しと、英語の見出し
            continue
        t.add(cur, name=re.sub(r"(?<=[ぁ-んァ-ヶ一-龠])[A-Z][\w()\s]*$", "", nm), cat=clean_name(r[k - 2]) if k > 1 else "たれ・塩", marks=marks_of(cur, r), note=clean_name(r[-1]))
    return t


def anrakutei(tmp):
    """献立の種類ごとに17のPDFに分かれている。「※小麦由来原料」のような説明の列は、品目の列ではないので外す。"""
    page = "https://anrakutei.jp/allergy/"
    t, seen = Table(), set()
    for a in soup(get(page)).find_all("a", href=True):
        url = urllib.parse.urljoin(page, a["href"])
        if "/pdf/allergy/" not in url or url in seen:
            continue
        seen.add(url)
        title = clean_name(a.get_text(" ", strip=True))
        p = pdf(tmp, "anrakutei_" + os.path.basename(url)[:-4], url)
        time.sleep(0.3)
        t.updated = max(t.updated, find_date(pdf_text(p), r"(\d{4})/(\d{1,2})/(\d{1,2})\s*改訂"))
        with pdfplumber.open(p) as d:
            for pg in d.pages:
                words = pg.extract_words()
                for box in pg.find_tables():
                    cur, part, top = None, "", ""
                    for r, line in zip(box.extract(), box.rows):
                        m = heads(["" if "由来" in (c or "") else c for c in r])
                        if is_head(m, 20):
                            cur = m
                        elif cur and clean_name(r[0]):
                            if not re.search(r"\d", r[1] or ""):      # 小見出しの行には、エネルギーの数字がない
                                part = clean_name("".join(c or "" for c in r))
                                continue
                            nm, _, more = clean_name(r[0]).partition("※アレルゲンに")      # 欄のないナッツは、分かったものだけ品名に書かれている
                            c = line.cells[0]                        # 字下げしてある行は、上のおこさまセットの中身
                            x = min((w["x0"] for w in words if c and c[0] <= w["x0"] < c[2] and c[1] <= (w["top"] + w["bottom"]) / 2 < c[3]), default=0)
                            if not c or x < c[0] + 8:
                                top = nm
                            elif re.match("おこさま|お子様", top):
                                nm += "(おこさまセットの中身)"
                            t.add(cur, name=nm, cat=title, part=part, marks={**marks_of(cur, r), **{a: "○" for a in listed(more.split("を含")[0])}})
    return t


def akakara(tmp):
    """店によって表が分かれているので、浜松初生店・東静岡駅南店の表を読む。"""
    top = "https://akakara.jp/pages/allergy_rc"
    hrefs = {a.get_text(strip=True): a["href"] for a in soup(get(top)).find_all("a", href=True) if "/pages/allergy_" in a["href"]}
    url = hrefs["浜松初生店"]
    if url != hrefs["東静岡駅南店"]:
        raise ValueError("静岡の2店で表が分かれました")
    s = soup(get(urllib.parse.urljoin(top, url)))
    t, cov = Table(), [a for a in CANON[:8]]
    if "8品目" not in nfkc(s.get_text()):
        raise ValueError("公開されている品目の数が変わりました")
    m = re.search(r"_(\d{4})(\d\d)$", url)
    t.updated = f"{m.group(1)}-{m.group(2)}" if m else ""
    cat = ""
    for sec in s.select(".shopify-section--tabs"):       # 見出しのない続きは、前の見出しの分
        h = sec.select_one(".section-header")
        cat = clean_name(h.get_text(" ", strip=True)).strip("【】") if h else cat
        box = sec.find("x-tabs")
        names, panels = box.find_all("button", {"role": "tab"}), box.find_all("div", {"role": "tabpanel"})
        if len(names) != len(panels):
            raise ValueError(f"{cat} の品名と品目の数が合いません")
        for b, q in zip(names, panels):
            t.add(cov, name=clean_name(b.get_text(" ", strip=True)), cat=cat, marks={x: "●" for x in listed(q.get_text(" ", strip=True))})
    return t


def hakkenden(tmp):
    s = soup(get("https://www.marche.co.jp/special_contents/allergen/hakkenden.html"))
    names = [allergen(unicodedata.normalize("NFKC", b.get_text("", strip=True))) or IGNORED.get(squash(b.get_text("", strip=True))) for b in s.find_all("button", id=re.compile(r"^[12]\d\d$"))]
    if None in names:
        raise ValueError(f"知らない品目があります: {names}")
    t = Table()
    for tb in s.select("div.filter_tables.pc table"):
        cat = clean_name(tb.find("th").get_text(" ", strip=True))
        for tr in tb.select("tr.alltr"):
            t.add([a for a in CANON if a in names], name=clean_name(tr.select_one(".name").get_text(" ", strip=True)), cat=cat,
                  marks={a: "●" for d in tr.select(".aller > div") for a in listed(d.get_text(strip=True))})
    return t


def monteroza(no, brand):
    """公式ページに、検索用の一覧（品名と含まれる品目）がそのまま入っている。"""
    def f(tmp):
        h = get(f"https://monteroza.net/allergy/{no}").decode("utf-8")
        d = json.loads(re.search(r'(?s)<script type="application/ld\+json">(.*?)</script>', h).group(1))
        if d["about"]["name"] != brand:
            raise ValueError(f"{brand} のページではありません: {d['about']['name']}")
        t = Table()
        for x in d["hasMenuSection"]["hasMenuItem"]:
            m = re.fullmatch(r"含まれるアレルギー物質:\s*(.+)", x["description"])
            if not m and "9品目)は含まれません" not in nfkc(x["description"]):
                continue                                 # 「※※※」（調達のつど変わるので表示できない）など
            t.add(CANON[:9], name=clean_name(x["name"]), cat="", marks={a: "●" for a in listed(m.group(1))} if m else {})
        return t
    return f


def shiroku(tmp):
    """おひつごはん四六時中の、店をしぼらない表（店内飲食）。9品目は印で、ほかの品目は右の列に言葉で書かれている。"""
    p = pdf(tmp, "shiroku", find_link("https://www.aeoneaheart.co.jp/special/ohitsu_allergy/", "店内飲食"))
    t, cat = Table(), ""
    t.updated = find_date(pdf_text(p), r"(\d{4})年(\d{1,2})月(\d{1,2})日現在")
    for _, _, cur, r in tables(p, 7):
        nm = clean_name(r[0])
        if nm.startswith("【") and empty(r[1:]):
            cat = nm.strip("【】")
        elif nm:
            t.add(ALL28, name=nm, cat=cat, marks={**marks_of(cur, r), **{a: "●" for a in listed(r[max(cur) + 1])}})
    # 料理の印に入っていない、だし・たれ・小鉢などは、はじめの「メニュー内容について」に文で書かれている
    notes = re.findall(r"^\s*(\S+?)\((?:[\d.]+)(?:g|ml|cc)(?:あたり)?\)\s*アレルゲン\s*:\s*(\S+)", nfkc(pdf_text(p)), re.M)
    if not {"白だし", "おひつのたれ", "醤油"} <= {n for n, _ in notes}:
        raise ValueError(f"だしとたれの表示が読めません: {notes}")
    for n, al in notes:
        t.add(ALL28, name=n, cat="別に付くもの", marks={a: "●" for a in listed(al)})
    return add_side(t, {"4": "お浸し$"})


def add_side(t, notes):
    """「※注4 季節の小鉢は含まれておりません」のように、付いてくる小鉢が料理の印に入っていないときは、小鉢の分の印も足す。notes = {注の番号: 小鉢の名前の型}"""
    for k, pat in notes.items():
        side = {a: "●" for r in t.rows if re.search(pat, r["name"]) for a, v in r["marks"].items() if v == "●"}
        if not side:
            raise ValueError(f"小鉢の表示が読めません: {pat}")
        for r in t.rows:
            if f"※注{k}" in r["name"]:
                r["marks"] = {**side, **r["marks"]}
    return t


def br31(tmp):
    """店ですくったり作ったりするものは、器具が共用。アレルギーのある人には、カップとアイスケーキだけを売ると書かれている。"""
    s = soup(get("https://www.br31.jp/contents/calorieallergy/"))
    text = nfkc(s.get_text(" ", strip=True))
    never = re.search(r"弊社で使用していない「(.+?)」", text)
    if not never or "サーティワンカップのみ" not in text or "31デコケーキを除く" not in text:
        raise ValueError("アレルギーのある人への販売の決まりが変わりました")
    share = [a for a in CANON if a not in listed(never.group(1)) and a != "ピスタチオ"]
    t = Table()
    for tb in s.find_all("table"):
        titles = [clean_name(x.get_text(" ", strip=True)) for x in tb.find_parents(class_=re.compile("^ca(Sub)?ListLine$"))]
        heads_ = [clean_name(x.find(class_=re.compile("Title")).get_text(" ", strip=True)) for x in tb.find_parents(class_=re.compile("^ca(Sub)?ListLine$"))]
        cat = "／".join(reversed(heads_)) or titles[0]
        for tr in tb.find_all("tr")[1:]:
            c = [nfkc(x.get_text(" ", strip=True)) for x in tr.find_all(["th", "td"])]
            nm = clean_name(c[0])
            used = listed(c[1].split("※")[0])
            marks = {a: "●" for a in used}
            if "ナッツ類を使用" in c[1] and not used & set(NUTS):      # 表示の対象ではないナッツ。どれかは書かれていない
                marks.update({a: "不明" for a in NUTS})
            packed = "サーティワンカップ" in cat or ("アイスクリームケーキ" in cat and "31デコケーキ" not in nm)
            if not packed:
                marks = {**{a: "△" for a in share}, **marks}
            t.add([a for a in CANON if a != "ピスタチオ"], name=nm, cat=cat, marks=marks)
    return t


ALL = {
    "dondon": dondon, "tenjinya": tenjinya, "kshoen": copied("kshoen", "https://k-shoen.com/menu/%E3%82%A2%E3%83%AC%E3%83%AB%E3%82%AE%E3%83%BC%E8%A1%A8%E7%A4%BA/", kshoen_images),
    "nikukome": copied("nikukome", "https://6a6ud.hp.peraichi.com/", niku_images), "sumire": sumire, "toriki": toriki, "hakkenden": hakkenden, "asakuma": asakuma, "ikinari": ikinari,
    "anrakutei": anrakutei, "onyasai": onyasai, "akakara": akakara, "tokubei": tokubei,
    "uotami": monteroza("802", "魚民"), "shirokiya": monteroza("801", "白木屋"), "warawara": monteroza("815", "笑笑"), "ginji": monteroza("855", "目利きの銀次"),
    "yamauchi": monteroza("859", "山内農場"), "sennen": monteroza("832", "千年の宴"), "fukufuku": monteroza("840", "福福屋"), "shiroku": shiroku, "br31": br31,
}
