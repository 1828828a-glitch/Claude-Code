#!/usr/bin/env python3
"""画家名で公開ドメインの作品を探して、出典つきで保存する。

  find  画家名で探して一覧を出し、保存先に found.json を書く
  save  found.json から選んだ番号の画像を落とし、credits を書き足す
  get   find のあと、見つかったものを全部 save する

保存先の既定は ~/Pictures/pd-paintings/<画家名>。--out で変えられる。
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import museums  # noqa: E402
from museums import SIZES, SOURCES, Artwork, SourceError  # noqa: E402

KIND_JA = {"painting": "絵画", "print": "版画", "drawing": "素描", "any": "作品"}
MAGIC = [(b"\xff\xd8\xff", "jpg"), (b"\x89PNG", "png"), (b"GIF8", "gif"),
         (b"II*\x00", "tif"), (b"MM\x00*", "tif")]


def slug(text, limit=50):
    s = "-".join(museums.tokens(text))[:limit].strip("-")
    return s or "untitled"


def default_out(artist):
    base = os.environ.get("PD_PAINTINGS_DIR") or Path.home() / "Pictures" / "pd-paintings"
    return Path(base) / slug(artist, 60)


def parse_pick(spec, last):
    if not spec:
        return list(range(1, last + 1))
    out = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            out += range(int(a), int(b) + 1)
        else:
            out.append(int(part))
    bad = [n for n in out if not 1 <= n <= last]
    if bad:
        raise SystemExit(f"番号 {', '.join(map(str, bad))} は一覧に無い。1 から {last} までで選ぶ")
    return list(dict.fromkeys(out))


def image_ext(data):
    for head, ext in MAGIC:
        if data.startswith(head):
            return ext
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def _shorten(text, width):
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return text if len(text) <= width else text[: width - 1] + "…"


# ── find ─────────────────────────────────────────────

def cmd_find(args):
    if not re.search(r"[A-Za-z]", args.artist):
        raise SystemExit("画家名はローマ字か原語の綴りで渡す。葛飾北斎なら \"Katsushika Hokusai\" と書く")
    names = [s.strip() for s in args.sources.split(",")] if args.sources else museums.default_sources()
    unknown = [n for n in names if n not in SOURCES]
    if unknown:
        raise SystemExit(f"所蔵先 {', '.join(unknown)} は使えない。使えるのは {', '.join(SOURCES)}")
    out = Path(args.out) if args.out else default_out(args.artist)
    out.mkdir(parents=True, exist_ok=True)

    print(f"{args.artist} の{KIND_JA[args.kind]}を {len(names)} か所で探す", flush=True)
    if "nga" not in names and not museums.nga_ready():
        print("  ワシントン・ナショナル・ギャラリーも探すなら --sources met,cleveland,smk,nga を付ける。"
              "初回だけ公開データ約175MBを取り込む", flush=True)
    results, errors = museums.find(args.artist, args.kind, args.per_source, names, args.include_workshop)

    items = []
    for name in names:
        for art in results.get(name, []):
            items.append(asdict(art) | {"n": len(items) + 1})
    (out / "found.json").write_text(json.dumps({
        "artist": args.artist, "kind": args.kind, "include_workshop": args.include_workshop,
        "items": items, "errors": errors,
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    for name in names:
        label = SOURCES[name][1]
        if name in errors:
            print(f"  {label}: 0件  {errors[name]}")
        else:
            print(f"  {label}: {len(results.get(name, []))}件")
    print()
    for it in items:
        print(f"{it['n']:>3}  {SOURCES[it['source']][1]:<7} {_shorten(it['date'], 14):<14} "
              f"{_shorten(it['title'], 46):<46}  {_shorten(it['artist'], 30)}")
    print(f"\n一覧 {out / 'found.json'}")
    if not items:
        print("見つからなかった。綴りを変えるか、--kind any で版画や素描も含めて探す")
        if not args.include_workshop:
            print("工房作や共作として外れた作品なら、--include-workshop を付けると出てくる")
        return 1
    return 0


# ── save ─────────────────────────────────────────────

def download(art: Artwork, size, folder: Path):
    base = f"{art.source}-{slug(art.id, 30)}-{slug(art.title)}"
    for ext in {e for _, e in MAGIC} | {"webp"}:
        old = folder / f"{base}.{ext}"
        if old.exists():
            return old, "既にある"
    last = "画像の URL が無い"
    for url in art.image_urls(size):
        lock = museums.polite_wait(url)
        try:
            # 間隔を決められたホストでは、http_get の短い再試行で間隔を縮めないよう再試行しない
            retries = 0 if lock else 1
            data, _ = museums.http_get(url, headers={"Accept": "image/*"}, timeout=120, retries=retries, raw=True)
        except SourceError as e:
            last = str(e)
            continue
        finally:
            museums.polite_done(url, lock)
        ext = image_ext(data)
        if not ext:
            last = f"画像ではない応答 {url[:80]}"
            continue
        path = folder / f"{base}.{ext}"
        tmp = path.with_suffix(".part")
        tmp.write_bytes(data)
        tmp.replace(path)
        return path, url
    return None, last


def pixel_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


def write_credits(folder: Path, records, artist):
    (folder / "credits.json").write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    cols = ["file", "title", "artist", "date", "museum", "license", "page_url", "image_url", "credit"]
    with open(folder / "credits.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(records)
    lines = [f"{artist} の公開ドメインの作品と出典", "",
             "どの作品も、所蔵先が公開ドメインか CC0 と示して配っている画像。",
             "使うときは題名、作者、所蔵先を添えておくと、あとから出どころを辿れる。", ""]
    for i, r in enumerate(records, 1):
        lines += [f"{i}. {r['file']}",
                  f"   題名  {r['title']}",
                  f"   作者  {r['artist']}",
                  f"   制作  {r['date'] or '不明'}",
                  f"   所蔵  {r['museum']}",
                  f"   権利  {r['license']}",
                  f"   元のページ  {r['page_url']}"]
        if r.get("credit"):
            lines.append(f"   収蔵の経緯  {r['credit']}")
        lines.append("")
    (folder / "credits.txt").write_text("\n".join(lines), encoding="utf-8")


def contact_sheet(folder: Path, records, path, tile=240, cols=5):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None
    if not records:
        return None
    rows = (len(records) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tile, rows * (tile + 22)), (24, 24, 24))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.load_default(size=15)
    except TypeError:
        font = ImageFont.load_default()
    for i, r in enumerate(records):
        x, y = (i % cols) * tile, (i // cols) * (tile + 22)
        try:
            with Image.open(folder / r["file"]) as im:
                im = im.convert("RGB")
                im.thumbnail((tile - 8, tile - 8))
                sheet.paste(im, (x + (tile - im.width) // 2, y + (tile - im.height) // 2))
        except Exception:
            draw.text((x + 8, y + tile // 2), "unreadable", fill=(200, 80, 80), font=font)
        # 既定のフォントに無い字は四角に化けるので、ダッシュは半角にし、ほかは ? に置き換える
        caption = f"{i + 1}  {r['source']}  {r['date']}".translate({0x2013: "-", 0x2014: "-"})
        caption = caption.encode("latin-1", "replace").decode("latin-1")[:34]
        draw.text((x + 6, y + tile + 3), caption, fill=(230, 230, 230), font=font)
    sheet.save(path, quality=85)
    return path


def save_items(out: Path, found, picks, size):
    items = {it["n"]: it for it in found["items"]}
    credits_path = out / "credits.json"
    records = json.loads(credits_path.read_text(encoding="utf-8")) if credits_path.exists() else []
    have = {r["key"] for r in records}

    def one(n):
        it = dict(items[n])
        it.pop("n", None)
        art = Artwork(**it)
        path, how = download(art, size, out)
        return n, art, path, how

    saved = skipped = 0
    with ThreadPoolExecutor(4) as pool:
        for n, art, path, how in pool.map(one, picks):
            if path is None:
                skipped += 1
                print(f"  {n:>3} 飛ばした  {_shorten(art.title, 40)}  {how}")
                continue
            if art.key in have:
                print(f"  {n:>3} 既にある  {path.name}")
                continue
            px = pixel_size(path)
            records.append({
                "key": art.key, "file": path.name, "title": art.title, "artist": art.artist,
                "date": art.date, "kind": art.kind, "source": art.source,
                "museum": SOURCES[art.source][0], "license": art.license,
                "page_url": art.page_url, "credit": art.credit,
                "image_url": how if how.startswith("http") else (art.image_urls(size) or [""])[0],
                "pixels": f"{px[0]}x{px[1]}" if px else "",
            })
            have.add(art.key)
            saved += 1
            print(f"  {n:>3} 保存  {path.name}  {records[-1]['pixels']}")
    write_credits(out, records, found["artist"])
    sheet = contact_sheet(out, records, out / "sheet.jpg")
    print(f"\n保存した {saved}枚、飛ばした {skipped}枚。保存先には合わせて {len(records)}枚")
    print(f"出典 {out / 'credits.txt'}")
    if sheet:
        print(f"一覧の画像 {sheet}")
    return 0 if saved or records else 1


def load_found(out: Path):
    path = out / "found.json"
    if not path.exists():
        raise SystemExit(f"{path} が無い。先に find を回す")
    return json.loads(path.read_text(encoding="utf-8"))


def cmd_save(args):
    out = Path(args.out)
    found = load_found(out)
    picks = parse_pick(args.pick, len(found["items"]))
    print(f"{len(picks)}件を {args.size} の大きさで落とす", flush=True)
    return save_items(out, found, picks, args.size)


def cmd_get(args):
    code = cmd_find(args)
    if code:
        return code
    out = Path(args.out) if args.out else default_out(args.artist)
    args.out = str(out)
    args.pick = None
    return cmd_save(args)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def find_opts(sp):
        sp.add_argument("artist", help="画家名。ローマ字か原語の綴り")
        sp.add_argument("--kind", choices=list(KIND_JA), default="painting",
                        help="painting、print、drawing、any。既定は painting")
        sp.add_argument("--per-source", type=int, default=20, help="所蔵先ごとの上限。既定は20")
        sp.add_argument("--sources", help=f"カンマ区切りで {','.join(SOURCES)} から選ぶ。"
                        "既定は nga 以外の全部。nga は取り込み済みなら既定に入る")
        sp.add_argument("--include-workshop", action="store_true",
                        help="工房作、追随者の作、模写も含める")
        sp.add_argument("--out", help="保存先。既定は ~/Pictures/pd-paintings/<画家名>")

    def save_opts(sp):
        sp.add_argument("--size", choices=SIZES, default="large",
                        help="web は長辺600から1000、large は2500から4000、original は所蔵先の最大。"
                        "メトロポリタンは large が original と同じになる。既定は large")

    sp = sub.add_parser("find", help="画家名で探して一覧を出す")
    find_opts(sp)
    sp.set_defaults(func=cmd_find)

    sp = sub.add_parser("save", help="一覧から選んで保存する")
    sp.add_argument("--out", required=True, help="find で使った保存先")
    sp.add_argument("--pick", help="保存する番号。1,3,5-8 のように書く。省くと全部")
    save_opts(sp)
    sp.set_defaults(func=cmd_save)

    sp = sub.add_parser("get", help="探して、見つかったものを全部保存する")
    find_opts(sp)
    save_opts(sp)
    sp.set_defaults(func=cmd_get)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
