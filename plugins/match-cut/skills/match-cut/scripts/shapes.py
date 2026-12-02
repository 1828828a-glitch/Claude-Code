"""画像の中から形を探し、その位置で画像を揃える。

位置は画像の大きさに依らない値で持つ。
  cx, cy  形の中心。画像の幅と高さに対する割合
  size    形の半径。画像の短い辺に対する割合
  angle   形を決まった向きにそろえるための回転。度で、画面上の時計回りが正
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field

import cv2
import numpy as np

# 形ごとの頂点の数。円は 0、星は外側の先端の数
VERTICES = {"circle": 0, "triangle": 3, "square": 4, "pentagon": 5, "hexagon": 6, "star": 5}
# 頂点をどの角度にそろえるか。-90 が真上、正方形は辺を水平にするので -45
CANON_ANGLE = {"triangle": -90, "square": -45, "pentagon": -90, "hexagon": -90, "star": -90}
DETECT_SIDE = 800


@dataclass
class Anchor:
    cx: float
    cy: float
    size: float
    angle: float = 0.0
    score: float = 0.0
    points: list = field(default_factory=list)

    def to_dict(self):
        d = asdict(self)
        for k in ("cx", "cy", "size", "angle", "score"):
            d[k] = round(d[k], 4)
        d["points"] = [[round(x, 4), round(y, 4)] for x, y in self.points]
        return d


def _prepare(img):
    """検出用に縮め、明るさと2つの色の軸に分ける。
    緑の硬貨と灰色の台のように、白黒にすると同じ明るさになる組み合わせも、色の軸なら縁が立つ。
    色の軸は Lab の a と b を明るさと同じくらいの差に引き伸ばす。色の無い画像では明るさだけを返す"""
    h, w = img.shape[:2]
    f = min(1.0, DETECT_SIDE / max(h, w))
    small = cv2.resize(img, (round(w * f), round(h * f)), interpolation=cv2.INTER_AREA) if f < 1 else img
    if small.ndim == 2:
        return [small]
    lab = cv2.cvtColor(small, cv2.COLOR_BGR2LAB)
    chans = [lab[..., 0]]
    for c in (lab[..., 1], lab[..., 2]):
        if float(c.std()) > 3:
            chans.append(np.clip(128 + (c.astype(np.float32) - 128) * 2.5, 0, 255).astype(np.uint8))
    return chans


def _canny(gray, keep=0.08):
    """しきい値を画像ごとに決める Canny。勾配の強いほうから keep の割合を輪郭の候補にする"""
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    gx = cv2.Sobel(blur, cv2.CV_32F, 1, 0)
    gy = cv2.Sobel(blur, cv2.CV_32F, 0, 1)
    high = max(8.0, float(np.percentile(np.abs(gx) + np.abs(gy), 100 * (1 - keep))))
    return cv2.Canny(blur, 0.4 * high, high)


def edge_map(img):
    """確認用の輪郭。0 か 1 の float で返す"""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    return (_canny(gray) > 0).astype(np.float32)


class _Gradient:
    """明るさや色の変わる強さと向き。円の縁なら、向きが中心から外へ揃う。
    画素ごとに、いちばん強く変わる軸の値を使う"""

    def __init__(self, chans):
        gxs, gys = [], []
        for c in chans:
            blur = cv2.GaussianBlur(c, (5, 5), 0)
            gxs.append(cv2.Sobel(blur, cv2.CV_32F, 1, 0))
            gys.append(cv2.Sobel(blur, cv2.CV_32F, 0, 1))
        gx, gy = np.stack(gxs), np.stack(gys)
        mags = np.hypot(gx, gy)
        pick = mags.argmax(axis=0)[None]
        self.gx = np.take_along_axis(gx, pick, 0)[0]
        self.gy = np.take_along_axis(gy, pick, 0)[0]
        self.mag = np.take_along_axis(mags, pick, 0)[0]
        self.thr = max(8.0, float(np.percentile(self.mag, 90)))


def _ring_support(g, cx, cy, r, n=180):
    """輪の上の何割に、輪に直角な向きの強い縁があるか。0 から 1"""
    h, w = g.mag.shape
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    nx, ny = np.cos(t), np.sin(t)
    offs = np.arange(-2, 3)[:, None]  # 輪の前後 2px までの縁を拾う
    xs, ys = cx + (r + offs) * nx, cy + (r + offs) * ny
    inside = ((xs >= 0) & (xs <= w - 1) & (ys >= 0) & (ys <= h - 1)).all(axis=0)
    if inside.mean() < 0.85:
        return 0.0
    xi, yi = xs[:, inside].round().astype(int), ys[:, inside].round().astype(int)
    mag = g.mag[yi, xi]
    best = mag.argmax(axis=0)
    cols = np.arange(xi.shape[1])
    bx, by = xi[best, cols], yi[best, cols]
    strength = np.clip(mag[best, cols] / g.thr, 0, 1)
    radial = np.abs(g.gx[by, bx] * nx[inside] + g.gy[by, bx] * ny[inside]) / np.maximum(mag[best, cols], 1e-6)
    facing = np.clip((radial - 0.7) / 0.25, 0, 1)
    return float((strength * facing).mean() * inside.mean())


def _circle_score(g, cx, cy, r, m):
    on = _ring_support(g, cx, cy, r)
    # 輪のすぐ内と外にも同じくらい縁があるなら、模様の多い場所をたまたま拾っただけと見る
    near = max(_ring_support(g, cx, cy, r * 0.85), _ring_support(g, cx, cy, r * 1.15))
    size_bonus = 0.6 + 0.4 * min(1.0, r / (0.3 * m))
    return (on - 0.3 * near) * size_bonus


def detect_circle(img):
    chans = _prepare(img)
    h, w = chans[0].shape
    m = min(h, w)
    grad = _Gradient(chans)
    cands = []
    for i, c in enumerate(chans):
        blur = cv2.medianBlur(c, 5)
        settings = ((cv2.HOUGH_GRADIENT_ALT, 300, 0.8), (cv2.HOUGH_GRADIENT_ALT, 150, 0.6),
                    (cv2.HOUGH_GRADIENT, 120, 40)) if i == 0 else ((cv2.HOUGH_GRADIENT_ALT, 150, 0.6),)
        for method, p1, p2 in settings:
            found = cv2.HoughCircles(blur, method, dp=1.5, minDist=m * 0.05, param1=p1, param2=p2,
                                     minRadius=int(m * 0.08), maxRadius=int(m * 0.6))
            if found is not None:
                cands += [tuple(map(float, c)) for c in found[0][:25]]
    if not cands:
        return None
    best = max(cands, key=lambda c: _circle_score(grad, *c, m))
    cx, cy, r = _refine_circle(grad, *best, m)
    score = _circle_score(grad, cx, cy, r, m)
    t = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    pts = [((cx + r * math.cos(a)) / w, (cy + r * math.sin(a)) / h) for a in t]
    return Anchor(cx / w, cy / h, r / m, 0.0, score, pts)


def _refine_circle(dist, cx, cy, r, m):
    """中心と半径を 1px 刻みで動かし、輪郭にいちばん乗る位置へ寄せる"""
    best = (_circle_score(dist, cx, cy, r, m), cx, cy, r)
    for _ in range(3):
        _, bx, by, br = best
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2):
                for dr in (-2, -1, 0, 1, 2):
                    s = _circle_score(dist, bx + dx, by + dy, br + dr, m)
                    if s > best[0]:
                        best = (s, bx + dx, by + dy, br + dr)
    return best[1:]


def _regular_polygon(n, star=False):
    pts = []
    for i in range(n * (2 if star else 1)):
        a = -math.pi / 2 + i * math.pi * 2 / (n * (2 if star else 1))
        r = 0.42 if (star and i % 2) else 1.0
        pts.append((100 + 80 * r * math.cos(a), 100 + 80 * r * math.sin(a)))
    return np.array(pts, np.float32).reshape(-1, 1, 2)


def _contour_masks(chans):
    for c in chans:
        blur = cv2.GaussianBlur(c, (5, 5), 0)
        yield cv2.dilate(_canny(c), np.ones((3, 3), np.uint8))
        _, th = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        yield th
        yield 255 - th


def detect_polygon(img, shape):
    n = VERTICES[shape]
    star = shape == "star"
    chans = _prepare(img)
    h, w = chans[0].shape
    template = _regular_polygon(n, star)
    best = None
    for mask in _contour_masks(chans):
        contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        for c in contours:
            area = cv2.contourArea(c)
            if not (0.015 * h * w < area < 0.85 * h * w):
                continue
            x, y, bw, bh = cv2.boundingRect(c)
            if x <= 2 or y <= 2 or x + bw >= w - 2 or y + bh >= h - 2:
                continue  # 画像の縁そのものを四角として拾わない
            peri = cv2.arcLength(c, True)
            for eps, tight in ((0.015, 1.0), (0.025, 0.92), (0.04, 0.8), (0.06, 0.65)):
                ap = cv2.approxPolyDP(c, eps * peri, True)
                convex = cv2.isContourConvex(ap)
                if len(ap) == n * (2 if star else 1) and convex != star:
                    break
            else:
                continue
            pts = ap.reshape(-1, 2).astype(float)
            # 輪郭が多角形にどれだけ収まるか。崩れた塊を無理に三角へ丸めたものは面積が合わない
            fit = max(0.0, 1 - 3 * abs(1 - area / max(cv2.contourArea(ap), 1e-6))) * tight
            size_bonus = 0.6 + 0.4 * min(1.0, math.sqrt(area / (h * w)) / 0.35)
            score = fit * _regularity(pts, ap, template, shape) * size_bonus
            if best is None or score > best[0]:
                best = (score, pts)
    if best is None:
        return None
    score, pts = best
    mom = cv2.moments(pts.astype(np.float32))
    cx, cy = mom["m10"] / mom["m00"], mom["m01"] / mom["m00"]
    dists = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy)
    tips = pts[np.argsort(dists)[-n:]] if star else pts
    r = float(np.hypot(tips[:, 0] - cx, tips[:, 1] - cy).mean())
    angle = _align_angle(tips, cx, cy, n, CANON_ANGLE[shape])
    m = min(h, w)
    return Anchor(cx / w, cy / h, r / m, angle, score, [(x / w, y / h) for x, y in pts])


def _corner_angles(pts):
    prev, nxt = np.roll(pts, 1, axis=0) - pts, np.roll(pts, -1, axis=0) - pts
    cos = (prev * nxt).sum(axis=1) / np.maximum(np.linalg.norm(prev, axis=1) * np.linalg.norm(nxt, axis=1), 1e-6)
    return np.degrees(np.arccos(np.clip(cos, -1, 1)))


def _regularity(pts, ap, template, shape):
    """形らしさ。正多角形そのものでなくてよい。
    ピラミッドや塔のような二等辺の三角は通し、針のように細いものだけを落とす"""
    if shape == "triangle":
        return float(np.clip((_corner_angles(pts).min() - 12) / 23, 0, 1))
    if shape == "square":
        corners = np.abs(_corner_angles(pts) - 90).max()
        sides = np.linalg.norm(pts - np.roll(pts, 1, axis=0), axis=1)
        aspect = sides.min() / max(sides.max(), 1e-6)
        return float(np.clip(1 - corners / 25, 0, 1) * np.clip((aspect - 0.55) / 0.35, 0, 1))
    diff = cv2.matchShapes(ap.astype(np.float32), template, cv2.CONTOURS_MATCH_I1, 0)
    return float(np.clip(1 - 2.5 * diff, 0, 1))


def guide_points(shape, cx, cy, r):
    """揃えた先の目安の形。確認用の絵に描く"""
    if shape == "circle":
        return [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 64, endpoint=False)]
    n = VERTICES[shape]
    k = n * (2 if shape == "star" else 1)
    pts = []
    for i in range(k):
        a = math.radians(CANON_ANGLE[shape]) + i * 2 * math.pi / k
        rr = r * (0.42 if shape == "star" and i % 2 else 1)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def _align_angle(tips, cx, cy, n, canon):
    """頂点が決まった角度に来るまでの回転。360/n ごとに同じ形なので、いちばん小さく回す"""
    period = 360.0 / n
    need = [canon - math.degrees(math.atan2(y - cy, x - cx)) for x, y in tips]
    # 周期 period の角度の平均を、円の上の平均として取る
    k = 360.0 / period
    sx = sum(math.cos(math.radians(a * k)) for a in need)
    sy = sum(math.sin(math.radians(a * k)) for a in need)
    mean = math.degrees(math.atan2(sy, sx)) / k
    return (mean + period / 2) % period - period / 2


def detect(img, shape):
    if shape == "circle":
        return detect_circle(img)
    if shape in CANON_ANGLE:
        return detect_polygon(img, shape)
    raise ValueError(f"知らない形: {shape}")


# ── 揃えて1コマにする ──────────────────────────────

def align(img, anchor, size, target, rotate=True, background="black"):
    """形の中心を画面の真ん中に、半径を target（画面の短い辺に対する割合）に合わせる。
    返すのは (1コマ, 画面のうち元画像で埋まった割合)"""
    W, H = size
    h, w = img.shape[:2]
    cx, cy = anchor["cx"] * w, anchor["cy"] * h
    r = anchor["size"] * min(w, h)
    s = target * min(W, H) / max(r, 1e-6)
    if s < 0.7:  # 大きく縮めるときは先に面積平均で縮め、ちらつきを抑える
        f = s / 0.9
        img = cv2.resize(img, (max(1, round(w * f)), max(1, round(h * f))), interpolation=cv2.INTER_AREA)
        cx, cy, s = cx * img.shape[1] / w, cy * img.shape[0] / h, 0.9
    M = cv2.getRotationMatrix2D((cx, cy), -anchor.get("angle", 0.0) if rotate else 0.0, s)
    M[0, 2] += W / 2 - cx
    M[1, 2] += H / 2 - cy
    if background == "auto":
        background = "extend" if plain_border(img) else "blur"
    border = cv2.BORDER_REPLICATE if background == "extend" else cv2.BORDER_CONSTANT
    frame = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC if s > 1 else cv2.INTER_LINEAR,
                           borderMode=border, borderValue=(0, 0, 0))
    mask = cv2.warpAffine(np.full(img.shape[:2], 255, np.uint8), M, (W, H), flags=cv2.INTER_NEAREST)
    coverage = float((mask > 0).mean())
    if background == "blur" and coverage < 0.999:
        bg = _cover(img, W, H)
        bg = cv2.GaussianBlur(bg, (0, 0), sigmaX=max(W, H) / 40)
        bg = (bg * 0.55).astype(np.uint8)
        alpha = cv2.GaussianBlur((mask > 0).astype(np.float32), (0, 0), 2)[..., None]
        frame = (frame * alpha + bg * (1 - alpha)).astype(np.uint8)
    return frame, coverage


def plain_border(img, band=0.04, limit=14.0):
    """画像の縁が無地か。博物館の撮影のように背景が一色なら、縁の色を伸ばしても継ぎ目が出ない"""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    h, w = gray.shape
    b = max(2, round(min(h, w) * band))
    strips = [gray[:b], gray[-b:], gray[:, :b].T, gray[:, -b:].T]
    return all(float(s.std()) < limit for s in strips) and \
        float(np.ptp([s.mean() for s in strips])) < 2 * limit


def _cover(img, W, H):
    h, w = img.shape[:2]
    f = max(W / w, H / h)
    big = cv2.resize(img, (math.ceil(w * f), math.ceil(h * f)))
    y0, x0 = (big.shape[0] - H) // 2, (big.shape[1] - W) // 2
    return big[y0:y0 + H, x0:x0 + W]


# ── 人が見て確かめるための絵 ──────────────────────

def draw_overlay(img, anchor, color):
    h, w = img.shape[:2]
    pts = np.array([[x * w, y * h] for x, y in anchor["points"]], np.int32)
    thick = max(2, round(min(h, w) / 150))
    if len(pts):
        cv2.polylines(img, [pts], True, color, thick, cv2.LINE_AA)
    c = (round(anchor["cx"] * w), round(anchor["cy"] * h))
    cv2.drawMarker(img, c, color, cv2.MARKER_CROSS, max(10, round(min(h, w) / 20)), thick)
    return img


def contact_sheet(cells, cols=5, cell=256):
    """cells は (番号, 画像, anchor か None, 使うか) の並び。番号つきの一覧を1枚にする"""
    rows = max(1, math.ceil(len(cells) / cols))
    sheet = np.full((rows * cell, cols * cell, 3), 24, np.uint8)
    for i, (num, img, anchor, keep) in enumerate(cells):
        h, w = img.shape[:2]
        f = (cell - 8) / max(h, w)
        thumb = cv2.resize(img, (max(1, round(w * f)), max(1, round(h * f))), interpolation=cv2.INTER_AREA)
        if anchor:
            draw_overlay(thumb, anchor, (60, 220, 60) if keep else (60, 60, 230))
        if not keep:
            thumb = (thumb * 0.45).astype(np.uint8)
        y0 = (i // cols) * cell + (cell - thumb.shape[0]) // 2
        x0 = (i % cols) * cell + (cell - thumb.shape[1]) // 2
        sheet[y0:y0 + thumb.shape[0], x0:x0 + thumb.shape[1]] = thumb
        label = str(num) + ("" if keep else " x")
        ox, oy = (i % cols) * cell + 6, (i // cols) * cell + 6
        cv2.rectangle(sheet, (ox, oy), (ox + 18 + 14 * len(label), oy + 30), (0, 0, 0), -1)
        cv2.putText(sheet, label, (ox + 6, oy + 23), cv2.FONT_HERSHEY_SIMPLEX, 0.75,
                    (255, 255, 255) if keep else (120, 120, 255), 2, cv2.LINE_AA)
    return sheet
