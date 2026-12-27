"""公式の表を取り直して docs/data/menus.json を更新する。

  python tools/update.py             全チェーン
  python tools/update.py mos kfc     指定したチェーンだけ

1チェーンでも読めないと止まる、という作りにはしていない。読めなかったチェーンは前回のデータを残し、
アプリ側で「○月○日に取り込み」と表示して古さがわかるようにする。
"""
import datetime
import json
import os
import sys
import tempfile
import traceback

import build
import common
import extra_sources
import more_sources
import names
import sanity
import shop_sources
import sources
import wide_sources
from common import CANON

SOURCES = {**sources.ALL, **more_sources.ALL, **extra_sources.ALL, **wide_sources.ALL, **shop_sources.ALL}
EVERY = {"flo": 7, "chateraise": 7, "chikuya": 7, "sanmarco": 7, "cozy": 7, "fujiya": 7, "maisen": 7}      # 商品ごとにページがあるサイトは、相手に負担をかけないように、読む間をあける（日）。毎朝の更新では1日に1チェーンまで
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "data", "menus.json")
JST = datetime.timezone(datetime.timedelta(hours=9))


def problem(old, new, unknown):
    """前回と比べて、読み取りに失敗していそうなら理由を返す。"""
    n = len(new["menus"])
    if n < (build.more.CHAINS.get(new["id"], {}).get("few") or 20):
        return f"{n}品しか読めていません"
    if old:
        m = len(old["menus"])
        if not 0.6 <= n / m <= 1.7:
            return f"品数が大きく変わりました（{m}→{n}）"
        lost = new["nocover"] & ~old["nocover"]
        if lost:
            return "載らなくなった品目があります: " + "・".join(a for a in CANON if build.BIT[a] & lost)
        def rate(c):
            return sum(1 for r in c["menus"] if r["u"]) / len(c["menus"])
        if abs(rate(old) - rate(new)) > 0.2:
            return "印の付いた商品の割合が大きく変わりました"
        (a, p), (b, q) = sanity.odd(old), sanity.odd(new)      # 料理の名前と印が合わない品。列がずれて読めたときに増える
        if b - a > 4 and b / q > a / max(p, 1) + 0.08:
            return f"料理の名前と印が合わない品が増えました（{a}→{b}品）"
    bad = sum(v for k, v in unknown.items() if k not in build.NO_INFO)
    if bad > n * 0.1:
        return f"知らない記号が多すぎます: {dict(unknown)}"
    return ""


def document(url):
    """公式の表そのもの（PDFか画像、または別のページ）が1つだけなら、その場所。「公式の表」のボタンで、途中のページをはさまずに開けるようにする。"""
    seen = list(dict.fromkeys(common.SEEN))
    files = list(dict.fromkeys(u for u, kind, head in seen if head.startswith(b"%PDF") or kind.startswith("image/")))
    d = files[0] if len(files) == 1 else seen[0][0] if not files and len(seen) == 1 and "html" in seen[0][1] else ""
    return "" if d == url else d


def write(chains, today):
    """1品1行で書き、更新の差分を見やすくする。"""
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    text = '{"v":2,"fetched":"%s","allergens":%s,"chains":[' % (today, json.dumps(CANON, ensure_ascii=False))
    for i, c in enumerate(chains):
        meta = {**{k: v for k, v in c.items() if k not in ("yomi", "kind", "menus")}, **names.words(c["id"])}
        text += (",\n" if i else "\n") + json.dumps(meta, ensure_ascii=False, separators=(",", ":"))[:-1] + ',"menus":[\n'
        text += ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in c["menus"]) + "\n]}"
    text += "\n]}\n"
    json.loads(text)                                     # 壊れたJSONを公開しないための確認
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    today = datetime.datetime.now(JST).strftime("%Y-%m-%d")
    old = {}
    if os.path.exists(OUT):
        old = {c["id"]: c for c in json.load(open(OUT, encoding="utf-8"))["chains"]}
    want = sys.argv[1:] or [m[0] for m in build.META]
    result, log, failed, slow = dict(old), [], 0, False
    with tempfile.TemporaryDirectory() as tmp:
        for cid in want:
            last = old.get(cid, {}).get("fetched")
            if not sys.argv[1:] and last and cid in EVERY:
                if slow or (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(last)).days < EVERY[cid]:
                    log.append(f"| {old[cid]['name']} | {old[cid]['updated'] or '記載なし'} | {len(old[cid]['menus'])}品 | {EVERY[cid]}日ごとに読む（前回 {last}） |")
                    continue
                slow = True
            try:
                common.SEEN.clear()
                table = SOURCES[cid](tmp)
                new, unknown = build.chain_json(cid, table, table.fetched or today)
                if d := document(new["url"]):
                    new = {**{k: v for k, v in new.items() if k != "menus"}, "doc": d, "menus": new["menus"]}
                why = problem(old.get(cid), new, unknown)
                if why:
                    raise ValueError(why)
                result[cid] = new
                before = {json.dumps(r, sort_keys=True) for r in old.get(cid, {}).get("menus", [])}
                diff = sum(1 for r in new["menus"] if json.dumps(r, sort_keys=True) not in before)
                log.append(f"| {new['name']} | {new['updated'] or '記載なし'} | {len(new['menus'])}品 | 変更・追加 {diff}品 |")
            except Exception as e:  # noqa: BLE001
                failed += 1
                traceback.print_exc()
                log.append(f"| {cid} | 更新できず | 前回のデータを使用 | {type(e).__name__}: {str(e)[:120]} |")
                print(f"::warning title={cid}::{e}")
    write([result[m[0]] for m in build.META if m[0] in result], today)
    table = "| チェーン | 公式の更新日 | 品数 | 内容 |\n|---|---|---|---|\n" + "\n".join(log)
    print(table)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(table + "\n")
    if failed == len(want):
        raise SystemExit("すべてのチェーンで更新に失敗しました")


if __name__ == "__main__":
    main()
