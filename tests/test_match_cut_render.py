"""マッチカット動画のスキル（plugins/match-cut）の、形の検出から書き出しまでのテスト

合成した画像で確かめるので、ネットには出ない。
OpenCV が無い環境では、このファイルだけを飛ばす。ライセンスの見分けなどは test_match_cut.py が見る。
"""

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "plugins" / "match-cut" / "skills" / "match-cut"
sys.path.insert(0, str(SKILL / "scripts"))

# ── 形を見つけて揃える ───────────────────────────────

cv2 = pytest.importorskip("cv2")
np = pytest.importorskip("numpy")
shapes = pytest.importorskip("shapes")


def noisy(h=480, w=720, seed=1):
    rng = np.random.default_rng(seed)
    img = rng.normal(120, 25, (h, w, 3)).clip(0, 255).astype(np.uint8)
    return cv2.GaussianBlur(img, (0, 0), 3)


def polygon(n, r, cx, cy, rot, star=False):
    k = n * (2 if star else 1)
    pts = []
    for i in range(k):
        a = math.radians(-90 + rot) + i * 2 * math.pi / k
        rr = r * (0.42 if star and i % 2 else 1)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return np.array(pts, np.int32)


@pytest.mark.parametrize("cx,cy,r", [(420, 220, 120), (250, 260, 180)])
def test_detect_circle_finds_center_and_radius(cx, cy, r):
    img = noisy()
    cv2.circle(img, (cx, cy), r, (40, 40, 200), -1)
    a = shapes.detect(img, "circle")
    assert a is not None and a.score > 0.5
    assert abs(a.cx * 720 - cx) < 4 and abs(a.cy * 480 - cy) < 4
    assert abs(a.size * 480 - r) < 4


def test_detect_circle_returns_nothing_on_plain_noise():
    a = shapes.detect(noisy(seed=3), "circle")
    assert a is None or a.score < 0.5


@pytest.mark.parametrize("shape,n,star,rot,want", [
    ("triangle", 3, False, 17, -17),
    ("star", 5, True, 17, -17),
    ("square", 4, False, 107, 28),  # 正方形は辺が水平になる向き（頂点が -45 度）へ回す
])
def test_detect_polygon_angle(shape, n, star, rot, want):
    img = noisy()
    cv2.fillPoly(img, [polygon(n, 150, 360, 240, rot, star)], (220, 200, 30))
    a = shapes.detect(img, shape)
    assert a is not None and a.score > 0.5
    assert abs(a.cx * 720 - 360) < 5 and abs(a.cy * 480 - 240) < 5
    assert abs(a.angle - want) < 3


def test_align_moves_shape_to_center_at_target_size():
    img = noisy()
    cv2.circle(img, (600, 110), 90, (30, 160, 30), -1)  # 縁に寄せて、揃えると画面の上に隙間が出る位置
    a = shapes.detect(img, "circle").to_dict()
    frame, coverage = shapes.align(img, a, (600, 600), 0.3, background="black")
    again = shapes.detect(frame, "circle")
    assert abs(again.cx - 0.5) < 0.01 and abs(again.cy - 0.5) < 0.01
    assert abs(again.size - 0.3) < 0.015
    assert 0 < coverage < 1


def test_plain_border():
    plain = np.full((300, 400, 3), 230, np.uint8)
    cv2.circle(plain, (200, 150), 80, (20, 120, 200), -1)
    assert shapes.plain_border(plain)
    busy = np.random.default_rng(5).integers(0, 256, (300, 400, 3), dtype=np.uint8)
    assert not shapes.plain_border(busy)


# ── 通しで書き出す ───────────────────────────────────

@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg が無い")
def test_detect_pick_render_end_to_end(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    items = []
    for i in range(6):
        img = noisy(seed=10 + i)
        cv2.circle(img, (260 + 40 * i, 200 + 10 * i), 90 + 10 * i, (40 + 30 * i, 80, 200 - 20 * i), -1)
        name = f"{i + 1:03d}-met.jpg"
        cv2.imwrite(str(raw / name), img)
        items.append({"file": name, "source": "met", "source_name": "The Met", "id": str(i), "title": f"Coin {i}",
                      "page_url": f"https://met/{i}", "image_url": f"https://img/{i}.jpg", "license": "CC0 1.0"})
    (tmp_path / "manifest.json").write_text(json.dumps({"shape": "circle", "items": items}), encoding="utf-8")

    script = SKILL / "scripts" / "matchcut.py"

    def run(*args):
        proc = subprocess.run([sys.executable, str(script), *args, "--out", str(tmp_path)],
                              capture_output=True, text=True, timeout=120)
        assert proc.returncode == 0, proc.stderr
        return proc.stdout

    run("detect")
    anchors = json.loads((tmp_path / "anchors.json").read_text(encoding="utf-8"))
    assert all(a["keep"] for a in anchors)
    assert (tmp_path / "sheet-1.jpg").exists()

    run("pick", "--drop", "2", "--set", "3:cx=0.5,cy=0.5,size=0.2")
    anchors = {a["index"]: a for a in json.loads((tmp_path / "anchors.json").read_text(encoding="utf-8"))}
    assert anchors[2]["keep"] is False
    assert anchors[3]["manual"] and anchors[3]["cx"] == 0.5

    run("pick", "--keep", "4")
    # 外したもの、手で直したもの、戻したものは、厳しいしきい値で検出をやり直しても残る
    run("detect", "--min-score", "0.99")
    anchors = {a["index"]: a for a in json.loads((tmp_path / "anchors.json").read_text(encoding="utf-8"))}
    assert anchors[2]["keep"] is False and anchors[3]["cx"] == 0.5
    assert anchors[4]["keep"] is True
    assert anchors[5]["keep"] is False  # 人が触っていないものは、しきい値どおり外れる
    run("detect")

    run("render", "--seconds", "1", "--fps", "10", "--size", "320x240")
    probe = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                            "-show_entries", "stream=nb_read_frames,width,height", "-of", "json",
                            str(tmp_path / "matchcut.mp4")], capture_output=True, text=True, timeout=60)
    stream = json.loads(probe.stdout)["streams"][0]
    assert (stream["width"], stream["height"], int(stream["nb_read_frames"])) == (320, 240, 10)
    credits = json.loads((tmp_path / "credits.json").read_text(encoding="utf-8"))
    assert [c["index"] for c in credits] == [1, 3, 4, 5, 6]
    assert (tmp_path / "preview.jpg").exists()
    assert "Coin 0" in (tmp_path / "credits.txt").read_text(encoding="utf-8")
