#!/usr/bin/env python3
"""公開ドメインの画像だけで、マッチカット動画を作る。

  search  9つの所蔵先から画像を探して落とす    → raw/ と manifest.json
  detect  形を見つけて位置を記録し、一覧を作る  → anchors.json と sheet-*.jpg
  pick    使う画像を選び直し、位置を手で直す   → anchors.json
  render  位置を揃えて動画にする              → matchcut.mp4、preview.jpg、credits.txt
  make    search、detect、render を続けて回す

例
  python3 matchcut.py make --shape circle --out work/circle --seconds 5
  python3 matchcut.py pick --out work/circle --drop 3,7 --set 12:cx=0.5,cy=0.42,size=0.3
  python3 matchcut.py render --out work/circle --seconds 5
"""

from __future__ import annotations

import argparse
import io
import json
import math
import random
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sources  # noqa: E402

QUERIES = {
    "circle": ["wheel", "clock", "coin", "moon", "plate", "globe", "medal", "rose window"],
    "triangle": ["pyramid", "triangle", "gable", "pennant", "sail", "tent"],
    "square": ["window", "tile", "chessboard", "quilt", "square", "box"],
    "pentagon": ["pentagon", "pentagonal"],
    "hexagon": ["honeycomb", "hexagon", "hexagonal", "nut bolt", "snowflake"],
    "star": ["star", "starfish", "star ornament", "star badge", "compass rose"],
}
MIN_SIDE = 300
SHEET_PER_PAGE = 30


def need_cv():
    try:
        import cv2  # noqa: F401
        import numpy  # noqa: F401
    except ImportError:
        sys.exit(f"OpenCV が入っていません。先に pip install -r {HERE.parent / 'requirements.txt'} を実行してください")


def load_json(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def split_list(text):
    return [x.strip() for x in (text or "").split(",") if x.strip()]


# ── search ───────────────────────────────────────────

def cmd_search(args):
    out = Path(args.out)
    raw = out / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    manifest = load_json(out / "manifest.json", {"items": []})
    manifest["shape"] = args.shape
    known = {it["image_url"] for it in manifest["items"]}
    queries = split_list(args.queries) or QUERIES.get(args.shape) or sys.exit("--queries を指定してください")
    names = split_list(args.sources) or list(sources.SOURCES)
    unknown = [n for n in names if n not in sources.SOURCES]
    if unknown:
        sys.exit(f"知らない所蔵先: {', '.join(unknown)}。使えるのは {', '.join(sources.SOURCES)}")

    def run_source(name):
        found, notes = [], []
        for q in queries:
            try:
                got = sources.SOURCES[name][1](q, args.per_query)
                for c in got:
                    c.query = q
                found.append(got)
            except sources.SourceError as e:
                notes.append(str(e))
                if "429" in str(e) or "飛ばす" in str(e):
                    break  # 回数制限や鍵の不足は、ほかの検索語でも同じ結果になる
            except Exception as e:  # 1つの所蔵先の応答が変でも、ほかの所蔵先は続ける
                notes.append(f"{type(e).__name__}: {e}")
        return name, found, notes

    print(f"探す形: {args.shape}　検索語: {', '.join(queries)}")
    with ThreadPoolExecutor(len(names)) as pool:
        results = list(pool.map(run_source, names))

    per_source = {}
    for name, found, notes in results:
        fresh = []
        for c in round_robin(found):  # 検索語を順に回し、最初の検索語だけで上限に届かないようにする
            if c.image_url not in known:
                known.add(c.image_url)
                fresh.append(c)
        per_source[name] = fresh
        msg = f"  {name:12s} 候補 {len(fresh):3d}"
        if notes:
            msg += f"　つまずき {len(notes)} 件: {notes[0][:90]}"
        print(msg)

    # 所蔵先も順に回して選び、同じ所蔵先ばかりにならないようにする
    queue = round_robin([per_source[n] for n in names])[: args.max_images]
    # 並びは検索語の順に戻す。動画の既定の並びが、車輪から時計、硬貨へと移っていく
    queue.sort(key=lambda c: queries.index(c.query))

    start = len(manifest["items"])
    with ThreadPoolExecutor(8) as pool:
        saved = list(pool.map(lambda p: download(p[1], raw, start + p[0] + 1), enumerate(queue)))
    added = [s for s in saved if s]
    manifest["items"] += added
    save_json(out / "manifest.json", manifest)
    print(f"落とした画像 {len(added)} 枚（全部で {len(manifest['items'])} 枚）→ {raw}")
    return manifest


def round_robin(lists):
    lists = [list(x) for x in lists]
    out = []
    while any(lists):
        for x in lists:
            if x:
                out.append(x.pop(0))
    return out


def download(c, raw, num):
    from PIL import Image, ImageOps

    for url in filter(None, (c.image_url, c.fallback_url)):
        try:
            data = sources.http_get(url, headers={"Accept": "image/*"}, raw=True, retries=1, timeout=60)
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
            img = img.convert("RGB")
        except Exception:  # 画像として開けないものは黙って飛ばす
            continue
        if min(img.size) < MIN_SIDE:
            continue
        img.thumbnail((1600, 1600))
        name = f"{num:03d}-{c.source}.jpg"
        img.save(raw / name, quality=90)
        item = asdict(c)
        item.pop("fallback_url")
        item.update(file=name, source_name=sources.SOURCES[c.source][0], used_url=url)
        return item
    return None


# ── detect ───────────────────────────────────────────

def cmd_detect(args):
    need_cv()
    import cv2
    import shapes

    out = Path(args.out)
    manifest = load_json(out / "manifest.json") or sys.exit(f"{out}/manifest.json がありません。先に search を回してください")
    shape = args.shape or manifest.get("shape")
    old = {a["file"]: a for a in load_json(out / "anchors.json", [])}
    anchors = []
    for i, item in enumerate(manifest["items"], 1):
        prev = old.get(item["file"])
        if prev and prev.get("reviewed"):
            anchors.append({**prev, "index": i})  # pick で人が決めたものは、検出し直さずに残す
            continue
        img = cv2.imread(str(out / "raw" / item["file"]))
        a = shapes.detect(img, shape) if img is not None else None
        entry = {"index": i, "file": item["file"], "found": a is not None}
        if a:
            entry.update(a.to_dict())
        entry["keep"] = bool(a and a.score >= args.min_score)
        anchors.append(entry)
    save_json(out / "anchors.json", anchors)
    pages = write_sheets(out, anchors)
    kept = sum(a["keep"] for a in anchors)
    print(f"形が見つかって使えそうなもの {kept} / {len(anchors)} 枚（しきい値 {args.min_score}）")
    for p in pages:
        print(f"  一覧 {p}")
    return anchors


def write_sheets(out, anchors):
    import cv2
    import shapes

    for old in out.glob("sheet-*.jpg"):
        old.unlink()
    pages = []
    for p in range(math.ceil(len(anchors) / SHEET_PER_PAGE)):
        chunk = anchors[p * SHEET_PER_PAGE:(p + 1) * SHEET_PER_PAGE]
        cells = []
        for a in chunk:
            img = cv2.imread(str(out / "raw" / a["file"]))
            if img is not None:
                cells.append((a["index"], img, a if a.get("found", True) and "cx" in a else None, a["keep"]))
        path = out / f"sheet-{p + 1}.jpg"
        cv2.imwrite(str(path), shapes.contact_sheet(cells), [cv2.IMWRITE_JPEG_QUALITY, 85])
        pages.append(path)
    return pages


# ── pick ─────────────────────────────────────────────

def cmd_pick(args):
    need_cv()
    out = Path(args.out)
    anchors = load_json(out / "anchors.json") or sys.exit("anchors.json がありません。先に detect を回してください")
    by_index = {a["index"]: a for a in anchors}

    def nums(text):
        got = [int(x) for x in split_list(text)]
        missing = [n for n in got if n not in by_index]
        if missing:
            sys.exit(f"一覧に無い番号: {missing}")
        return got

    for n in nums(args.drop):
        by_index[n].update(keep=False, reviewed=True)
    for n in nums(args.keep):
        if "cx" not in by_index[n]:
            sys.exit(f"{n} 番は形が見つかっていません。--set で位置を入れてください")
        by_index[n].update(keep=True, reviewed=True)
    for spec in args.set or []:
        num, _, kv = spec.partition(":")
        a = by_index.get(int(num)) or sys.exit(f"一覧に無い番号: {num}")
        for pair in split_list(kv):
            k, _, v = pair.partition("=")
            if k not in ("cx", "cy", "size", "angle"):
                sys.exit(f"{k} は直せません。直せるのは cx、cy、size、angle です")
            a[k] = float(v)
        if not all(k in a for k in ("cx", "cy", "size")):
            sys.exit(f"{num} 番は形が見つかっていないので、cx、cy、size を3つとも入れてください")
        a.update(keep=True, reviewed=True, manual=True, found=True)
        # 手で入れた位置は、一覧では円で描く
        rx, ry = image_ratio(out / "raw" / a["file"])
        ring = [i * 2 * math.pi / 48 for i in range(48)]
        a["points"] = [[round(a["cx"] + a["size"] * rx * math.cos(t), 4), round(a["cy"] + a["size"] * ry * math.sin(t), 4)]
                       for t in ring]
    save_json(out / "anchors.json", anchors)
    for p in write_sheets(out, anchors):
        print(f"  一覧 {p}")
    print(f"使う画像 {sum(a['keep'] for a in anchors)} 枚")


def image_ratio(path):
    """短い辺を1とした半径を、幅と高さに対する割合へ直す係数"""
    from PIL import Image

    with Image.open(path) as im:
        w, h = im.size
    m = min(w, h)
    return m / w, m / h


# ── render ───────────────────────────────────────────

def cmd_render(args):
    need_cv()
    import cv2
    import numpy as np
    import shapes

    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg が見つかりません")
    out = Path(args.out)
    manifest = load_json(out / "manifest.json") or sys.exit(f"{out}/manifest.json がありません。先に search を回してください")
    anchors = load_json(out / "anchors.json") or sys.exit("anchors.json がありません。先に detect を回してください")
    items = {it["file"]: it for it in manifest["items"]}
    W, H = (int(x) for x in args.size.lower().split("x"))

    chosen = [a for a in anchors if a.get("keep") and "cx" in a]
    frames, skipped = [], []
    for a in chosen:
        img = cv2.imread(str(out / "raw" / a["file"]))
        frame, coverage = shapes.align(img, a, (W, H), args.target, not args.no_rotate, args.background)
        if coverage < args.min_coverage:
            skipped.append(a["index"])
            continue
        frames.append((a, frame))
    if skipped:
        print(f"画面の {args.min_coverage:.0%} を埋められないので外した番号: {skipped}")
    if not frames:
        sys.exit("使える画像がありません。detect の --min-score を下げるか、search で画像を足してください")

    rng = random.Random(args.seed)
    if args.order == "random":
        rng.shuffle(frames)
    elif args.order == "brightness":
        frames.sort(key=lambda p: float(p[1].mean()))
    elif args.order == "hue":
        frames.sort(key=lambda p: float(cv2.cvtColor(p[1], cv2.COLOR_BGR2HSV)[..., 0].mean()))

    total = max(1, round(args.seconds * args.fps))
    hold = min(total, args.hold or max(2, total // len(frames)))
    frames = frames[: total // hold]
    holds = [hold] * len(frames)
    for i in range(total - sum(holds)):  # 余ったコマは前から1コマずつ配る
        holds[i % len(holds)] += 1

    video = out / args.name
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
           "-r", str(args.fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
           "-movflags", "+faststart", str(video)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for (_, frame), n in zip(frames, holds):
            for _ in range(n):
                proc.stdin.write(frame.tobytes())
        proc.stdin.close()
    except BrokenPipeError:
        pass  # ffmpeg が先に落ちた。理由は ffmpeg 自身が表示している
    if proc.wait() != 0:
        sys.exit("ffmpeg が失敗しました")

    write_preview(out / "preview.jpg", [f for _, f in frames], args.target, manifest.get("shape", "circle"))
    credits = []
    t = 0.0
    for (a, _), n in zip(frames, holds):
        it = items[a["file"]]
        credits.append({"time": round(t, 2), "index": a["index"], "title": it["title"], "source": it["source_name"],
                        "license": it["license"], "page_url": it["page_url"]})
        t += n / args.fps
    save_json(out / "credits.json", credits)
    lines = [f"{c['time']:5.2f}s  {c['title']} — {c['source']} ({c['license']}) {c['page_url']}" for c in credits]
    (out / "credits.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"動画 {video}　{len(frames)} 枚、1枚 {hold} コマ前後、{sum(holds) / args.fps:.2f} 秒、{W}x{H}")
    print(f"確認用 {out / 'preview.jpg'}　出典 {out / 'credits.txt'}")


def write_preview(path, frames, target, shape="circle"):
    """左は全コマの輪郭を平均したもの。揃っていれば、形の輪郭だけが白くくっきり残る。右は抜き出した12コマ"""
    import cv2
    import numpy as np
    import shapes

    H, W = frames[0].shape[:2]
    acc = np.zeros((H, W), np.float32)
    for f in frames:
        acc += shapes.edge_map(f)
    acc /= max(float(acc.max()), 1e-6)
    mean = cv2.cvtColor((np.sqrt(acc) * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    picks = [frames[round(i * (len(frames) - 1) / 11)] for i in range(min(12, len(frames)))]
    tile = 1080 // 4
    grid = np.full((tile * 3, tile * 4, 3), 24, np.uint8)
    r = target * min(W, H) * tile / max(W, H)
    for i, f in enumerate(picks):
        th = cv2.resize(f, (tile, round(tile * H / W)) if W >= H else (round(tile * W / H), tile))
        y0, x0 = (i // 4) * tile + (tile - th.shape[0]) // 2, (i % 4) * tile + (tile - th.shape[1]) // 2
        grid[y0:y0 + th.shape[0], x0:x0 + th.shape[1]] = th
        cx, cy = (i % 4) * tile + tile / 2, (i // 4) * tile + tile / 2
        guide = np.array(shapes.guide_points(shape, cx, cy, r), np.int32)
        cv2.polylines(grid, [guide], True, (0, 200, 255), 1, cv2.LINE_AA)  # 目安の形。物がこれに重なっていれば揃っている
    left = cv2.resize(mean, (round(grid.shape[0] * W / H), grid.shape[0]))
    cv2.imwrite(str(path), np.hstack([left, np.full((grid.shape[0], 8, 3), 24, np.uint8), grid]),
                [cv2.IMWRITE_JPEG_QUALITY, 85])


# ── make ─────────────────────────────────────────────

def cmd_make(args):
    need_cv()
    cmd_search(args)
    cmd_detect(args)
    cmd_render(args)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--out", required=True, help="作業フォルダ")

    def search_opts(sp):
        sp.add_argument("--shape", required=True, choices=list(QUERIES))
        sp.add_argument("--queries", help="検索語をカンマ区切りで。英語が当たりやすい。省くと形ごとの既定")
        sp.add_argument("--sources", help=f"使う所蔵先をカンマ区切りで。既定は全部: {','.join(sources.SOURCES)}")
        sp.add_argument("--per-query", type=int, default=4, help="1つの検索語で所蔵先ごとに取る数")
        sp.add_argument("--max-images", type=int, default=120, help="今回落とす画像の上限")

    def detect_opts(sp, shape=True):
        if shape:
            sp.add_argument("--shape", choices=list(QUERIES), help="省くと search のときの形")
        sp.add_argument("--min-score", type=float, default=0.5, help="これ未満の検出は外しておく")

    def render_opts(sp):
        sp.add_argument("--seconds", type=float, default=5.0)
        sp.add_argument("--fps", type=int, default=30)
        sp.add_argument("--hold", type=int, help="1枚を何コマ見せるか。省くと長さに合わせて決める（最小2）")
        sp.add_argument("--size", default="1080x1080", help="幅x高さ")
        sp.add_argument("--target", type=float, default=0.36, help="形の半径。画面の短い辺に対する割合")
        sp.add_argument("--order", choices=["manifest", "random", "brightness", "hue"], default="manifest")
        sp.add_argument("--seed", type=int, default=7)
        sp.add_argument("--background", choices=["auto", "extend", "blur", "black"], default="auto",
                        help="画像が届かない所の埋め方。auto は縁が無地なら縁の色を伸ばし、そうでなければぼかす")
        sp.add_argument("--min-coverage", type=float, default=0.3, help="画面をこの割合も埋められない画像は外す")
        sp.add_argument("--no-rotate", action="store_true", help="三角や星の向きを揃えない")
        sp.add_argument("--name", default="matchcut.mp4")

    sp = sub.add_parser("search", help="画像を探して落とす")
    common(sp)
    search_opts(sp)
    sp.set_defaults(func=cmd_search)

    sp = sub.add_parser("detect", help="形を見つけて一覧を作る")
    common(sp)
    detect_opts(sp)
    sp.set_defaults(func=cmd_detect)

    sp = sub.add_parser("pick", help="使う画像を選び直し、位置を手で直す")
    common(sp)
    sp.add_argument("--drop", help="外す番号をカンマ区切りで")
    sp.add_argument("--keep", help="戻す番号をカンマ区切りで")
    sp.add_argument("--set", action="append", help="番号:cx=0.5,cy=0.4,size=0.25 の形で位置を手で入れる")
    sp.set_defaults(func=cmd_pick)

    sp = sub.add_parser("render", help="揃えて動画にする")
    common(sp)
    render_opts(sp)
    sp.set_defaults(func=cmd_render)

    sp = sub.add_parser("make", help="search、detect、render を続けて回す")
    common(sp)
    search_opts(sp)
    detect_opts(sp, shape=False)
    render_opts(sp)
    sp.set_defaults(func=cmd_make)

    args = p.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
