"""公式の表（sources.py の Table）を、アプリが読む形にまとめる。

1品 = {n:名前, g:区分, u:使用ビット, p:{理由:ビット}, x:情報なしビット, t:タグ, a:配慮メニュー, w:[[付いてくるソース, 使用ビット]], r:[売っている都道府県番号]}
  区分  m=食事 s=サイド k=おこさま w=デザート d=ドリンク c=ソース・調味料
  理由  L=製造ラインを共有 O=揚げ油を共用 o=揚げ油を共用の可能性 T=調理器具を共用 S=工場や店内で触れる可能性
        F=揚げ油の原料 Q=原料に混ざっている可能性 N=そばと同じ湯・器具 G=種類のわからない魚介
        D=公式の表の中で印が食いちがっている Y=公式の表が古い V=名前にナッツとあるが、どのナッツか書かれていない
"""
import collections
import functools
import json
import operator
import re

import extra
import more
import wide
from common import CANON

BIT = {a: 1 << i for i, a in enumerate(CANON)}
ALL = (1 << len(CANON)) - 1
SEAFOOD = sum(BIT[a] for a in ("えび", "かに", "いか", "さけ", "さば", "いくら", "あわび"))

# 公式の記号 → 意味（U=使用）。ここに無い記号が出たら「情報なし」に倒し、○にはしない
SYMBOLS = {
    "sushiro": {"●": "U", "○": "L"},
    "hamazushi": {"●": "U", "△": "L"},
    "kurasushi": {"●": "U", "▲": "L"},
    "mcdonalds": {"●": "U", "○": "F", "▲": "S"},
    "mos": {"●": "U", "◇": "L", "△": "O", "▽": "T"},
    "kfc": {"●": "U", "▲": "L", "◆": "U"},
    "sawayaka": {"●": "U"},
    "saizeriya": {"●": "U", "▲": "U"},          # ▲は水牛の乳。乳として扱う
    "gusto": {"●": "U"},
    "cocos": {"●": "U", "△": "L"},
    "bikkuri": {"●": "U", "△": "L", "※": "S"},
    "sukiya": {"●": "U", "△": "L"},
    "nakau": {"●": "U", "△": "L"},
    "yoshinoya": {"○": "U", "▲": "Q"},
    "matsuya": {"○": "U", "△": "L"},
    "marugame": {"●": "U", "◆": "Q"},
    "gomihattin": {"●": "U", "△": "L"},
    "cocoichi": {"●": "U", "○": "U", "◎": "U", "▲": "L"},   # ○◎はカレーソースの原材料
}

MIX = "調理中に混ざることあり"

META = [
    # id, 店名, 地図に出す短い名前, ジャンル, 公式ページ, 揚げ油(1=公式に共用と明記 2=明記なし 0=表に印あり),
    # 注意書き [短い見出し(11字まで), くわしい説明, (その品目を選んだときだけ出す場合)]
    #   公式の注意書きから、判定に入っていないものと、店内で混ざる可能性を書く。画面には大事な順に2つまで見出しが出る
    ("sawayaka", "さわやか", "さわやか", "f", "https://www.genkotsu-hb.com/arellgen", 1,
     [["ソースなしの表示", "ハンバーグやステーキは、ソースをかけない場合の表示です。付いてくるソースは名前の下に出しています。"],
      ["油と器具は共用", "揚げ油は小麦・卵・乳・えびなどを使う料理と共用で、炭焼きの機器や器具、食材の保管場所も共用です。"],
      ["混ざる可能性は非公表", "工場や店内で混ざる可能性の印は、公式の表にありません。"]]),
    ("saizeriya", "サイゼリヤ", "サイゼリヤ", "f", "https://allergy.saizeriya.co.jp/", 2,
     [["器具は共用", "食器や調理器具は共用で、調理や盛り付けのときに少し混ざることがあります。"],
      ["混ざる可能性は非公表", "工場や店内で混ざる可能性の印は、公式の表にありません。"]]),
    ("gusto", "ガスト", "ガスト", "f", "https://allergy.skylark.co.jp/chart?brand=010016&shop=&usage=1&tab=allergy", 1,
     [["ソースと醤油は別", "選べるソース・ドレッシング・小鉢や、卓上の醤油などは、各メニューの表示に入っていません。"],
      ["油・器具・衣は共用", "調理器具、食器、揚げ油、揚げ物の衣、食材の保管場所は共用です。ハンバーグはどれも同じ設備で作っています。"],
      ["混ざる可能性は非公表", "工場や店内で混ざる可能性の印は、公式の表にありません。"],
      ["公開は9品目だけ", "公開されているのは、表示が義務の9品目だけです。"],
      ["海産物にえび・かに", "一部の海産物は、とり方や共生が理由で、えび・かにが混ざることがあります。", ["えび", "かに"]]]),
    ("cocos", "ココス", "ココス", "f", "https://www.cocos-jpn.co.jp/tabel/", 1,
     [["ソースなどは別", "ソース・ライス・スープなどを除いた表示のメニューがあります。名前の（　）を確認してください。"],
      ["油と器具は共用", "加工や調理の装置・器具と揚げ油は、アレルギー品目を使う料理と共用です。"]]),
    ("bikkuri", "びっくりドンキー", "びっくりドンキー", "f", "https://www.bikkuri-donkey.com/producing/", 0,
     [[MIX, "調理や提供のときに、偶然混ざる可能性があります。機材や揚げ油から混ざる可能性があるものは「注意」にしています。"]]),
    ("sushiro", "スシロー", "スシロー", "s", "https://www.akindo-sushiro.co.jp/menu/allergy.html", 2,
     [["醤油や甘だれは別", "卓上の醤油や甘だれは、公式の表に載っていません。醤油はふつう小麦と大豆が原料です。"],
      [MIX, "店内の調理や盛り付けで、表にない品目が混ざる可能性があります。"],
      ["海産物にえび・かに", "一部の海産物は、とり方や共生が理由で、えび・かにが混ざることがあります。", ["えび", "かに"]]]),
    ("hamazushi", "はま寿司", "はま寿司", "s", "https://www.hama-sushi.co.jp/menu/allergen/", 1,
     [["醤油などは別", "醤油などは各メニューの表示に入っていません。「ソース・調味料」に分けて載せています。"],
      ["油と器具は共用", "包丁・まな板・手袋などの器具と食器、揚げ油は共用です。"],
      ["海産物にえび・かに", "一部の海産物は、とり方や共生が理由で、えび・かにが混ざることがあります。", ["えび", "かに"]]]),
    ("kurasushi", "くら寿司", "くら寿司", "s", "https://www.kurasushi.co.jp/menu/", 2,
     [["醤油や甘だれは別", "醤油や甘だれは「ソース・調味料」に分けて載せています。"],
      [MIX, "加工センターや店内で多くの商品を扱うため、ほかの食材が混ざったり付いたりすることがあります。"]]),
    ("mcdonalds", "マクドナルド", "マクドナルド", "b", "https://www.mcdonalds.co.jp/products/allergy_check/", 0,
     [["付属のソースは別", "ナゲットのソースやドレッシングは「ソース・調味料」に分けて載せています。"],
      [MIX, "店内の調理で、ほかの商品のアレルギー品目に触れることがあります。共有や接触があると公表されているものは「注意」にしています。"]]),
    ("mos", "モスバーガー", "モス", "b", "https://www.mos.jp/menu/allergy/", 0,
     [["付属のソースは別", "ドレッシングやナゲットのソースなどは「ソース・調味料」に分けて載せています。"],
      [MIX, "使っていない食材が、工場や店内で付いたり混ざったりすることがあります。"]]),
    ("kfc", "ケンタッキー", "KFC", "b", "https://www.kfc.co.jp/food-information", 1,
     [["油と器具は共用", "店内の調理機器・器具・揚げ油は共用で、使い分けていません。"],
      ["付属のソースは別", "ソースやシロップは「ソース・調味料」に分けて載せています。"]]),
    ("sukiya", "すき家", "すき家", "d", "https://images.zensho.co.jp/materials/sukiya/allergen/allergen.pdf", 2,
     [["器具は共用", "店内の調理器具や設備は共用のことがあり、混ざる可能性があります。"],
      ["調味料は別", "ドレッシングや卓上の調味料は「ソース・調味料」に分けて載せています。"]]),
    ("yoshinoya", "吉野家", "吉野家", "d", "https://www.yoshinoya.com/pdf/allergy/", 1,
     [["調味料は別", "好みで使う調味料は、各メニューの表示に入っていません。「ソース・調味料」に分けて載せています。"],
      ["揚げ油は共用", "揚げ物はすべて同じフライヤーで揚げています。ほかの料理も、調理中に混ざる可能性があります。"],
      ["工場での混入は非公表", "工場で混ざる可能性の印は、公式の表にありません。"]]),
    ("matsuya", "松屋", "松屋", "d", "https://www.matsuyafoods.co.jp/matsuya/safety/allergen.html", 2,
     [["たれや調味料は別", "卓上のたれやドレッシングは「ソース・調味料」に分けて載せています。使う前に見てください。"],
      [MIX, "調理中に混ざることをすべては防げない、と公表されています。"]]),
    ("nakau", "なか卯", "なか卯", "d", "https://images.zensho.co.jp/materials/nakau/allergen/allergen.pdf", 1,
     [["油と器具は共用", "揚げ油は共用で、店内の調理器具や設備も共用のことがあります。"],
      ["うどんとそばは同じ湯", "うどんとそばは同じ湯でゆでています。", ["そば"]]]),
    ("marugame", "丸亀製麺", "丸亀製麺", "d", "https://jp.marugame.com/menu/allergic/", 1,
     [["天かすや薬味は別", "天かすや薬味は「ソース・調味料」に分けて載せています。天かすには、天ぷらやフライに使う品目がすべて入っています。"],
      ["油と器具は共用", "揚げ物は同じフライヤーで揚げています。店内や工場の器具・設備も共用のことがあります。"],
      ["混ざる可能性は非公表", "工場や店内で混ざる可能性の印は、公式の表にほとんどありません。"]]),
    ("cocoichi", "CoCo壱番屋", "ココイチ", "d", "https://www.ichibanya.co.jp/menu/pdf/allergy.pdf", 1,
     [["ポークソースの表示", "カレーは、ポークソースを使ったときの表示です。ソースを変えると内容も変わります。"],
      ["油と器具は共用", "揚げ物はすべて同じ油で揚げています。店内の器具や機材、手を通して混ざる可能性もあります。"],
      ["ドレッシング等は別", "ドレッシングやウスターソースを含まない表示のメニューがあります。「ソース・調味料」に分けて載せています。"]]),
    ("gomihattin", "五味八珍", "五味八珍", "d", "https://gomihattin.co.jp/allergy/", 1,
     [["油と器具は共用", "アレルギー品目を使う料理と同じ調理器具や揚げ油で調理することがあり、混ざる可能性があります。"]]),
]

FRY = re.compile(
    r"フライ(?!パン|ドにんにく|ドガーリック)|から揚|唐揚|からあげ|竜田|天ぷら|かき揚|天丼|[びかじりわ]天(?!然|身)|天盛|"
    r"カツ(?!オ)|かつ(?!お|ぶし|節)|コロッケ|ココロッケ|ナゲット|フリッター|ザンギ|オニオンリング|オニポテ|"
    r"(?<!スイート)(?<!ジャーマン)(?<!マッシュ)ポテト(?!サラダ|ソース|のグリル)|揚げた[こい]|揚げあん|春巻|チュロス|ころチキン|くらチキ|ポップコーンシュリンプ|"
    r"シュリンプ|クリスピー|テンダー|鶏から|カレーパン|とろ~りたま|たまフライ")
NOODLE = re.compile(r"うどん|ラーメン|らーめん|らぁめん|麺|パスタ")
SUSHI = {"sushiro", "hamazushi", "kurasushi", "totoya", "kappasushi"}
SOBA_SHARED = {"nakau", "hamazushi", "gusto"} | more.NOODLE_SOBA | extra.NOODLE_SOBA | wide.NOODLE_SOBA      # 公式に「そばと同じ湯・器具」と書いているチェーン


more.CHAINS.update(extra.CHAINS)
more.CHAINS.update(wide.CHAINS)
for _id, _c in more.CHAINS.items():
    META.append((_id, *_c["meta"]))
    SYMBOLS[_id] = _c["sym"]


def drop_paren_en(s):
    s = re.sub(r"\s*/\s*[〈(<]?[A-Za-z].*$", "", s)
    return re.sub(r"※.*$", "", s).strip()


# ---- 地域限定の品。都道府県番号の並びにして、その地域の店を開いたときだけ出す（負の数は「そこ以外」） ----
AREA = {"北海道": [1], "東北": [2, 3, 4, 5, 6, 7], "新潟": [15], "栃木": [9], "関西": [25, 26, 27, 28, 29, 30], "四国": [36, 37, 38, 39], "中国地方": [31, 32, 33, 34, 35],
        "九州": [40, 41, 42, 43, 44, 45, 46], "沖縄": [47], "東海3県": [21, 23, 24],
        # 東西の境は公表されていないので、中部は西に入れておく（静岡・長野・山梨・新潟は東）
        "東日本": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 19, 20, 22], "西日本": [16, 17, 18, 21, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39,
                                                                                    40, 41, 42, 43, 44, 45, 46, 47]}
AREAS = "|".join(AREA)
LIMIT = re.compile(rf"^\(?((?:{AREAS})(?:・(?:{AREAS}))*)(限定|以外)\)?\s*")


def region(n):
    """「関西・四国限定」などを品名から外し、(品名, 都道府県番号の並び, 表示用の言葉) を返す。"""
    m = LIMIT.match(n)
    if not m:
        return n, [], ""
    pref = sorted(p for a in m.group(1).split("・") for p in AREA[a])
    if m.group(2) == "以外":
        return n[m.end():], [-p for p in pref], ""
    return n[m.end():], pref, m.group(1) + "限定"


# ---- チェーンごとの整理。戻り値 (区分, 名前, タグ, 配慮, 大きさ, 揚げもの, 地域) の先頭から必要な分 / None=載せない --------


def g_sushiro(r, i, rows):
    if r["cat"] == "スシロー市場":                        # 持ち帰りの通販
        return None
    n, pref, area = region(r["name"])
    if n in ("ケチャップ", "国産 本わさび", "大根おろし", "カットレモン") or re.search("ソース$|タレ$|だれ$|マヨネーズ$|塩$", n) and r["cat"] == "サイド":
        return "c", n, "", 0
    return {"寿司": "m", "サイド": "s", "デザート": "w", "ドリンク": "d", "その他": "c"}[r["cat"]], n, area, 0, "", 0, pref


def g_hamazushi(r, i, rows):
    c = r["cat"]
    n, pref, tag = region(r["name"])
    m = re.match(r"^\(([^)]*)\)", n)
    if m:
        if "一部店舗" in m.group(1):
            tag = "一部店舗"
        elif "限定" in m.group(1) or "以外" in m.group(1):
            return None                                  # どこの店の品かが読み取れない
        n = n[m.end():]
    if "朝食" in c:
        tag = "朝"
    if "はまっこ" in n and "ドリンク除く" not in n:         # 飲みものちがいの同じセット
        return None
    g = ("c" if "調味料" in c else "d" if re.search("ドリンク|アルコール|はまカフェ", c) else "w" if "デザート" in c
         else "k" if "はまっこ" in c else "s" if "サイド" in c else "m")
    return g, n, tag, 0, "", 0, pref


def g_kurasushi(r, i, rows):
    c, n = r["cat"], r["name"]
    if c == "その他":
        return ("w" if re.search("クッキー|せんべい|グミ", n) else "d" if n == "粉末緑茶" else "c"), n, "", 0
    if c != "サイドメニュー":
        return "m", n, "", 0
    names = [x["name"] for x in rows if x["cat"] == "サイドメニュー"]
    k, w0, d0 = names.index(n), names.index("揚げたい焼き"), names.index("宇治抹茶入り緑茶")
    n2 = re.sub(r"^【(ランチ|くらのお魚だけシリーズ|世界のメニュー|健康ミニカップ|食後の一皿)】\s*", "", n)
    if k >= d0:
        return "d", n2, "", 0
    if k >= w0:
        return "w", n2, "", 0
    return ("m" if n.startswith("【ランチ】") else "s"), n2, ("ランチ" if n.startswith("【ランチ】") else ""), 0


def g_mcdonalds(r, i, rows):
    n = r["name"]
    if r["cat"] in ("ドリンク", "バリスタ"):
        return "d", n, "", 0
    if re.search(r"ソース$|ケチャップ|ドレッシング|シロップ$|バターパット|ジャム$|クリーマー|シュガー", n):
        return "c", n, "", 0
    if r["cat"] == "サイド":
        if re.search("パイ|フルーリー|パンケーキ|クリーム|ソフトツイスト", n) and "ビーフシチュー" not in n:
            return "w", n, "", 0
        return "s", n, "", 0
    return "m", n, "", 0


def g_mos(r, i, rows):
    c, n = r["cat"], drop_paren_en(r["name"])
    if (re.search(r"(ソース(\(.*\))?|ドレッシング(<.*>)?|ハラペーニョ|シロップ|シュガー|フレッシュ|バター|ジャム)$|^トマトケチャップ", n)
            and not re.search("サラダ|バーガー|ケーキ|サンド|ロール|プレート", n)):
        return "c", n, "", 0
    if "低アレルゲン" in c:
        return "m", n, "", 1
    tag = "朝" if "朝モス" in c else "夜" if "夜モス" in c else "一部店舗" if "店舗限定" in c else "金曜" if "金曜" in c else ""
    g = ("k" if "ワイワイ" in c else "d" if "ドリンク" in c else "w" if "デザート" in c else "s" if re.search("サイド|スープ", c) else "m")
    return g, n, tag, 0


def g_kfc(r, i, rows):
    n, tag = r["name"], ""
    if "(限定店舗)" in n:
        n, tag = n.replace("(限定店舗)", ""), "一部店舗"
    if re.match(r"^\(.*\)$", n) or re.search("コーヒーフレッシュ|シロップ|シュガー", n):
        return "c", re.sub(r"^\((.*)\)$", r"\1", n), tag, 0
    if re.search("コーラ|ジンジャーエール|ソーダ|なっちゃん|茶|ティー|コーヒー", n):
        return "d", n, tag, 0
    if re.search("月見パイ|チョコパイ|ケーキ", n):
        return "w", n, tag, 0
    if re.search("ポテト|コールスロー|ビスケット|グラタン|ポットパイ", n):
        return "s", n, tag, 0
    return "m", n, tag, 0


def g_sawayaka(r, i, rows):
    c, n, tag = r["cat"], r["name"], ""
    m = re.match(r"^【([^】]*限定)】\s*", n)
    if m:
        n, tag = n[m.end():], "一部店舗"
    allergy = 1 if "【低アレルゲン】" in n else 0
    if n == "はっか飴":
        return None
    if c == "ソース・ドレッシング" or re.search(r"わさび$|ポン酢|バーニャカウダソース$", n):
        return "c", n, tag, 0
    if c == "おこさま":
        return "k", n, tag, allergy
    if c == "デザート・ドリンク":
        return ("w" if re.search("パフェ|モチモチ|ゼリー|プリン|アイス$", n) else "d"), n, tag, 0
    return ("m" if c in ("ハンバーグ・ステーキ", "期間限定メニュー") or re.search("カレー", n) else "s"), n, tag, 0


def g_saizeriya(r, i, rows):
    c, n = r["cat"], re.sub(r"※.*$", "", r["name"]).strip()
    if c == "テイクアウト":
        return None
    if re.search("ドレッシング|食卓塩|ペッパー|オリーブオイル$|ホットソース|スパイス", n):
        return "c", n, "", 0
    if re.search("ドリンクバー|ドライゼロ", n):
        return "d", n, "", 0
    if re.search("ティラミス|プリン|ジェラート|ケーキ|アイス|タルト|プロフィットロール", n):
        return "w", n, "", 0
    if c == "モーニング":
        return "m", n, "朝", 0
    if n.startswith("ランチ)"):
        return "m", n[4:], "ランチ", 0
    if c == "ランチ":
        return "s", n, "ランチ" if n.startswith("ランチ") else "", 0
    if re.search("ピザ|スパゲッティ|ペンネ|ペペロン|ぺペロン|ボロニア|シシリー|タラコソース|セピア|ボンゴレ|カルボナーラ|ドリア|グラタン|ステーキ|ハンバーグ|若鶏の|チーズ焼き|ミックスグリル", n):
        return "m", n, "季節" if c == "季節" else "", 0
    return "s", n, "季節" if c == "季節" else "", 0


def g_gusto(r, i, rows):
    c, n = r["cat"], r["name"].lstrip("_").strip()
    g = {"サラダ/スープ": "s", "サイド/おつまみ": "s", "デザート/飲み物": "w", "セット/ライス": "s", "キッズ/お子様メニュー": "k",
         "ソース/ドレッシングなど": "c"}.get(c, "m")
    tag = {"モーニングメニュー": "朝", "ランチメニュー": "ランチ", "季節のおすすめ": "季節"}.get(c, "")
    return g, n, tag, 1 if "低アレルゲン" in n else 0


COCOS_CATS = dict(zip(["おこさま", "おすすめ", "ハンバーグ", "肉料理", "パスタ", "和膳", "米料理", "サラダ", "ピザ・サイド", "ランチ", "デザート",
                       "スープ・サイドオーダー", "ドリンク", "朝食"], "kmmmmmmssmwsdm"))


def g_cocos(r, i, rows):
    g = COCOS_CATS[r["cat"]]
    n = r["name"].replace("(同一の油で揚げております)", "")
    n = re.sub(r"^【(ワクワクセット)】", "", n)
    m = re.match(r"^【([^】]*)】\s*", n)
    head = m.group(1) if m else ""
    if "テイクアウト" in head:
        return None
    if re.search("ソース類|ドレッシング|パン類別添え|用$", head) or n in ("わさび", "追加ふわとろホイップ"):
        return "c", n[m.end():] if m and "用" not in head else n, "", 0
    if re.search("^単品$|選べる主食|^追加$|スープバー", head):
        return ("c" if n.endswith("ソース") else "s"), n[m.end():], "", 0
    if (g == "d" and re.search("シロップ|フレッシュ|シュガー", n)) or re.match("^【[^】]*用】", n):
        g = "c"
    if re.search(r"(ソース|ドレッシング|タルタル)(\(.*\))?$", n) and not re.search("ハンバーグ|ステーキ|チキン|パスタ|サラダ|ポテト", n):
        g = "c"
    return g, n, {"朝食": "朝", "ランチ": "ランチ"}.get(r["cat"], ""), 1 if "低アレルゲン" in n else 0


def g_bikkuri(r, i, rows):
    c, n = r["cat"], r["name"]
    ok = 1 if re.search("乳・?小麦・?卵", n) else 0
    if ok:
        n = n.replace("乳小麦卵使わない", "乳・小麦・卵を使わない").replace("乳小麦卵を使わない", "乳・小麦・卵を使わない")
        n = re.sub(r"^ハンバーグ[(（]乳小麦卵を使用しない[)）]$", "乳・小麦・卵を使わないハンバーグ", n)
    if "ソフトサーバー" in c or n == "エッグケア":
        return None
    n = re.sub(r"※トッピングに関わらず全て同じ", "", n).strip()
    if "関連詳細" in c:
        return ("c", n, "", 0) if re.search("ソース|マヨネーズ|ぽん酢|タルタル", n) else None
    if c == "ドレッシングのみ" or re.search("追加.*ソース|ハバネロ|ペッパー|醤油$|パルメザン|イタリアンドレ|ハンバーグソース|ポテトソース|ふりかけ|シロップ", n):
        return "c", n, "", 0
    if n in ("うず巻ふ", "仙台麩", "とき卵", "きざみ揚げ"):
        return "c", "みそ汁の具 " + n, "", 0
    if re.search("ビール|ドンキーフリー", n):
        return "d", n, "", 0
    if "おこさまランチ" in c:
        if n in ("パティ(ハンバーグ)", "ブロッコリー/おこさまコーン"):
            return None
        return "k", re.sub(r"^・(.*)選択$", r"ぶ~ちゃんのおこさまランチ(\1選択)", n), "", 0
    if "アレルギー対応" in c:
        return ("s" if "サラダ" in n else "k"), n, "", ok
    if re.search("ドリンク|コーヒー", c):
        return "d", n, "", 0
    if c == "デザート":
        return "w", n, "", 0
    if "モーニング" in c:
        return "m", n, "朝・一部店舗", 0
    if re.search("トッピング$|サラダ$|アペタイザー$|その他|スープ", c) and "ハンバーグディッシュメニュー" not in c and "軽食・" not in c:
        return "s", n, "", ok
    if "サラダ" in n:
        return "s", n, "", ok
    return "m", n, "ランチ" if "ランチ" in c else "", ok


def g_zensho(default):
    def f(r, i, rows):
        c, n = r["cat"] or default, r["name"]
        if re.search("ドレッシングボトル|^ポン酢$|紅生姜|七味|タバスコ|麻辣オイル|シロップ|シュガー|フレッシュ|旨だし醤油|山椒", n):
            return "c", n, "", 0
        if re.search("スイーツ|ドリンク", c):
            return ("w" if re.search(r"ぷりん|ショコラ|シェイク|葛アイス", n) else "d"), n, "", 0
        if "プリン" in n:
            return "w", n, "", 0
        g = "k" if "お子様" in c else "s" if re.search("サイド|セット", c) else "m"
        return g, n, "朝" if "朝食" in c else "夜" if "夜すき" in c else "", 0
    return f


def g_yoshinoya(r, i, rows):
    left, ctx = r["left"], r["ctx"]
    if r["sheet"] == 3:                                  # 沖縄の店だけの品。地域名のない「地域限定」と、持ち帰り専門店の品は載せない
        n = next((x for x in left if x and len(x) > 2 and x not in ("沖縄限定メニュー", "肉2倍盛", "並盛", "大盛", "シングル", "1パック", "100ml")), "")
        if ctx != "沖縄限定メニュー" or not n or n in ("コカ・コーラ", "さんぴん茶"):
            return None
        return ("w" if "ブルーシール" in n else "c" if "ソース" in n and "(" not in n else "m"), n.replace("(沖縄)", ""), "沖縄限定", 0, "", 0, [47]
    tag, size = "", left[-1]
    if r["sheet"] == 1:
        _, a, b, sub, _ = left
        if a == "から揚げ":
            g, n = ("c" if "ソース" in sub else "m" if b in ("丼", "定食") else "s"), sub
        elif a == "朝定食":
            tag, size = "朝", ""
            g, n = ("m", sub or b) if b else ("s", sub + "(牛丼は含まず)")     # 親の欄が空＝牛丼に付ける小鉢のセット
        else:
            g, n = "m", b
    else:
        n = left[2]
        if ctx in ("調味料類", "オプション") or n in ("パック酢", "パックラー油", "トマトケチャップ", "紅生姜"):
            g = "c"
        else:
            g = {"お子様セット": "k", "サラダ": "s", "サイドメニュー": "s", "ジュース": "d", "コーヒー類": "d"}.get(ctx, "m")
        if g in "ckd" or ctx == "サイドメニュー" and size not in ("並盛", "大盛"):
            size = ""
    return g, re.sub(r"※.*$", "", n).strip(), tag, 0, size


def g_matsuya(r, i, rows):
    c = r["cat"]
    n = r["name"].split("\n")[0]
    n = re.sub(r"※.*$", "", n).replace("“", "").replace("”", "").strip()
    n = re.sub(r"[<＜]選べる.*?[>＞]", "", n).replace("（", "(").replace("）", ")").strip()
    g = {"おこさま": "k", "サイドメニュー": "s", "セットメニュー": "s", "ドリンク": "d", "カウンター設置品など": "c"}.get(c, "m")
    if n in ("マミー", "コカ・コーラ"):
        g = "d"
    if n in ("生野菜", "生玉子", "半熟玉子", "ミニ牛皿", "納豆(ネギ付)", "冷奴", "国産とろろ"):
        g = "s"
    if n == "単品マヨネーズ":
        g = "c"
    return g, n, "朝" if c == "モーニング" else "", 0


def g_marugame(r, i, rows):
    g = {"うどん": "m", "うどん弁当": "m", "天ぷら": "s", "ご飯もの": "s", "薬味・トッピング": "c"}[r["cat"]]
    n, m = r["name"], re.search(r"\s*※九州/沖縄$", r["name"])
    if m:
        return g, n[:m.start()], "九州・沖縄限定", 0, "", 0, AREA["九州"] + AREA["沖縄"]
    return ("d" if "ジュース" in n else g), n, "", 0


def g_gomihattin(r, i, rows):
    c = r["cat"]
    if r["page"] >= 4:
        return None                                      # 持ち帰り・弁当の表は店内メニューと重なるので載せない
    n = re.sub(r"\s*-スープ付", "(スープ付)", re.sub(r"\s*-スープなし", "(スープなし)", r["name"]))
    n = re.sub(r"\s*-からし付", "(からし付)", n)
    g = {"一品料理": "s", "その他": "s", "おつまみ": "s", "お子様": "k", "デザート": "w", "ドリンク": "d"}.get(c, "m")
    return g, n, "ランチ" if "ランチ" in c else "", 0


def g_cocoichi(r, i, rows):
    c, n = r["cat"], r["name"]
    if "使用食材" in c:
        return None
    if "特定原材料を使用していない" in n:
        return "m", n, "", 1
    if c == "基本ソース":
        return "c", n, "", 0
    if re.search(r"追加ソース|ソース$|ソース |ドレッシング|スパイス|^塩$|辛~|甘くなる|シロップ|シュガー|^フレッシュ$|ふくじん漬|らっきょう", n) and "カレー" not in n:
        return "c", n, "", 0
    if re.search("ニコニコ|お子さま", c):
        return "k", n.replace("【トッピング】 ", "トッピング "), "", 0
    if c == "ドリンク":
        return "d", n, "", 0
    if "デザート" in c:
        return "w", n, "", 0
    if re.search("サラダ|トッピング|その他$|ライス|認ください", c) and "カレー" not in c:
        return "s", n, "", 0
    return "m", n, "期間限定" if "限定" in c else "", 0


GROUPERS = {
    "sushiro": g_sushiro, "hamazushi": g_hamazushi, "kurasushi": g_kurasushi, "mcdonalds": g_mcdonalds, "mos": g_mos, "kfc": g_kfc,
    "sawayaka": g_sawayaka, "saizeriya": g_saizeriya, "gusto": g_gusto, "cocos": g_cocos, "bikkuri": g_bikkuri,
    "sukiya": g_zensho("牛丼"), "nakau": g_zensho("丼"), "yoshinoya": g_yoshinoya, "matsuya": g_matsuya, "marugame": g_marugame,
    "gomihattin": g_gomihattin, "cocoichi": g_cocoichi,
}


GROUPERS.update({k: more.grouper(k) for k in more.CHAINS})


# 名前に「ソース」「ドリンク」「スープ」と付く料理や、見出しがずれている表の品を、正しい欄に入れる。\| を含む型は「区分|品名」と照らす
FIRST = {
    "cocos": [(r"^ランチ .*(パフェ|白玉|ゼリー|ショコラ)", "w"), (r"^ランチ ", "s")],
    "bigboy": [(r"バースデー特典", "w"), (r"^ランチ .*シェイク", "d"), (r"^ランチ 単品", "s"), (r"^ランチ ", "M")],
    "jollypasta": [(r"^ランチ (シーザー|ローストビーフの|フライドチキン)", "s"), (r"^ランチ (ティラミス|選べるジェラート)", "w"), (r"^ランチ ", "M"),
                   (r"^(キッズ|おこさま) ?(ナポリタン|カルボナーラ|たらこ|ミート|クリーム|コーンベーコン)", "K"), (r"^(おすすめ|パスタ|モーニング).*\|.*ソース([(（].*[)）])?$", "M")],
    "komeda": [(r"^フード\|(?!追加).*(サンド|スパ|ナポリタン|めんたいクリーム|ミートソース|カリー|プレート)", "M"), (r"^(クラムチャウダー|ミネストローネ|コーンスープ|コンソメ)", "s")],
    "hanamaru": [(r"^ご飯物\|.*定食", "M"), (r"^うどん季節2その他\|ごぼ天", "s"), (r"^うどん季節2その他\|", "M")],
    "ringerhut": [(r"^(にんにく竹炭)?ぎょうざ\d+個定食", "M"), (r"トッピング", "s")],
    "kourakuen": [(r"^(カレーライス|チャーハン|チャーシュー丼|鶏そぼろキムチ丼)$", "M"), (r"^アンニン豆腐", "w")],
    "katsuan": [(r"ランチセット$", "M")],
    "marugame": [(r"^(親子丼|かつ丼|牛とろたま丼)$", "M")],
    "totoya": [(r"^ちびっこ(コンビ|三貫)", "K"), (r"^(いなり|たまご|生ゆば握り|数の子)$", "m")],
    "royalhost": [(r"^フルハウスブレックファスト", "M"), (r"^ソーセージ ?\d本", "s"), (r"ガトーショコラ", "w")],
    "nikukome": [(r"^王道ステーキ", "M")],
    "aiya": [(r"^お子様ねぎとろ|^藍屋丸キッズ", "K")],
    "sagami": [(r"^串かつ1本|^揚げ物3種盛り", "s")],
    "sato": [(r"鍋のおとも.*\|.*(天丼|ちゃんこ鍋|ちらし|鴨そば|鴨うどん|にぎりすし|雑炊)", "M"), (r"鍋のおとも.*\|(?!.*だし).*(天ぷら|数の子|炊合せ|茶碗蒸し|単品|ごはん|うどん|ラーメン)", "s")],
    "mcdonalds": [(r"^(ロールケーキ|プリンケーキ|マカロン)|スコーン$", "w")],
    "sukiya": [(r"らーめん$|^牛すき鍋\(|麻辣湯鍋$", "M"), (r"辛口ソース$", "c")],
    "musashino": [(r"^フォレストスペシャル\|.*【選択ドリンク", "M"), (r"^ロコモコ", "M"), (r"^ブラックペッパー", "c")],
    "laohana": [(r"TERIYAKIソース$|照り焼きバターソース$|^トースト&", "M")],
    "dennys": [(r"^(ランチセット|パスタ・ドリア・グラタン)\|(?!(おろし|ガーリック|和風|デミグラス)ソース|【).*ソース$", "M"), (r"低アレルゲンケーキ", "w")],
    "bamiyan": [(r"^海老のチリソース|麻辣湯$", "M")],
    "jonathan": [(r"^竜田チキン甘辛醤ソース$", "M")],
}


def first(f, rules):
    rules = [(re.compile(p), g) for p, g in rules]

    def h(r, i, rows):
        q = f(r, i, rows)
        if not q or not q[1]:
            return q
        g = next((g for p, g in rules if p.search(f"{r['cat']}|{q[1]}" if "\\|" in p.pattern else q[1])), None)
        return (g, *q[1:]) if g else q
    return h


GROUPERS.update({k: first(GROUPERS[k], v) for k, v in FIRST.items()})


# 食事の欄に載っていても、それだけでは食事にならないもの（白いごはん、汁もの、青菜炒めなど）
PLAIN = re.compile(r"^(お子様セット )?白?(ライス|ごはん|ご飯|飯)( ?[(（].{0,10}[)）])?$|^お?(みそ汁|味噌汁)$|^ランチスープ$|^ランチ\)スープ |^青菜.{0,6}炒め$|タリエーレ$|^なすとほうれん草のおろし和え$")


# 朝食やランチの欄に入っていても、それだけでは食事にならないもの
DESSERT = re.compile(r"パフェ|(?<!ホット)(?<!パン)ケーキ|ヨーグルト|プリン|ゼリー|ガトー|白玉|シャーベット|シナモンロール|あんぱん|(フルーツ|りんご)ワッフル")
ASIDE = re.compile(r"^【(サイドオーダー|選べるメイン|おかず単品)|^MOおかわり|カプレーゼ$|カレーパン$|^\d個カキフライ$|^ローストチキン\d個$|"
                   r"^(温泉卵|ゆで卵|トマトのグリーンサラダ|トースト|フォッカチオ|旨辛豚つけ汁用|芋煮つけ汁|カレールー)$")


# おこさまの欄は食事だけにして、飲みもの・デザート・単品はそれぞれの欄に移す
KID_MEAL = re.compile(r"焼肉セット|サンド|スパゲッティ|パスタ|オムライス|グラタン|ドリア|チャーハン|らあめん|^(お子様|お子さま|おこさま|キッズ)\S{0,2}セット(?!.*(ゼリー|アイス))|ふりかけごはん|ライス|カレー|ラーメン|らーめん|うどん|スパゲティ|ナポリタン|ランチ|プレート|丼|雑炊|リゾット|バーガー|ドッグ|ハンバーグ|ピザ|牛めし|ビビンバ|クッパ|そば|ごぜん|御膳|いろどり|3点|ちゃんぽん|すしセット|寿司|べんとう|定食|とんかつ|はんばーぐ|バーグ|ステーキ|マフィン|わんぱくセット")
KID = [("s", re.compile(r"^トッピング (?!.*ゼリー)|^単品|ポテトセット|ナゲットセット")), ("d", re.compile(r"^すきすきセット")), ("k", KID_MEAL),
       ("w", re.compile(r"ゼリー|プリン|アイス|ソフト|パンケーキ|フルーツ")), ("d", re.compile(r"ジュース|ミルク|ソーダ|果汁")), ("s", re.compile("."))]


def kid(n):
    return next(g for g, p in KID if p.search(n))


# 「おろしポン酢」「天つゆ」のように、たれやソースだけの品（一品の欄に入っていることがある）
SAUCE_ONLY = re.compile(r"^(【別添】|トッピング\)|追加)?\s*(鬼?おろし|天|かけ|ざる|つけ|串カツ|BBQ|バーベキュー|タルタル|シーザー|和風|ごま|胡麻|焙煎ごま|玉ねぎ|オニオン|ノンオイル和風|味噌|しょうゆ|醤油|"
                        r"ストロベリー|キャラメル|チョコレート|オリジナル|天丼の|食べるねぎ|ねぎ|特製|フレンチ|イタリアン|青じそ|コチュジャン|ハニー|安楽亭)?"
                        r"(ソース|ドレッシング|つゆ|ポン酢|だれ|たれ|ラー油|ケチャップ|マスタード|マスタードソース|マヨネーズ|しょうゆ|醤油)(\((単品|\d+ ?(g|ml|cc))\))?$")


def meal_or_not(n):
    bare = re.sub(r"[(（].*?[)）]", "", n).strip()
    if re.match("お子|おこさま|キッズ", bare):
        return "k"
    if "セット" not in bare and DESSERT.search(bare):
        return "w"
    return "s" if ASIDE.search(bare) else "m"


NO_INFO = ("不明", "空欄", "調査中")
NUT_NAME = [(a, re.compile(p)) for a, p in (("くるみ", "くるみ|クルミ|胡桃|ウォルナッツ"), ("カシューナッツ", "カシュー"), ("アーモンド", "アーモンド"), ("マカダミアナッツ", "マカダミア"), ("ピスタチオ", "ピスタチオ"), ("落花生", "ピーナッツ|ピーナツ|落花生"))]
ANY_NUT = re.compile("(?<!コ)(?<!ドー)(?<!ピー)ナッツ(?!抜|なし|除)|ヘーゼル|プラリネ|ピーカン|ペカン|ジャンドゥ|ノワゼット")
NUTS = sum(BIT[a] for a in ("くるみ", "カシューナッツ", "アーモンド", "マカダミアナッツ", "ピスタチオ"))


def convert(chain, table):
    """記号をビットに直す。"""
    kinds, unknown, out = SYMBOLS[chain], collections.Counter(), []

    def named(n, u):
        """料理の名前にナッツがあるのに、表に印がない（または、表にその品目の欄がない）とき。"""
        p = {}
        for a, pat in NUT_NAME:
            if pat.search(n) and not u & BIT[a]:
                if BIT[a] & ~sum(BIT[b] for b in table.cov):
                    u |= BIT[a]
                else:
                    p["D"] = p.get("D", 0) | BIT[a]
        if ANY_NUT.search(n) and not u & NUTS:
            p["V"] = NUTS
        if "杏仁" in n and BIT["アーモンド"] & ~(u | sum(BIT[b] for b in table.cov)):      # 杏仁はアーモンドと近い。表に欄があって印がなければ、そのまま
            p["A"] = BIT["アーモンド"]
        return u, p

    def bits(marks):
        u, x, p = 0, 0, collections.defaultdict(int)
        for a, s in marks.items():
            if a == "魚介類":
                p["G"] |= SEAFOOD
            elif a in BIT:
                ks = {None} if s.startswith("?") or s in NO_INFO else {kinds.get(ch) for ch in s}
                if None in ks:
                    x |= BIT[a]
                    unknown[s] += 1
                for k in ks - {None, ""}:                 # "" は「入っていない」の印
                    if k == "U":
                        u |= BIT[a]
                    else:
                        p[k] |= BIT[a]
        return u, x & ~u, dict(p)

    for i, r in enumerate(table.rows):
        if "?結合" in r["marks"].values():                 # セルがつながっていて読めない行は載せない
            unknown["読めない行"] += 1
            continue
        res = GROUPERS[chain](r, i, table.rows)
        if not res or not res[1]:
            continue
        u, x, p = bits(r["marks"])
        u, q = named(res[1], u)
        p.update({k: p.get(k, 0) | v for k, v in q.items()})
        x &= ~u
        g = res[0].lower() if res[0] in ("K", "M") else kid(res[1]) if res[0] == "k" else meal_or_not(res[1]) if res[0] == "m" and chain not in SUSHI else res[0]
        if g in ("m", "k") and PLAIN.search(res[1]):
            g = "s"
        if g == "s" and SAUCE_ONLY.match(res[1]):
            g = "c"
        out.append({"n": res[1], "g": g, "t": res[2], "a": res[3], "u": u, "x": x, "p": p, "size": res[4] if len(res) > 4 else "", "fry": len(res) > 5 and res[5], "r": res[6] if len(res) > 6 else [], "b": res[7] if len(res) > 7 else 0,
                    "w": [[re.sub(r"\s*\d+cc|\s*\d+g|【.*?】|\(おこさまハンバーグ用\)", "", n), bits(m)[0]] for n, m in r.get("extra", [])]})
    return out, ALL & ~sum(BIT[a] for a in table.cov), unknown


# 名前に入っている食べものの印が公式の表にない品、ほかの行と印が食いちがう品。書きもれかもしれないので「注意」にする
DOUBT = {
    "sawayaka": [(r"バーニャカウダソース付き", ["乳", "大豆"])],
    "yamauchi": [(r"ミートドリア$", ["小麦"])],
    "sennen": [(r"^エビマヨの", ["えび"]), (r"カスタードまん$", ["卵"])], "fukufuku": [(r"^エビマヨの", ["えび"]), (r"カスタードまん$", ["卵"])],
    "amiyaki": [(r"^和風ペペロンチーノ$", ["小麦"])], "sumire": [(r"えびせん$", ["えび"])],
    "dohtonbori": [(r"^ねぎマヨもんじゃ$", ["卵"])], "kamakura": [(r"ペコリーノチーズのサラダ", ["乳"])],
    "vansan": [(r"パルミジャーノカルボナーラ|ショコラプリン|^プリン アモーレ", ["卵"])], "ogiso": [(r"大海老天$", ["えび"])],
    "vorno": [(r"^明太子と青じそのオイルソース$", ["小麦"]), (r"^濃厚エビクリーム$", ["えび"])], "nihonichi": [(r"^うな重\(大\)$", ["卵"])],
    "okonomihonpo": [(r"^タコさんウィンナー\(3匹\)$", ["小麦", "乳"])], "karayama": [(r"^ポテトフライ 1pc$", ["小麦", "乳", "大豆"])],
}


PLUS = re.compile(r"^(?:【[^】]*】)?\(?(?:単品)?(?:トッピング|追加)|\d段追加$|^替え?玉|追い(?:シャリ|飯)|へ変更$")      # ほかの料理に足すもの。これだけでは食事にならない


def finish(chain, rows, fry_mode):
    """揚げ油とそばの注意を足し、サイズ違いなどの重複をまとめる。"""
    for r in rows:
        if r["g"] == "m" and PLUS.search(r["n"]):
            r["g"] = "s"
    for pat, al in more.CHAINS.get(chain, {}).get("doubt", []) + DOUBT.get(chain, []):      # 公式の表の中で印が食いちがっていて、書きもれが疑われる品
        hit = [r for r in rows if re.search(pat, r["n"])]
        for r in hit:
            r["p"]["D"] = r["p"].get("D", 0) | sum(BIT[a] for a in al)
    fried = [r for r in rows if r["g"] in "mskw" and (FRY.search(r["n"]) or r["fry"])]
    oil = 0
    for r in fried:
        oil |= r["u"]
    for r in rows:
        if fry_mode and r in fried:                      # 同じ油で揚げる料理のどれかに入っている品目
            k = "O" if fry_mode == 1 else "o"
            r["p"][k] = r["p"].get(k, 0) | oil
        if chain in SOBA_SHARED and r["g"] in "mks" and NOODLE.search(r["n"]) and "そば" not in r["n"]:
            r["p"]["N"] = BIT["そば"]
        if more.CHAINS.get(chain, {}).get("old"):        # 公式の表が古いときは、印のない品目も「注意」にする
            r["p"]["Y"] = ALL
        r["p"] = {k: v & ~r["u"] for k, v in sorted(r["p"].items()) if v & ~r["u"]}      # 並びをそろえて、更新の差分に余計なものを出さない
    by = collections.OrderedDict()
    for r in rows:
        by.setdefault((r["g"], r["n"], r["t"], tuple(r["r"])), []).append(r)
    merged = []
    for (g, n, *_), rs in by.items():
        sig = collections.OrderedDict()
        for r in rs:
            sig.setdefault(json.dumps([r["u"], r["p"], r["x"], r["w"]], sort_keys=True), []).append(r)
        for v in sig.values():
            r = dict(v[0])
            sizes = list(dict.fromkeys(s["size"] for s in v if s["size"]))
            if len(sig) > 1 and sizes:                   # サイズで中身が違うときだけサイズ名を付ける
                r["n"] = f"{n}({'・'.join(sizes)})"
            merged.append(r)
    if more.CHAINS.get(chain, {}).get("asis"):           # 別の表に同じ名前の品があって、印がちがうときは、どちらかにあれば使っているとみなす
        same = collections.OrderedDict()
        for r in merged:
            k = (r["g"], r["n"], r["t"], tuple(r["r"]))
            if k not in same:
                same[k] = r
                continue
            o = same[k]
            o["u"] |= r["u"]
            o["x"] = (o["x"] | r["x"]) & ~o["u"]
            o["p"] = {q: v & ~o["u"] for q in sorted({*o["p"], *r["p"]}) if (v := o["p"].get(q, 0) | r["p"].get(q, 0)) & ~o["u"]}
            o["b"] = max(o["b"], r["b"])
        merged = list(same.values())
    seen, out = {}, []
    for r in merged:                                     # ランチと通常など、中身が同じものは1つに
        k = json.dumps([r["n"], r["g"], r["u"], r["p"], r["x"], r["w"], r["r"]], sort_keys=True)
        if k in seen:
            seen[k]["t"] = seen[k]["t"] and r["t"] and seen[k]["t"]
            seen[k]["a"] = seen[k]["a"] or r["a"]
            continue
        seen[k] = r
        out.append(r)
    return out


def slim(r):
    o = {"n": r["n"], "g": r["g"], "u": r["u"]}
    for k in ("p", "x", "t", "a", "w", "r"):
        if r[k]:
            o[k] = r[k]
    if r["b"] == 1:                                      # だしで煮るもの
        o["b"] = 1
    return o


def chain_json(cid, table, fetched):
    """1チェーン分のJSONと、読めなかった記号の数を返す。"""
    _, name, short, genre, url, fry, notes = next(m for m in META if m[0] == cid)
    rows, nocover, unknown = convert(cid, table)
    menus = finish(cid, rows, fry)
    # 選べるだしごとの、入っている（かもしれない）品目。どのだしも選べないときに、煮るものを「注意」にするために使う
    soup = sorted({r["u"] | r["x"] | functools.reduce(operator.or_, r["p"].values(), 0) for r in menus if r["b"] == 2})
    c = {"id": cid, "name": name, "short": short, "genre": genre, "url": url, "updated": table.updated, "fetched": fetched,
         "nocover": nocover, "notes": [[k, s] + [sum(BIT[a] for a in only) for only in rest] for k, s, *rest in notes]}
    boil = any(r["b"] == 1 for r in menus)
    if boil and not soup:
        unknown["だしが見つからない"] += len(menus)
    return {**c, **({"soup": soup} if boil else {}), "menus": [slim(r) for r in menus]}, unknown
