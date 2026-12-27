"""フリオチLAB Web版の、AIの返事を待つ間の動きのテスト

組み立てた HTML を Chromium で開いて操作する。node と playwright が無い環境では飛ばす。
"""

from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]


def has_playwright():
    if not shutil.which("node"):
        return False
    check = "require('fs').accessSync(require('playwright').chromium.executablePath())"
    return subprocess.run(["node", "-e", check], cwd=ROOT, capture_output=True).returncode == 0


@pytest.mark.skipif(not has_playwright(), reason="node と playwright、Chromium が必要")
def test_answers_survive_while_waiting_for_ai(tmp_path):
    html = tmp_path / "furiochi-lab.html"
    subprocess.run([sys.executable, str(ROOT / "furiochi_lab" / "web" / "build.py"), str(html)], check=True, capture_output=True)
    result = subprocess.run(["node", str(ROOT / "tests" / "web_async_check.js"), str(html)],
                            cwd=ROOT, capture_output=True, text=True, timeout=90)
    assert result.returncode == 0, result.stdout + result.stderr
