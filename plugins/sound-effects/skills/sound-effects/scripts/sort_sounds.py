#!/usr/bin/env python3
"""手で落とした効果音を、場面と感情のフォルダに仕分けして台帳を付ける。

  python3 sort_sounds.py scan  落とした音のフォルダ --library 効果音 --plan 仕分け案.csv
  python3 sort_sounds.py apply 落とした音のフォルダ --library 効果音 --plan 仕分け案.csv

scan は音の名前と長さを並べた仕分け案を書き出す。場面や感情の列を埋めてから apply にかける。
apply は元のファイルをコピーするだけで、動かしも消しもしない。通信もしない。
標準ライブラリだけで動く。
"""

import argparse
import csv
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unicodedata
import wave

AUDIO = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".aif", ".aiff"}
PLAN_COLUMNS = ["元ファイル", "長さ秒", "場面", "感情", "新しい名前", "入手元", "入手元URL", "ライセンス", "クレジット", "メモ"]
LEDGER_COLUMNS = ["保存先"] + PLAN_COLUMNS + ["指紋"]
LEDGER = "台帳.csv"
BAD_CHARS = set('/\\:*?"<>|')

# MP3 のフレームヘッダーを読むための表。kbps は [MPEG1か][レイヤー3] だけ持つ
KBPS = {
    True: [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320],
    False: [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160],
}
HZ = {3: [44100, 48000, 32000], 2: [22050, 24000, 16000], 0: [11025, 12000, 8000]}


class PlanError(Exception):
    """仕分けを進められないとき。1件でもあれば何もコピーしない"""


def mp3_seconds(path):
    data = path.read_bytes()
    pos = 0
    if data[:3] == b"ID3" and len(data) >= 10:
        size = 0
        for b in data[6:10]:
            size = size << 7 | b & 0x7F
        pos = 10 + size
    seconds = 0.0
    while pos + 4 <= len(data):
        b1, b2 = data[pos + 1], data[pos + 2]
        version, rate, bits = b1 >> 3 & 3, b2 >> 2 & 3, b2 >> 4
        if data[pos] != 0xFF or b1 & 0xE6 != 0xE2 or version == 1 or rate == 3 or bits in (0, 15):
            pos += 1
            continue
        mpeg1 = version == 3
        hz = HZ[version][rate]
        samples = 1152 if mpeg1 else 576
        seconds += samples / hz
        pos += samples // 8 * KBPS[mpeg1][bits] * 1000 // hz + (b2 >> 1 & 1)
    return seconds or None


def seconds_of(path):
    """長さを秒で返す。分からなければ None"""
    try:
        if path.suffix.lower() == ".wav":
            with wave.open(str(path)) as w:
                return w.getnframes() / w.getframerate()
        if path.suffix.lower() == ".mp3":
            return mp3_seconds(path)
    except (wave.Error, EOFError, ZeroDivisionError):
        pass
    if shutil.which("ffprobe"):
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path.resolve())],
            capture_output=True, text=True,
        ).stdout.strip()
        try:
            return float(out)
        except ValueError:
            pass
    return None


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def read_csv(path, needed):
    """見出しの並びと、(行番号, 中身) の並びを返す。needed の列が無ければ止める"""
    rows = []
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            columns = list(reader.fieldnames or [])
            if not set(needed) <= set(columns):
                raise PlanError(f"{path} の見出しに {'、'.join(needed)} の列がそろっていない。列の名前を元に戻すか、カンマ区切りのCSVで保存し直せば進める")
            if len(set(columns)) < len(columns):
                # 同じ見出しがあると、後ろの列の中身だけが残ってしまう
                raise PlanError(f"{path} の見出しに、同じ名前か空欄の列が2つ以上ある。別々の名前を付ければ進める")
            for row in reader:
                if None in row:
                    raise PlanError(f"{path} の{reader.line_num}行目は、見出しより列が多い。余分なカンマを消すか、カンマの入った欄を \" で囲めば進める")
                rows.append((reader.line_num, {k: (v or "").strip() for k, v in row.items()}))
    except UnicodeDecodeError:
        raise PlanError(f"{path} の文字コードが UTF-8 ではない。CSV UTF-8 の形式で保存し直せば進める") from None
    return columns, rows


def write_csv(path, columns, rows):
    # 別名で書き終えてから差し替える。途中で失敗しても、前の中身は壊れない
    path = path.resolve()
    temp = path.with_name(f".{path.name}.tmp")
    try:
        # BOM 付きにしておくと、Excel で開いても日本語が化けない
        with open(temp, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, columns, restval="", extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def read_ledger(library):
    """台帳の見出しと中身を返す。本人が足した列もそのまま残す"""
    path = library / LEDGER
    if not path.is_file():
        return LEDGER_COLUMNS, []
    columns, rows = read_csv(path, ["保存先", "指紋"])
    return LEDGER_COLUMNS + [c for c in columns if c not in LEDGER_COLUMNS], [row for _, row in rows]


def check_places(source, library, plan):
    if source.resolve().is_relative_to(library.resolve()):
        raise PlanError(f"落とした音のフォルダが、仕分け先の中か、仕分け先と同じ場所にある。別の場所に移せば進める：{source}")
    if plan.resolve() == (library / LEDGER).resolve():
        raise PlanError("仕分け案と台帳が同じファイルになる。--plan を別の名前にすれば進める")


def sounds_in(source, library):
    for path in sorted(source.rglob("*")):
        if path.suffix.lower() not in AUDIO or not path.is_file() or path.name.startswith("."):
            continue
        if path.resolve().is_relative_to(library.resolve()):
            continue
        yield path


def scan(source, library, plan):
    check_places(source, library, plan)
    if plan.exists():
        raise PlanError(f"{plan} はもうある。上書きすると書き込んだ内容が消える。--plan を別の名前にすれば進める")
    known = {row["指紋"] for row in read_ledger(library)[1]}
    rows, skipped = [], 0
    for path in sounds_in(source, library):
        mark = fingerprint(path)
        if mark in known:
            skipped += 1
            continue
        known.add(mark)
        seconds = seconds_of(path)
        rows.append({
            "元ファイル": path.relative_to(source).as_posix(),
            "長さ秒": "" if seconds is None else f"{seconds:.1f}",
        })
    write_csv(plan, PLAN_COLUMNS, rows)
    return rows, skipped


def safe_name(text, what, line):
    text = unicodedata.normalize("NFC", text)
    if text.startswith(".") or text.endswith((".", " ")) or any(c in BAD_CHARS or ord(c) < 32 for c in text):
        raise PlanError(f"{line}行目の{what}に、フォルダ名やファイル名に使えない文字が入る。{what}の列に別の名前を書けば進める：{text}")
    return text


def resolve_row(row, line, source, library):
    original = row.get("元ファイル", "")
    src = source / original
    if not original or not src.resolve().is_relative_to(source.resolve()) or not src.is_file():
        raise PlanError(f"{line}行目の元ファイルが見つからない：{original}")
    if src.suffix.lower() not in AUDIO:
        raise PlanError(f"{line}行目は音のファイルではない：{original}")
    if not row.get("場面"):
        raise PlanError(f"{line}行目の場面が空いている：{original}")
    folder = library / safe_name(row["場面"], "場面", line)
    if row.get("感情"):
        folder /= safe_name(row["感情"], "感情", line)
    name = safe_name(row.get("新しい名前") or src.stem, "新しい名前", line)
    if name.lower().endswith(src.suffix.lower()):
        name = name[: -len(src.suffix)]
    return src, folder / (name + src.suffix.lower())


def apply(source, library, plan):
    check_places(source, library, plan)
    columns, ledger = read_ledger(library)
    known = {row["指紋"] for row in ledger}
    plan_columns, rows = read_csv(plan, ["元ファイル", "場面"])
    columns = columns + [c for c in plan_columns if c not in columns]
    jobs, skipped = [], 0
    files, folders = {str(library / LEDGER).casefold()}, set()
    for line, row in rows:
        src, dst = resolve_row(row, line, source, library)
        mark = fingerprint(src)
        if mark in known:
            skipped += 1
            continue
        known.add(mark)
        key = str(dst).casefold()
        above = [p for p in dst.parents if p.is_relative_to(library)]
        above_keys = {str(p).casefold() for p in above}
        if key in files or os.path.lexists(dst):
            raise PlanError(f"{line}行目の保存先が、ほかの音と同じ名前になる。新しい名前の列に別の名前を書けば進める：{dst}")
        if key in folders or above_keys & files or any(os.path.lexists(p) and not p.is_dir() for p in above):
            raise PlanError(f"{line}行目の保存先で、フォルダとファイルの名前がぶつかる。場面、感情、新しい名前のどれかを変えれば進める：{dst}")
        files.add(key)
        folders |= above_keys
        jobs.append((src, dst, {**row, "保存先": dst.relative_to(library).as_posix(), "指紋": mark}))
    for src, dst, row in jobs:
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.copy2(src, dst)
            write_csv(library / LEDGER, columns, ledger + [row])
        except BaseException:
            # 台帳に載らない音を残さない。消すのは、いまコピーしたばかりのファイルだけ
            dst.unlink(missing_ok=True)
            raise
        ledger.append(row)
    return jobs, skipped


def main(argv=None):
    parser = argparse.ArgumentParser(description="手で落とした効果音を仕分けして台帳を付ける")
    parser.add_argument("command", choices=["scan", "apply"])
    parser.add_argument("source", type=Path, help="落とした音が入っているフォルダ")
    parser.add_argument("--library", type=Path, required=True, help="仕分け先のフォルダ")
    parser.add_argument("--plan", type=Path, required=True, help="仕分け案のCSV")
    args = parser.parse_args(argv)
    try:
        if not args.source.is_dir():
            raise PlanError(f"フォルダが見つからない：{args.source}")
        if args.command == "scan":
            rows, skipped = scan(args.source, args.library, args.plan)
            print(f"{len(rows)}件を {args.plan} に並べた。登録済みか重複で飛ばしたのは{skipped}件")
        else:
            if not args.plan.is_file():
                raise PlanError(f"仕分け案が見つからない：{args.plan}")
            jobs, skipped = apply(args.source, args.library, args.plan)
            print(f"{len(jobs)}件を {args.library} にコピーした。登録済みか重複で飛ばしたのは{skipped}件")
            missing = [job[2]["保存先"] for job in jobs if not job[2].get("入手元")]
            if missing:
                print(f"入手元が空の音が{len(missing)}件ある：" + "、".join(missing))
    except PlanError as e:
        print(f"止めた。{e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"止めた。ファイルの読み書きに失敗した：{e}", file=sys.stderr)
        if args.command == "apply":
            print("台帳に載った音はコピー済みで、原因を直して同じコマンドを動かせば残りから進む", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
