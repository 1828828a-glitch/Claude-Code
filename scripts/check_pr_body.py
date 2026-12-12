#!/usr/bin/env python3
"""PR本文が、決めた見出しの順番と行数の上限を守っているかを見る

大量のPRを人が短い時間で読めるように、本文の形をそろえるための検査。
見出しの名前と順番、行数の上限は .github/pr-body-rules.json に書く。

  python3 scripts/check_pr_body.py --file /tmp/pr-body.md   # PRを作る前に手元で
  PR_BODY="..." python3 scripts/check_pr_body.py            # GitHub Actions から

GitHub Actions では PR_LABELS（ラベル名のJSON配列）と PR_AUTHOR も渡し、
.github/pr-body-rules.json の skipLabels と skipAuthors に当たれば検査を省く。

直すところが1つでもあれば終了コード1、使い方の誤りは2で終わる。
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
RULES_PATH = ROOT / ".github" / "pr-body-rules.json"

DEFAULTS = {
    "headings": ["Why", "What changed", "Scope", "Tradeoffs", "Blast Radius", "Verification"],
    "headingLevel": 2,
    "maxLines": 40,
    "countBlankLines": False,
    "requireSectionContent": True,
    "warnIfNoEvidenceInVerification": True,
    "skipLabels": ["skip-pr-body-check"],
    "skipAuthors": [],
}

COMMENT = re.compile(r"<!--.*?-->", re.S)
FENCE = re.compile(r"^\s*(```|~~~)")
EVIDENCE = re.compile(r"!\[[^\]]*\]\([^)]+\)|<img\s|<video\s|https?://", re.I)


def load_rules(path: Path | None = None) -> dict:
    path = path or RULES_PATH
    rules = dict(DEFAULTS)
    if path.is_file():
        rules.update(json.loads(path.read_text(encoding="utf-8")))
    return rules


def normalize(heading: str) -> str:
    """見出しの比較用。大文字小文字と、後ろの括弧の補足を無視する。Why（なぜ）も why も Why とみなす"""
    text = re.sub(r"\s*#+\s*$", "", heading)
    text = re.sub(r"\s*[（(][^）)]*[）)]\s*$", "", text)
    return text.strip().lower()


def check_body(body: str | None, rules: dict | None = None) -> dict:
    """{"errors": [...], "warnings": [...], "line_count": n} を返す"""
    rules = rules or DEFAULTS
    errors: list[str] = []
    warnings: list[str] = []
    text = COMMENT.sub("", (body or "").replace("\r\n", "\n").replace("\r", "\n"))
    lines = text.split("\n")

    if rules["countBlankLines"]:
        line_count = len(text.rstrip("\n").split("\n")) if text.strip() else 0
    else:
        line_count = sum(1 for line in lines if line.strip())
    if line_count > rules["maxLines"]:
        note = "" if rules["countBlankLines"] else "（空行は数えていません）"
        errors.append(
            f"本文が {line_count} 行あります。上限は {rules['maxLines']} 行です{note}。"
            "長いログや表は本文の外に出してください。"
        )

    level = rules["headingLevel"]
    heading_re = re.compile(rf"^#{{{level}}}\s+(.+)$")
    required = [normalize(h) for h in rules["headings"]]
    found: list[tuple[str, str]] = []  # (正規化した名前, 書かれたままの見出し)
    sections: dict[str, list[str]] = {}
    preamble: list[str] = []
    current = None
    in_fence = False

    for line in lines:
        if FENCE.match(line):
            in_fence = not in_fence
        m = None if in_fence or line.startswith("#" * (level + 1)) else heading_re.match(line)
        if m:
            current = normalize(m.group(1))
            found.append((current, m.group(1).strip()))
            sections.setdefault(current, [])
            continue
        (sections[current] if current else preamble).append(line)

    names = [name for name, _ in found]
    for label, name in zip(rules["headings"], required):
        count = names.count(name)
        if count == 0:
            errors.append(f"見出し「{label}」がありません。")
        elif count > 1:
            errors.append(f"見出し「{label}」が {count} 回あります。1回にしてください。")
    for name, label in found:
        if name not in required:
            errors.append(f"決められた見出し以外の「{label}」があります。内容は既存の見出しの下に入れてください。")

    seen = list(dict.fromkeys(n for n in names if n in required))
    if seen != [n for n in required if n in seen]:
        errors.append("見出しの順番が違います。正しい順番: " + " → ".join(rules["headings"]))

    if any(line.strip() for line in preamble):
        warnings.append("最初の見出しより前に文章があります。Why の中に入れると読みやすくなります。")

    if rules["requireSectionContent"]:
        for label, name in zip(rules["headings"], required):
            content = sections.get(name)
            if content is not None and not any(line.strip() for line in content):
                errors.append(f"「{label}」の中身が空です。書くことがなければ「なし」と書いてください。")

    if rules["warnIfNoEvidenceInVerification"]:
        verification = sections.get(normalize("Verification"))
        if verification is not None and not EVIDENCE.search("\n".join(verification)):
            warnings.append("Verification にキャプチャ・動画・リンクがありません。画面が変わる変更なら本文に貼ってください。")

    return {"errors": errors, "warnings": warnings, "line_count": line_count}


def skip_reason(rules: dict) -> str | None:
    try:
        labels = json.loads(os.environ.get("PR_LABELS") or "[]")
    except json.JSONDecodeError:
        labels = []
    if any(label in rules["skipLabels"] for label in labels):
        return f"ラベル {', '.join(rules['skipLabels'])} が付いているので、検査を省きました。"
    author = os.environ.get("PR_AUTHOR") or ""
    if author and author in rules["skipAuthors"]:
        return f"{author} のPRなので、検査を省きました。"
    return None


def report(result: dict, rules: dict) -> None:
    in_actions = os.environ.get("GITHUB_ACTIONS") == "true"
    for w in result["warnings"]:
        print(f"::warning title=PR本文::{w}" if in_actions else f"警告: {w}")
    for e in result["errors"]:
        print(f"::error title=PR本文::{e}" if in_actions else f"エラー: {e}")
    counts = f"{result['line_count']}/{rules['maxLines']} 行"
    summary = (
        f"PR本文の検査: 合格（{counts}）"
        if not result["errors"]
        else f"PR本文の検査: 直すところが {len(result['errors'])} 件（{counts}）"
    )
    print(summary)

    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if in_actions and step_summary:
        lines = [f"### {summary}"]
        lines += [f"- ❌ {e}" for e in result["errors"]]
        lines += [f"- ⚠️ {w}" for w in result["warnings"]]
        with open(step_summary, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PR本文の見出しと行数を確かめる")
    parser.add_argument("--file", type=Path, help="本文を書いたファイル。省くと環境変数 PR_BODY を読む")
    parser.add_argument("--rules", type=Path, help="設定ファイル。省くと .github/pr-body-rules.json")
    args = parser.parse_args(argv)

    if args.rules and not args.rules.is_file():
        print(f"設定ファイルが見つかりません: {args.rules}", file=sys.stderr)
        return 2
    rules = load_rules(args.rules)

    reason = skip_reason(rules)
    if reason:
        print(reason)
        return 0

    if args.file:
        body = args.file.read_text(encoding="utf-8")
    elif "PR_BODY" in os.environ:
        body = os.environ["PR_BODY"]
    else:
        print("--file か環境変数 PR_BODY で本文を渡してください。", file=sys.stderr)
        return 2

    result = check_body(body, rules)
    report(result, rules)
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
