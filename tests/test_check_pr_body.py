"""scripts/check_pr_body.py（PR本文の見出しと行数の検査）のテスト"""

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_pr_body", ROOT / "scripts" / "check_pr_body.py")
cpb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cpb)

RULES = cpb.load_rules()

GOOD = """## Why
問い合わせフォームの送信ボタンが二重に押せて、同じ問い合わせが2件届いていた。

## What changed
送信中はボタンを押せなくし、送信中と表示するようにした。

## Scope
フォームの送信ボタンだけ。サーバー側の重複チェックは次のPRでやる。

## Tradeoffs
サーバー側だけで防ぐ案もあったが、押せたように見えるのが紛らわしいので画面側を先に直した。

## Blast Radius
問い合わせフォームのみ。

## Verification
手元で連打して1件だけ届くことを確かめた。
![送信中の表示](https://github.com/user-attachments/assets/example.png)
"""

BAD = """## What changed
送信ボタンを押せなくした。

## Why
二重送信があった。

## Notes
ついでにCSSも少し直した。

## Scope

## Verification
確かめた。
"""


def errors_of(body):
    return cpb.check_body(body, RULES)["errors"]


def test_rules_file_matches_template():
    template = (ROOT / ".github" / "pull_request_template.md").read_text(encoding="utf-8")
    headings = [line[3:].strip() for line in template.splitlines() if line.startswith("## ")]
    assert headings == RULES["headings"]


def test_good_body_passes():
    result = cpb.check_body(GOOD, RULES)
    assert result["errors"] == []
    assert result["warnings"] == []


def test_bad_body_lists_every_problem():
    result = cpb.check_body(BAD, RULES)
    joined = "\n".join(result["errors"])
    assert "「Tradeoffs」がありません" in joined
    assert "「Blast Radius」がありません" in joined
    assert "「Notes」があります" in joined
    assert "順番が違います" in joined
    assert "「Scope」の中身が空" in joined
    assert any("Verification" in w for w in result["warnings"])


def test_untouched_template_fails_on_empty_sections():
    template = (ROOT / ".github" / "pull_request_template.md").read_text(encoding="utf-8")
    result = cpb.check_body(template, RULES)
    assert sum("中身が空" in e for e in result["errors"]) == 6
    assert result["line_count"] == 6  # 説明コメントは数えず、見出しの6行だけ


def test_over_max_lines_fails_but_blank_lines_and_comments_do_not_count():
    base = cpb.check_body(GOOD, RULES)["line_count"]
    filler = "\n".join(f"- 項目{i}" for i in range(40 - base))  # ちょうど40行
    assert errors_of(GOOD.replace("## Scope", f"{filler}\n\n<!-- 説明 -->\n\n## Scope")) == []
    filler = "\n".join(f"- 項目{i}" for i in range(41 - base))  # 41行
    assert any("上限は 40 行" in e for e in errors_of(GOOD.replace("## Scope", f"{filler}\n\n## Scope")))


def test_heading_case_and_japanese_note_are_allowed():
    body = GOOD.replace("## Why", "## why（なぜ）").replace("## Blast Radius", "## Blast radius (影響範囲)")
    assert errors_of(body) == []


def test_headings_inside_code_fence_are_ignored():
    assert errors_of(GOOD.replace("## Tradeoffs", "```md\n## Extra\n```\n\n## Tradeoffs")) == []


def test_subheadings_are_allowed():
    assert errors_of(GOOD.replace("## Verification\n", "## Verification\n### Before / After\n")) == []


def test_duplicate_heading_fails():
    assert any("2 回" in e for e in errors_of(GOOD + "\n## Why\nもう一度\n"))


def test_empty_body_fails():
    assert len(errors_of(None)) == 6


def test_main_reads_file_and_returns_exit_code(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("PR_LABELS", raising=False)
    monkeypatch.delenv("PR_AUTHOR", raising=False)
    good, bad = tmp_path / "good.md", tmp_path / "bad.md"
    good.write_text(GOOD, encoding="utf-8")
    bad.write_text(BAD, encoding="utf-8")
    assert cpb.main(["--file", str(good)]) == 0
    assert cpb.main(["--file", str(bad)]) == 1
    assert "直すところが" in capsys.readouterr().out


def test_actions_mode_writes_annotations_and_summary(tmp_path, capsys, monkeypatch):
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    monkeypatch.setenv("PR_BODY", BAD)
    monkeypatch.setenv("PR_LABELS", json.dumps(["bug"]))
    monkeypatch.delenv("PR_AUTHOR", raising=False)
    assert cpb.main([]) == 1
    assert "::error title=PR本文::" in capsys.readouterr().out
    assert "❌" in summary.read_text(encoding="utf-8")


def test_skip_label_and_author(monkeypatch):
    monkeypatch.setenv("PR_BODY", "")
    monkeypatch.setenv("PR_LABELS", json.dumps(["skip-pr-body-check"]))
    assert cpb.main([]) == 0
    monkeypatch.setenv("PR_LABELS", "[]")
    monkeypatch.setenv("PR_AUTHOR", "dependabot[bot]")
    assert cpb.main([]) == 0
