"""退屈なスライド型プレゼン（boring_slide）のテスト

ブラウザで描くところは tools/shot.mjs で目で確かめる。ここでは、組み立てと台本の整合と数の取り違えを見る。
"""

import importlib.util
from pathlib import Path
import re
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "boring_slide"
SRC = KIT / "src"


def load_build():
    spec = importlib.util.spec_from_file_location("boring_slide_build", KIT / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_build_puts_every_part_into_one_page():
    b = load_build()
    html = b.build()
    assert "/*__CSS__*/" not in html and "<!--__JS__-->" not in html
    assert html.lstrip().startswith("<title>")
    # CDN の three.js 1本と、部品のファイルごとの <script>
    assert html.count("<script") == len(b.js_files()) + 1
    assert 'src="https://cdnjs.cloudflare.com/ajax/libs/three.js/0.160.1/three.min.js"' in html
    # 監督とシーンより後に boot が来る
    assert html.index("engine/director.js") < html.index("scenes/slide.js") < html.index("engine/boot.js")


def test_every_scene_in_the_story_is_registered():
    story = (SRC / "story.js").read_text(encoding="utf-8")
    used = re.findall(r"\{ scene: '([a-z_]+)'", story)
    registered = set()
    for f in (SRC / "scenes").glob("*.js"):
        registered |= set(re.findall(r"registerScene\(\{\s*id: '([a-z_]+)'", f.read_text(encoding="utf-8")))
    assert used, "台本にシーンがありません"
    assert set(used) <= registered, set(used) - registered


def test_html_ids_differ_by_more_than_case():
    # doctype の無い互換モードでは id の大文字小文字を区別しない。区別に頼る id があると取り違える
    ids = re.findall(r'id="([^"]+)"', (SRC / "shell.html").read_text(encoding="utf-8"))
    lowered = [i.lower() for i in ids]
    assert len(lowered) == len(set(lowered)), ids


def test_counts_drawn_in_the_scale_scene_match_the_story():
    # 円筒1本が1社、光の粒1つが1名、波紋1枚が1回。見出しの数と、描く数がずれていないか
    scale = (SRC / "scenes" / "scale.js").read_text(encoding="utf-8")
    nc = int(re.search(r"NC = (\d+)", scale).group(1))
    cols = int(re.search(r"COLS = (\d+)", scale).group(1))
    rows = int(re.search(r"ROWS = (\d+)", scale).group(1))
    nr = int(re.search(r"NR = (\d+)", scale).group(1))
    story = (SRC / "story.js").read_text(encoding="utf-8")
    assert f"[[約{nc}社]]" in story
    assert f"[[{cols * rows:,}名超]]" in story
    assert f"[[{nr}回超]]" in story


@pytest.mark.skipif(shutil.which("node") is None, reason="node が無い")
def test_javascript_parses():
    files = sorted(SRC.rglob("*.js"))
    for f in files:
        r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, f"{f.name}: {r.stderr}"
