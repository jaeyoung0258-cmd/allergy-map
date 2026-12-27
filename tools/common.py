"""アレルゲン名の正規化と、取得・PDF読み取りの共通処理。"""
import collections
import os
import re
import time
import unicodedata

import pdfplumber
import requests

# 食品表示基準の対象29品目（2026年4月時点：義務9 + 推奨20）。並びは画面の並びと同じ
CANON = ["卵", "乳", "小麦", "そば", "落花生", "えび", "かに", "くるみ", "カシューナッツ",
         "アーモンド", "マカダミアナッツ", "ピスタチオ",
         "ごま", "大豆", "牛肉", "鶏肉", "豚肉", "さけ", "さば", "いか", "いくら", "あわび",
         "オレンジ", "キウイフルーツ", "バナナ", "もも", "りんご", "やまいも", "ゼラチン"]

ALIAS = {a: a for a in CANON}
ALIAS.update({
    "たまご": "卵", "玉子": "卵", "鶏卵": "卵", "乳成分": "乳", "乳製品": "乳", "牛乳": "乳", "ソバ": "そば", "蕎麦": "そば",
    "ピーナッツ": "落花生", "落花生ピーナッツ": "落花生", "落花生ピーナツ": "落花生", "ピーナツ": "落花生",
    "エビ": "えび", "海老": "えび", "カニ": "かに", "蟹": "かに", "クルミ": "くるみ", "胡桃": "くるみ",
    "カシューナツ": "カシューナッツ", "マカデミアナッツ": "マカダミアナッツ", "マカダミア": "マカダミアナッツ",
    "ゴマ": "ごま", "胡麻": "ごま", "サケ": "さけ", "鮭": "さけ", "サバ": "さば", "鯖": "さば", "イカ": "いか", "イクラ": "いくら",
    "アワビ": "あわび", "鮑": "あわび", "キウイ": "キウイフルーツ", "キウィ": "キウイフルーツ", "キウィフルーツ": "キウイフルーツ",
    "モモ": "もも", "桃": "もも", "リンゴ": "りんご", "山芋": "やまいも", "ヤマイモ": "やまいも", "山いも": "やまいも",
})
IGNORED = {"魚介類": "魚介類", "まつたけ": "まつたけ", "松茸": "まつたけ", "マツタケ": "まつたけ"}
DASH = set("-ー－―−–—‐ｰ×")

SEEN = []                                               # いま読んでいるチェーンで開いたもの（URL・種類・先頭の5バイト）。update.py が「公式の表」のリンクに使う
session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0 (compatible; allergy-map-family-app/0.1)", "Accept-Language": "ja"})


def get(url, path=None, tries=3, **kw):
    """取得して中身(bytes)を返す。pathを渡すとファイルにも残す。"""
    err = None
    for n in range(tries):
        try:
            r = session.get(url, timeout=60, **kw)
            r.raise_for_status()
            SEEN.append((url, (r.headers.get("content-type") or "").split(";")[0].strip().lower(), bytes(r.content[:5])))
            if path:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                open(path, "wb").write(r.content)
            return r.content
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(3 * (n + 1))
    raise RuntimeError(f"{url} を取得できません: {err}")


# PDFの文字が、部首用の文字や中国の字体になっていることがあるので、日本の字に直す
GLYPH = str.maketrans("⻘⻄⻑⻨⻝⻩⻤⻁⻭⻲⻯⺟⺠戶黑内⻬黃麥溫鷄戾呂",
                      "青西長麦食黄鬼虎歯亀竜母民戸黒内斉黄麦温鶏戻呂")


def nfkc(s):
    return unicodedata.normalize("NFKC", s or "").translate(GLYPH)


def squash(s):
    """見出し用：縦書きの改行や括弧を取り除いて1語にする。"""
    s = nfkc(s).replace("|", "ー")
    for ch in "ｰ―‐−":
        s = s.replace(ch, "ー")
    return re.sub(r"[\s()（）\[\]「」【】・,、.／/※*:：]", "", s)


def allergen(s):
    q = squash(s)
    return ALIAS.get(q) or ALIAS.get(q.replace("-", "ー"))


def clean_name(s):
    s = re.sub(r"\s*\n\s*", "", nfkc(s))
    return re.sub(r"\s+", " ", s).strip()


def sym(s):
    """セルの記号。横棒や空欄は「使っていない」なので空文字にする。"""
    s = re.sub(r"\s", "", nfkc(s)).replace("〇", "○").replace("◯", "○")
    return "" if all(ch in DASH for ch in s) else s


def header_map(row):
    """見出し行なら {列番号: 品目名}。"""
    m = {}
    for i, c in enumerate(row):
        if c:
            a = allergen(c) or IGNORED.get(squash(c))
            if a:
                m[i] = a
    return m


def is_header(m, n=20):
    return sum(1 for v in m.values() if v in CANON) >= n


def covered(cur):
    return [a for a in CANON if a in cur.values()]


class Row(list):
    """表の1行。bare は、印の欄が全部空のままで、「使っていない」とも書かれていない行（書きもれ）。"""
    bare = False

    def __getitem__(self, k):
        v = super().__getitem__(k)
        if isinstance(k, slice):
            v = Row(v)
            v.bare = self.bare
        return v


NONE = {"無", "なし", "無し", "該当なし", "アレルゲンなし"}


def fill(out):
    """[(見出しの行, 列対応, 行)] の空のままの欄を見分ける。「使っていない」を － や × で書いている表なら、空の欄は書きもれなので「空欄」（情報なし）にする。
    「無」の欄がある表で、「無」にもほかの欄にも印のない行も、書きもれとみなす。"""
    own = lambda cur, r: [i for i in cur if i < len(r) and r[i] is not None]
    seen = collections.Counter(nfkc(r[i]).strip() for _, cur, r in out if any(r[i].strip() for i in own(cur, r)) for i in own(cur, r))
    n = sum(seen.values())
    sign = n >= 56 and (seen[""] <= n * .03 or seen[""] <= n * .07 and max((v for k, v in seen.items() if k), default=0) >= n * .5)
    for top, cur, r in out:
        v, mine = Row(r), own(cur, r)
        some = any(r[i].strip() for i in mine)
        none = next((i for i, c in enumerate(top) if squash(c or "") in NONE), None)
        if sign and some:
            for i in mine:
                if not r[i].strip():
                    v[i] = "空欄"
        elif mine and not some and (sign or none is not None and not (r[none] or "").strip()):
            v.bare = True
        yield top, cur, v


def marks_of(cur, row):
    """1行分の記号。セルがつながっていて読めない所は「?結合」にして、使っていない扱い（○）にならないようにする。"""
    if getattr(row, "bare", False):
        return {a: "空欄" for a in cur.values()}
    out = {}
    for i, a in cur.items():
        v = "?結合" if i >= len(row) or row[i] is None else sym(row[i])
        if v:
            out[a] = v
    return out


def grid(path, pages=None):
    """罫線つきPDF表を (ページ番号, 列対応, 行) で返す。見出しは表ごとに読む。"""
    with pdfplumber.open(path) as pdf:
        for i, pg in enumerate(pdf.pages, 1):
            if pages and i not in pages:
                continue
            out = []
            for t in pg.extract_tables():
                cur = top = None
                for r in t:
                    m = header_map(r)
                    if is_header(m):
                        cur, top = m, r
                    elif cur:
                        out.append((top, cur, r))
            for _, cur, r in fill(out):
                yield i, cur, r


def pdf_text(path, first=1, last=1):
    with pdfplumber.open(path) as pdf:
        return "\n".join(nfkc(p.extract_text() or "") for p in pdf.pages[first - 1:last])


def find_date(text, *pats):
    for p in pats:
        m = re.search(p, nfkc(text))
        if m:
            return "%04d-%02d-%02d" % tuple(int(x) for x in m.groups())
    return ""


class Table:
    """1チェーン分の公式表。行を足しながら、品目の並びが途中で変わっていないか確かめる。"""

    def __init__(self):
        self.rows, self.cov, self.updated, self.fetched = [], None, "", ""     # fetched は、今日より前に読んだ中身を使うときだけ

    def add(self, cur_or_cov, **row):
        cv = covered(cur_or_cov) if isinstance(cur_or_cov, dict) else list(cur_or_cov)
        if self.cov is None:
            self.cov = cv
        elif self.cov != cv:
            raise ValueError(f"品目の並びが途中で変わりました: {row.get('name')}")
        self.rows.append(row)
