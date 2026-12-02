#!/usr/bin/env python3
"""it's all code. literally.

A 40 second film in which every character on screen, apart from the
editor's line numbers, is cut from this file. The whale, the horse, the koi,
the deer and the cathedral are point clouds whose points are glyphs of the
source you are reading; only the glow, the light shafts and the backdrops
are painted. The sound is synthesised by the functions near the bottom.
Nothing is loaded except this file and a monospace font.

    python3 code_film/film.py                                      # 1080x1350
    python3 code_film/film.py --scale 0.5 --out code_film/out/p.mp4
    python3 code_film/film.py --still 9.5 --png code_film/out/w.png
"""
from __future__ import annotations

import argparse
import io
import keyword
import math
import multiprocessing as mp
import os
import subprocess
import sys
import tempfile
import time
import tokenize
import wave
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

TAU = 2.0 * math.pi
DURATION = 40.0
BASE_W, BASE_H = 1080, 1350
RW, RH = BASE_W, BASE_H

# ---------------------------------------------------------------- material --
# The only raw material: the text of this file, split into lines and tagged
# with a syntax class per character so it can be coloured like an editor.

K_PLAIN, K_KEY, K_STR, K_NUM, K_COM, K_OP, K_CALL, K_MOD, K_NAME, K_LINENO = range(10)
SYNTAX_RGB = np.array([
    [0.86, 0.89, 0.96],  # plain
    [1.00, 0.42, 0.76],  # keyword
    [0.58, 0.95, 0.52],  # string
    [1.00, 0.70, 0.32],  # number
    [0.46, 0.56, 0.62],  # comment
    [0.78, 0.86, 1.00],  # operator
    [0.40, 0.80, 1.00],  # call
    [0.98, 0.84, 0.42],  # module
    [0.82, 0.82, 1.00],  # name
    [0.30, 0.34, 0.40],  # line number
], np.float32)
MODULES = ("np", "math", "os", "sys", "Image", "ImageDraw", "ImageFont", "mp")


def _read_self():
    with open(os.path.abspath(__file__), encoding="utf-8") as fh:
        src = fh.read().encode("ascii", "replace").decode("ascii")
    lines = [ln.replace("\t", "    ").rstrip() for ln in src.splitlines()]
    cls = [np.zeros(len(ln), np.int8) for ln in lines]
    try:
        toks = list(tokenize.generate_tokens(io.StringIO("\n".join(lines) + "\n").readline))
    except (tokenize.TokenError, SyntaxError):
        toks = []
    for i, tk in enumerate(toks):
        name = tokenize.tok_name[tk.type]
        if tk.type == tokenize.NAME:
            if keyword.iskeyword(tk.string) or tk.string == "self":
                k = K_KEY
            elif tk.string in MODULES:
                k = K_MOD
            elif i + 1 < len(toks) and toks[i + 1].string == "(":
                k = K_CALL
            else:
                k = K_NAME
        elif tk.type == tokenize.STRING or name.startswith("FSTRING"):
            k = K_STR
        elif tk.type == tokenize.NUMBER:
            k = K_NUM
        elif tk.type == tokenize.COMMENT:
            k = K_COM
        elif tk.type == tokenize.OP:
            k = K_OP
        else:
            continue
        (r0, c0), (r1, c1) = tk.start, tk.end
        for r in range(r0, r1 + 1):
            if r - 1 >= len(lines):
                break
            a = c0 if r == r0 else 0
            b = c1 if r == r1 else len(lines[r - 1])
            cls[r - 1][a:b] = k
    return lines, cls


LINES, LINE_CLS = _read_self()
ASCII = "".join(chr(c) for c in range(32, 127))
CHARSET, CHAR_ID = ASCII, {c: i for i, c in enumerate(ASCII)}


def _codes(text):
    """Glyph ids for a string. Id 0 is the space, which is never drawn."""
    unknown = CHAR_ID.get("?", 0)
    return np.fromiter((CHAR_ID.get(c, unknown) for c in text), np.int32, len(text))


def _flatten(sep="   "):
    parts, cls, starts, pos = [], [], [], 0
    for ln, c in zip(LINES, LINE_CLS):
        starts.append(pos)
        parts.append(ln + sep)
        cls.append(np.concatenate([c, np.zeros(len(sep), np.int8)]))
        pos += len(ln) + len(sep)
    return _codes("".join(parts)), np.concatenate(cls), np.array(starts)


def text_block(nrow, ncol, line0=0):
    """A rectangle of source text: row r starts at a line of this file."""
    rows = CODE_ROWS[(line0 + np.arange(nrow)) % len(CODE_ROWS)]
    idx = (LINE_START[rows][:, None] + np.arange(ncol)[None, :]) % len(FLAT)
    return FLAT[idx], FLAT_CLS[idx]


def text_run(n, offset=0):
    """n consecutive visible characters of this file."""
    p = INK[(offset + np.arange(n)) % len(INK)]
    return FLAT[p], FLAT_CLS[p]


# ------------------------------------------------------------------ glyphs --

FONT_FILES = (
    "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
)
FONT_SIZES = (4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 16, 18, 20, 23, 26, 30, 34, 39, 45, 52, 60, 70)


def _build_atlas(charset, font_files, ref):
    path = next((p for p in font_files if os.path.exists(p)), None)
    atlas, heights = [], []
    for fs in FONT_SIZES:
        font = ImageFont.truetype(path, fs) if path else ImageFont.load_default()
        asc, desc = font.getmetrics()
        h, w = max(3, asc + desc), max(2, int(round(font.getlength(ref))))
        cells = np.zeros((len(charset), h, w), np.float32)
        for i, c in enumerate(charset[1:], 1):
            im = Image.new("L", (w, h), 0)
            ImageDraw.Draw(im).text((0, 0), c, fill=255, font=font)
            cells[i] = np.asarray(im, np.float32) / 255.0
        atlas.append(np.power(cells, 0.8))
        heights.append(h)
    return atlas, np.array(heights, np.float32), atlas[-1].shape[2] / atlas[-1].shape[1]


def use_material(lines, cls, charset=None, font_files=FONT_FILES, ref="M", extra=""):
    """Swap the raw material: the lines every shape is cut from, and the font that draws them.

    film.py calls this once with its own source. Another script can call it
    again with any text; ref is the character whose width sets the cell.
    """
    global LINES, LINE_CLS, CHARSET, CHAR_ID, FLAT, FLAT_CLS, LINE_START, CODE_ROWS, INK
    global ATLAS, CELL_H, CELL_MID, ASPECT
    LINES = list(lines)
    LINE_CLS = [np.asarray(c, np.int8) for c in cls]
    if charset is None:
        charset = "".join(sorted(set("".join(LINES) + extra) - {" "}))
    charset = " " + charset.replace(" ", "")
    CHARSET, CHAR_ID = charset, {c: i for i, c in enumerate(charset)}
    FLAT, FLAT_CLS, LINE_START = _flatten()
    CODE_ROWS = np.array([i for i, ln in enumerate(LINES) if len(ln.strip()) > 3])
    INK = np.nonzero(FLAT > 0)[0]
    ATLAS, CELL_H, ASPECT = _build_atlas(CHARSET, font_files, ref)
    CELL_MID = (CELL_H[:-1] + CELL_H[1:]) / 2
    if "page_layout" in globals():
        page_layout.cache_clear()


use_material(LINES, LINE_CLS, charset=ASCII)

# ------------------------------------------------------------------- maths --


def nrm(v):
    v = np.asarray(v, np.float64)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def clamp01(x):
    return np.clip(x, 0.0, 1.0)


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def ease(x):
    x = clamp01(x)
    return x * x * x * (x * (6 * x - 15) + 10)


def span(t, a, b):
    return clamp01((t - a) / (b - a))


def lerp(a, b, k):
    return np.asarray(a, np.float64) + (np.asarray(b, np.float64) - np.asarray(a, np.float64)) * k


def hsv(h, s, v):
    h = np.asarray(h, np.float64) % 1.0
    s = np.broadcast_to(np.asarray(s, np.float64), h.shape)
    v = np.broadcast_to(np.asarray(v, np.float64), h.shape)
    i = np.floor(h * 6).astype(int) % 6
    f = h * 6 - np.floor(h * 6)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r = np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return np.stack([r, g, b], -1).astype(np.float32)


def rand01(n, seed):
    return np.random.default_rng(seed).random(n)


def rand_dirs(n, seed):
    return nrm(np.random.default_rng(seed).normal(size=(n, 3)))


def inside_poly(poly, x, y):
    poly = np.asarray(poly, np.float64)
    x0, y0 = poly[:, 0], poly[:, 1]
    x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    dy = np.where(y1 == y0, 1e-12, y1 - y0)
    res = np.zeros(len(x), bool)
    for a in range(0, len(x), 20000):
        xs, ys = x[a:a + 20000, None], y[a:a + 20000, None]
        hit = ((y0 > ys) != (y1 > ys)) & (xs < (x1 - x0) * (ys - y0) / dy + x0)
        res[a:a + 20000] = hit.sum(1) % 2 == 1
    return res


def side_frames(T, ref=(0.0, 1.0, 0.0)):
    ref = np.asarray(ref, np.float64)
    N = ref - (T @ ref)[:, None] * T
    bad = np.linalg.norm(N, axis=1) < 1e-4
    if bad.any():
        alt = np.array([1.0, 0.0, 0.0])
        N[bad] = alt - (T[bad] @ alt)[:, None] * T[bad]
    N = nrm(N)
    return N, np.cross(T, N)


def bez(p0, p1, p2, m=24):
    s = np.linspace(0, 1, m)[:, None]
    p0, p1, p2 = (np.asarray(p, np.float64) for p in (p0, p1, p2))
    return (1 - s) ** 2 * p0 + 2 * (1 - s) * s * p1 + s ** 2 * p2


def seg(p0, p1, m=12):
    s = np.linspace(0, 1, m)[:, None]
    return np.asarray(p0, np.float64) * (1 - s) + np.asarray(p1, np.float64) * s


def profile(m, xs, ys):
    return np.interp(np.linspace(0, 1, m), xs, ys)


def circle(c, r, ax_u, ax_v, n=96, a0=0.0, a1=TAU):
    a = np.linspace(a0, a1, n)[:, None]
    return np.asarray(c, float) + r * (np.cos(a) * np.asarray(ax_u, float) + np.sin(a) * np.asarray(ax_v, float))


# ------------------------------------------------------------ text layouts --


class TubeText:
    """Rows of source text wrapped around a tube; each row runs along it."""

    def __init__(self, length, rmax, gh, line0=0, seed=0, rows=None):
        cw = gh * ASPECT
        ncol = max(2, int(length / cw))
        nrow = rows or max(3, int(TAU * rmax / (gh * 1.02)))
        ch, cl = text_block(nrow, ncol, line0)
        u, th = np.meshgrid((np.arange(ncol) + 0.5) / ncol, (np.arange(nrow) + 0.5) / nrow * TAU)
        keep = ch > 0
        self.u, self.th, self.ch, self.cls = u[keep], th[keep], ch[keep], cl[keep]
        self.rnd = rand01(self.u.size, seed)
        self.rmax, self.gh = rmax, gh

    def eval(self, C, R, ry=1.0, rz=1.0, ref=(0.0, 1.0, 0.0), thin=True):
        C, R = np.asarray(C, np.float64), np.asarray(R, np.float64)
        m = len(C)
        f = self.u * (m - 1)
        i0 = np.clip(f.astype(int), 0, m - 2)
        a = (f - i0)[:, None]
        T = nrm(np.gradient(C, axis=0))
        N, B = side_frames(T, ref)
        c = C[i0] * (1 - a) + C[i0 + 1] * a
        n = N[i0] * (1 - a) + N[i0 + 1] * a
        b = B[i0] * (1 - a) + B[i0 + 1] * a
        r = R[i0] * (1 - a[:, 0]) + R[i0 + 1] * a[:, 0]
        ct, st = np.cos(self.th)[:, None], np.sin(self.th)[:, None]
        P = c + r[:, None] * (ct * ry * n + st * rz * b)
        normal = nrm(ct * n / ry + st * b / rz)
        keep = self.rnd < np.clip(r / self.rmax * 1.6, 0.15, 1.0) if thin else np.ones(len(P), bool)
        return P[keep], normal[keep], keep


class SheetText:
    """Source text filling a flat polygon, like a page cut to a shape."""

    def __init__(self, poly, gh, line0=0, seed=0, holes=(), lead=1.0):
        poly = np.asarray(poly, np.float64)
        (u0, v0), (u1, v1) = poly.min(0), poly.max(0)
        cw, lh = gh * ASPECT, gh * lead
        ncol, nrow = int((u1 - u0) / cw) + 1, int((v1 - v0) / lh) + 1
        ch, cl = text_block(nrow, ncol, line0)
        U, V = np.meshgrid(u0 + (np.arange(ncol) + 0.5) * cw, v1 - (np.arange(nrow) + 0.5) * lh)
        U, V, ch, cl = U.ravel(), V.ravel(), ch.ravel(), cl.ravel()
        keep = ch > 0
        keep[keep] = inside_poly(poly, U[keep], V[keep])
        for hole in holes:
            k = np.nonzero(keep)[0]
            keep[k] = ~inside_poly(hole, U[k], V[k])
        self.uv = np.stack([U[keep], V[keep]], 1)
        self.ch, self.cls = ch[keep], cl[keep]
        self.rnd = rand01(len(self.ch), seed)
        self.gh = gh

    def place(self, origin, ax_u, ax_v):
        ax_u, ax_v = np.asarray(ax_u, np.float64), np.asarray(ax_v, np.float64)
        P = np.asarray(origin, np.float64) + self.uv[:, :1] * ax_u + self.uv[:, 1:] * ax_v
        return P, np.broadcast_to(nrm(np.cross(ax_u, ax_v)), P.shape)


def curve_text(pts, gh, offset=0, spacing=1.0):
    """Glyphs strung along a polyline, one character per step."""
    pts = np.asarray(pts, np.float64)
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    n = max(1, int(s[-1] / (gh * ASPECT * spacing)))
    q = (np.arange(n) + 0.5) * s[-1] / n
    P = np.stack([np.interp(q, s, pts[:, k]) for k in range(3)], 1)
    ch, cl = text_run(n, offset)
    return P, ch, cl, q / max(s[-1], 1e-9)


# ---------------------------------------------------------------- renderer --


def boxblur(a, r):
    for ax in (0, 1):
        a = np.moveaxis(a, ax, 0)
        p = np.concatenate([np.repeat(a[:1], r + 1, 0), a, np.repeat(a[-1:], r, 0)], 0)
        c = np.cumsum(p, 0, dtype=np.float32)
        a = np.moveaxis((c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1), 0, ax)
    return a


def _down2(a):
    h, w = a.shape[0] // 2, a.shape[1] // 2
    return a[:2 * h, :2 * w].reshape(h, 2, w, 2, -1).mean((1, 3))


def _up2(a, shape):
    u = a.repeat(2, 0).repeat(2, 1)[:shape[0], :shape[1]]
    ph, pw = shape[0] - u.shape[0], shape[1] - u.shape[1]
    if ph or pw:
        u = np.pad(u, ((0, ph), (0, pw), (0, 0)), mode="edge")
    return u


def bloom(img, levels=6):
    pyr, cur = [], img
    for _ in range(levels):
        if min(cur.shape[:2]) < 8:
            break
        cur = boxblur(_down2(cur), 1)
        pyr.append(cur)
    acc = pyr[-1]
    for lv in reversed(pyr[:-1]):
        acc = boxblur(_up2(acc, lv.shape), 1) + lv
    return boxblur(_up2(acc, img.shape), 1) / len(pyr)


@lru_cache(maxsize=4)
def vignette(W, H):
    y, x = np.ogrid[0:H, 0:W]
    r = np.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2))
    return (1 - 0.32 * np.clip(r - 0.4, 0, None) ** 1.4).astype(np.float32)


@lru_cache(maxsize=32)
def gradient(W, H, top, bottom):
    k = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    g = np.asarray(top, np.float32) * (1 - k) + np.asarray(bottom, np.float32) * k
    return np.broadcast_to(g, (H, W, 3))


def god_rays(W, H, t, rgb, amount=1.0):
    x = np.arange(W, dtype=np.float32)[None, :] / W
    y = np.arange(H, dtype=np.float32)[:, None] / H
    acc = np.zeros((H, W), np.float32)
    for k, (x0, w, a) in enumerate(((0.18, 0.05, 0.8), (0.33, 0.03, 0.6), (0.5, 0.07, 1.0),
                                    (0.64, 0.035, 0.7), (0.8, 0.05, 0.8), (0.92, 0.03, 0.5))):
        xc = x0 + 0.04 * math.sin(t * 0.5 + k * 1.7) + y * 0.35 * (x0 - 0.5)
        acc += a * np.exp(-((x - xc) / (w * (1 + y))) ** 2)
    acc *= (1 - y) ** 1.8
    return acc[..., None] * np.asarray(rgb, np.float32) * amount


class Canvas:
    """Collects glyphs in 3D, then splats them additively with bloom."""

    def __init__(self, W, H, t):
        self.W, self.H, self.t = W, H, t
        self.bg = np.zeros((H, W, 3), np.float32)
        self.exposure, self.bloom, self.fog, self.near = 1.3, 0.6, None, 0.08
        self.occlusion = None
        self.items = []
        self.camera((0, 0, 10), (0, 0, 0))

    def camera(self, eye, target, fov=40.0, roll=0.0):
        e = np.asarray(eye, np.float64)
        f = nrm(np.asarray(target, np.float64) - e)
        up = np.array([0.0, 1.0, 0.0])
        if abs(f @ up) > 0.999:
            up = np.array([0.0, 0.0, -1.0])
        r = nrm(np.cross(f, up))
        u = np.cross(r, f)
        cr, sr = math.cos(roll), math.sin(roll)
        self.eye, self.f, self.r, self.u = e, f, r * cr + u * sr, u * cr - r * sr
        self.foc = 0.5 * self.H / math.tan(math.radians(fov) / 2)

    def project(self, P):
        d = np.atleast_2d(np.asarray(P, np.float64)) - self.eye
        z = d @ self.f
        zs = np.where(np.abs(z) < 1e-6, 1e-6, z)
        return 0.5 * self.W + self.foc * (d @ self.r) / zs, 0.5 * self.H - self.foc * (d @ self.u) / zs, z

    def glyphs(self, P, gh, ch, col, inten=1.0, solid=False):
        P = np.asarray(P, np.float64).reshape(-1, 3)
        n = len(P)
        if n == 0:
            return
        ch = np.broadcast_to(np.asarray(ch, np.int64), (n,))
        gh = np.broadcast_to(np.asarray(gh, np.float64), (n,))
        col = np.broadcast_to(np.asarray(col, np.float32), (n, 3))
        inten = np.broadcast_to(np.asarray(inten, np.float64), (n,))
        sx, sy, z = self.project(P)
        ok = (z > self.near) & (ch > 0) & (inten > 0.002)
        if not ok.any():
            return
        sx, sy, z, gh, ch, col, inten = sx[ok], sy[ok], z[ok], gh[ok], ch[ok], col[ok], inten[ok]
        hpx = gh * self.foc / z
        if self.fog is not None:
            inten = inten * np.exp(-np.maximum(z - self.fog[0], 0.0) * self.fog[1])
        m = hpx + 2
        ok = (sx > -m) & (sx < self.W + m) & (sy > -m) & (sy < self.H + m)
        if ok.any():
            self.items.append((sx[ok], sy[ok], z[ok], hpx[ok], ch[ok], col[ok], inten[ok],
                               np.full(ok.sum(), solid)))

    def panel(self, corners, rgb, alpha=1.0):
        sx, sy, z = self.project(corners)
        if np.any(z <= self.near) or alpha <= 0:
            return
        im = Image.new("L", (self.W, self.H), 0)
        ImageDraw.Draw(im).polygon(list(zip(sx.tolist(), sy.tolist())), fill=int(255 * min(alpha, 1)))
        m = np.asarray(im, np.float32)[..., None] / 255.0
        self.bg = self.bg * (1 - m) + np.asarray(rgb, np.float32) * m

    def glow(self, P, radius, rgb, amount):
        sx, sy, z = self.project(P)
        if z[0] <= self.near:
            return
        rpx = radius * self.foc / z[0]
        y, x = np.ogrid[0:self.H, 0:self.W]
        g = np.exp(-(((x - sx[0]) ** 2 + (y - sy[0]) ** 2) / (rpx * rpx))).astype(np.float32)
        self.bg = self.bg + g[..., None] * np.asarray(rgb, np.float32) * amount

    def _occlude(self, sx, sy, z, inten, solid):
        tol, keep = self.occlusion
        c = max(3, int(round(self.H / 225)))
        gw, gh = self.W // c + 3, self.H // c + 3
        gx = np.clip((sx // c).astype(np.int64) + 1, 0, gw - 1)
        gy = np.clip((sy // c).astype(np.int64) + 1, 0, gh - 1)
        cell = gy * gw + gx
        zmin = np.full(gw * gh, np.inf)
        if solid.any():
            np.minimum.at(zmin, cell[solid], z[solid])
        g = zmin.reshape(gh, gw)
        pad = np.pad(g, 1, constant_values=np.inf)
        d = g.copy()
        for oy in (0, 1, 2):
            for ox in (0, 1, 2):
                d = np.minimum(d, pad[oy:oy + gh, ox:ox + gw])
        hidden = z > d.ravel()[cell] + tol
        return np.where(hidden, inten * keep, inten)

    def render(self):
        H, W = self.H, self.W
        light = np.zeros((H * W, 3), np.float32)
        if self.items:
            sx, sy, z, hpx, ch, col, inten, solid = (np.concatenate(a) for a in zip(*self.items))
            if self.occlusion is not None:
                inten = self._occlude(sx, sy, z, inten, solid)
            idx, val = self._splat(sx, sy, hpx, ch, col, inten)
            if len(idx):
                for k in range(3):
                    light[:, k] = np.bincount(idx, weights=val[:, k], minlength=H * W)
        light = light.reshape(H, W, 3)
        x = light + bloom(light) * self.bloom
        x = 1.0 - np.exp(-np.maximum(x, 0.0) * self.exposure)
        out = self.bg * (1.0 - x) + x
        return out * vignette(W, H)[..., None]

    def _splat(self, sx, sy, hpx, ch, col, inten):
        W, H = self.W, self.H
        inten = np.where(hpx < CELL_H[0], inten * (hpx / CELL_H[0]) ** 2, inten)
        b = np.searchsorted(CELL_MID, hpx)
        out_i, out_v = [], []
        for bi in np.unique(b):
            sel = np.nonzero(b == bi)[0]
            A = ATLAS[bi]
            h, w = A.shape[1:]
            dy, dx = np.arange(h)[None, :, None], np.arange(w)[None, None, :]
            step = max(1, 2_500_000 // (h * w))
            for c0 in range(0, len(sel), step):
                s = sel[c0:c0 + step]
                ix = np.rint(sx[s] - w / 2).astype(np.int64)[:, None, None]
                iy = np.rint(sy[s] - h / 2).astype(np.int64)[:, None, None]
                m = A[ch[s]] * inten[s, None, None].astype(np.float32)
                X, Y = ix + dx, iy + dy
                v = (m > 0.003) & (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
                g = np.nonzero(v)[0]
                out_i.append((Y * W + X)[v])
                out_v.append(m[v][:, None] * col[s][g])
        if not out_i:
            return np.zeros(0, np.int64), np.zeros((0, 3), np.float32)
        return np.concatenate(out_i), np.concatenate(out_v)


LIGHT = nrm(np.array([0.35, 1.0, 0.45]))


def shade(cv, P, N, amb=0.25, dif=0.9, rim=0.6, back=0.12, light=LIGHT, graze=0.0):
    V = nrm(cv.eye - P)
    ndv = np.sum(N * V, 1)
    k = amb + dif * np.clip(N @ light, 0, 1) + rim * (1 - np.abs(ndv)) ** 3
    if graze:
        k = k * smooth(np.abs(ndv) / graze)  # planes seen edge-on would pile up into bright lines
    return np.where(ndv < 0, k * back, k)


# ------------------------------------------------------------------ models --


class Whale:
    L, R = 14.0, 1.5

    def __init__(self, gh=0.115):
        self.gh = gh
        self.body = TubeText(self.L * 1.08, self.R, gh, line0=60, seed=11)
        u = np.linspace(0, 1, 28)
        top = 0.44 * (1 - u) ** 0.5 + 0.045 * np.sin(u * 40) * (u > 0.08) * (1 - u)
        bot = -0.24 * (1 - u) ** 0.8
        fin = np.concatenate([np.stack([u * 4.4, top], 1), np.stack([u[::-1] * 4.4, bot[::-1]], 1)])
        self.fin = SheetText(fin, gh * 0.9, line0=380, seed=12)
        right = [(0.0, 0.14), (0.35, 0.9), (0.75, 1.75), (1.15, 2.45), (1.38, 2.8), (1.55, 2.62),
                 (1.55, 2.1), (1.38, 1.4), (1.22, 0.7), (1.32, 0.2), (1.22, 0.0)]
        self.fluke = SheetText(right + [(a, -b) for a, b in reversed(right)], gh * 0.9, line0=520, seed=13)

    @staticmethod
    def radius(s):
        a = np.sin(np.clip(s / 0.64, 0, 1) * np.pi / 2) ** 1.7
        b = np.sin(np.clip((1 - s) / 0.36, 0, 1) * np.pi / 2) ** 0.5
        return 0.08 + (Whale.R - 0.08) * np.where(s < 0.64, a, b)

    def build(self, t):
        """Glyph parts in model space: head at +x, back at +y."""
        m = 110
        s = np.linspace(0, 1, m)
        wave_ = np.sin(TAU * 0.3 * t - 4.2 * (1 - s))
        C = np.stack([(s - 0.6) * self.L, 0.75 * (1 - s) ** 2.4 * wave_ + 0.06 * math.sin(TAU * 0.3 * t),
                      np.zeros(m)], 1)
        R = self.radius(s)
        P, N, keep = self.body.eval(C, R, ry=0.86, rz=1.0)
        parts = [(P, N, self.body.ch[keep], self.body.cls[keep], 0, np.zeros(len(P)))]
        T = nrm(np.gradient(C, axis=0))
        Nf, Bf = side_frames(T)
        i = int(0.62 * (m - 1))
        flap = 0.16 * math.sin(TAU * 0.3 * t + 1.0)
        for side in (1, -1):
            root = C[i] + R[i] * (-0.45 * Nf[i] + 0.85 * side * Bf[i])
            d = nrm(-0.42 * T[i] + (-0.8 + flap) * Nf[i] + 0.42 * side * Bf[i])
            FP, FN = self.fin.place(root, d, nrm(T[i] - (T[i] @ d) * d))
            parts.append((FP, FN, self.fin.ch, self.fin.cls, 1, np.zeros(len(FP))))
        FP, FN = self.fluke.place(C[0] + 0.1 * T[0], -T[0], nrm(Bf[0]))
        parts.append((FP, FN, self.fluke.ch, self.fluke.cls, 2, np.zeros(len(FP))))
        j = int(0.87 * (m - 1))
        eyes = []
        for side in (1, -1):
            th = side * (math.pi / 2 + 0.3)
            en = nrm(math.cos(th) * Nf[j] / 0.86 + math.sin(th) * Bf[j])
            E = C[j] + R[j] * (math.cos(th) * 0.86 * Nf[j] + math.sin(th) * Bf[j]) + en * 0.02
            a2 = nrm(np.cross(en, T[j]))
            pts, chs, cls, rad = [], [], [], []
            for k in range(8):
                rho = 0.035 + 0.05 * k
                n = max(5, int(TAU * rho / (0.05 * ASPECT)))
                a = np.arange(n) / n * TAU + k * 0.7
                pts.append(E + rho * (np.cos(a)[:, None] * T[j] + 0.8 * np.sin(a)[:, None] * a2))
                c, cl = text_run(n, 900 + k * 37)
                chs.append(c)
                cls.append(cl)
                rad.append(np.full(n, rho))
            P = np.concatenate(pts)
            parts.append((P, np.broadcast_to(en, P.shape), np.concatenate(chs), np.concatenate(cls), 3,
                          np.concatenate(rad)))
            eyes.append((E, en))
        return parts, eyes


class Rig:
    """A skeleton of tubes; each bone is skinned with its own rows of code."""

    def __init__(self, pose_fn, gh, seed):
        self.pose_fn, self.gh, self.layouts = pose_fn, gh, {}
        for i, (key, C, R, _ry, _rz, _ref) in enumerate(pose_fn(0.0)):
            length = np.linalg.norm(np.diff(C, axis=0), axis=1).sum()
            self.layouts[key] = TubeText(length, max(R.max(), gh * 0.6), gh, line0=seed * 97 + i * 41,
                                         seed=seed * 13 + i)

    def build(self, t):
        Ps, Ns, chs, cls, ids = [], [], [], [], []
        for i, (key, C, R, ry, rz, ref) in enumerate(self.pose_fn(t)):
            lay = self.layouts[key]
            P, N, keep = lay.eval(C, R, ry, rz, ref)
            Ps.append(P)
            Ns.append(N)
            chs.append(lay.ch[keep])
            cls.append(lay.cls[keep])
            ids.append(np.full(len(P), i))
        return np.concatenate(Ps), np.concatenate(Ns), np.concatenate(chs), np.concatenate(cls), np.concatenate(ids)


def _leg(key, hip, th1, th2, l1, l2, r1, r2):
    knee = np.asarray(hip) + l1 * np.array([math.sin(th1), -math.cos(th1), 0.0])
    hoof = knee + l2 * np.array([math.sin(th2), -math.cos(th2), 0.0])
    fwd = (1.0, 0.0, 0.0)
    return [(key + "u", seg(hip, knee, 10), profile(10, [0, 1], [r1, r2 * 1.3]), 1.0, 1.0, fwd),
            (key + "l", seg(knee, hoof, 10), profile(10, [0, 0.8, 1], [r2, r2 * 0.8, r2 * 1.1]), 1.0, 1.0, fwd)]


def horse_pose(t):
    f = 2.1
    ph = TAU * f * t
    bob, pitch = 0.1 * math.sin(ph + 0.5), 0.05 * math.sin(ph + 2.0)
    nod = 0.08 * math.sin(ph + 1.0)
    out = [
        ("body", bez((-1.25, 1.78, 0), (0.0, 1.62, 0), (1.2, 1.86, 0), 28),
         profile(28, [0, .12, .35, .6, .85, 1], [.3, .5, .5, .47, .5, .36]), 1.0, 0.78, (0, 1, 0)),
        ("neck", bez((0.95, 1.95, 0), (1.45, 2.45 + 0.05 * math.sin(ph), 0), (1.8, 3.0 + nod * 0.5, 0), 18),
         profile(18, [0, .5, 1], [.36, .27, .2]), 1.0, 0.7, (0, 1, 0)),
        ("head", bez((1.72, 3.08 + nod * 0.5, 0), (2.05, 2.86 + nod, 0), (2.42, 2.4 + nod * 1.4, 0), 16),
         profile(16, [0, .5, 1], [.19, .16, .11]), 1.0, 0.8, (0, 1, 0)),
        ("mane", bez((0.9, 2.25, 0), (1.35, 2.78 + 0.08 * math.sin(ph + 2), 0), (1.7, 3.25 + nod * 0.5, 0), 18),
         profile(18, [0, 1], [.09, .05]), 1.0, 0.6, (0, 1, 0)),
        ("tail", bez((-1.3, 1.95, 0), (-1.95, 1.85 + 0.15 * math.sin(ph), 0),
                     (-2.35, 1.2 + 0.25 * math.sin(ph - 1.2), 0.05 * math.sin(ph)), 18),
         profile(18, [0, .4, 1], [.13, .1, .05]), 1.0, 1.0, (0, 1, 0)),
    ]
    for side in (1, -1):
        out.append(("ear%d" % side, seg((1.8, 3.14 + nod * 0.5, 0.08 * side), (1.74, 3.42 + nod * 0.5, 0.11 * side), 6),
                    profile(6, [0, 1], [.05, .012]), 1.0, 1.0, (1, 0, 0)))
    for key, hip, phase, front in (("fl", (0.95, 1.55, 0.2), 0.5, True), ("fr", (0.95, 1.55, -0.2), 0.62, True),
                                   ("rl", (-1.0, 1.65, 0.2), 0.0, False), ("rr", (-1.0, 1.65, -0.2), 0.12, False)):
        a = ph + TAU * phase
        th1 = 0.62 * math.sin(a)
        bend = max(0.0, math.sin(a + 1.3)) ** 1.5
        th2 = th1 - 1.15 * bend if front else th1 + 0.85 * bend
        out += _leg(key, hip, th1, th2, 0.75 if front else 0.85, 0.8, 0.17, 0.065)
    M = rot_z(pitch)
    piv = np.array([0.0, 1.75, 0.0])
    return [(k, (C - piv) @ M.T + piv + np.array([0, bob, 0]), R, ry, rz, ref) for k, C, R, ry, rz, ref in out]


def _deer_turn(t):
    yaw = 0.38 * math.sin(TAU * 0.16 * t + 0.4)
    dip = 0.06 * math.sin(TAU * 0.11 * t)
    piv = np.array([0.72, 1.7, 0.0])
    M = rot_y(yaw) @ rot_z(dip)
    return lambda P: (np.asarray(P, np.float64) - piv) @ M.T + piv


def deer_pose(t):
    turn = _deer_turn(t)
    breath = 1.0 + 0.025 * math.sin(TAU * 0.4 * t)
    out = [
        ("body", bez((-0.98, 1.6, 0), (0.0, 1.42, 0), (0.88, 1.64, 0), 26),
         profile(26, [0, .08, .3, .55, .8, .93, 1], [.18, .34, .36, .33, .4, .36, .24]) * breath, 1.1, 0.78,
         (0, 1, 0)),
        ("neck", turn(bez((0.68, 1.74, 0), (0.98, 2.2, 0), (1.05, 2.62, 0), 16)),
         profile(16, [0, .3, 1], [.3, .19, .13]), 1.0, 0.75, (0, 1, 0)),
        ("head", turn(bez((1.0, 2.7, 0), (1.25, 2.62, 0), (1.52, 2.43, 0), 14)),
         profile(14, [0, .5, 1], [.14, .11, .062]), 1.0, 0.8, (0, 1, 0)),
        ("tail", bez((-0.95, 1.66, 0), (-1.05, 1.62, 0), (-1.1, 1.5, 0), 6), profile(6, [0, 1], [.08, .03]),
         1.0, 1.0, (0, 1, 0)),
    ]
    for side in (1, -1):
        out.append(("ear%d" % side, turn(seg((1.05, 2.78, 0.1 * side), (0.97, 2.96, 0.32 * side), 6)),
                    profile(6, [0, .5, 1], [.03, .07, .015]), 1.0, 1.0, (0, 1, 0)))
    for key, hip, front in (("fl", (0.65, 1.38, 0.15), True), ("fr", (0.6, 1.38, -0.15), True),
                            ("rl", (-0.75, 1.44, 0.15), False), ("rr", (-0.72, 1.44, -0.15), False)):
        sway = 0.04 * math.sin(TAU * 0.4 * t + hip[0])
        if front:
            out += _leg(key, hip, 0.06 + sway, -0.03, 0.62, 0.78, 0.12, 0.04)
        else:
            out += _leg(key, hip, -0.38 + sway, 0.22, 0.6, 0.86, 0.15, 0.04)
    return out


def deer_antlers(t):
    """Branching curves above the deer's head, as polylines."""
    turn = _deer_turn(t)
    curves = []
    for side in (1, -1):
        base = np.array([1.05, 2.83, 0.09 * side])
        s = np.linspace(0, 1, 30)[:, None]
        beam = base + np.concatenate([-0.4 * s + 0.55 * s ** 2, 1.05 * s - 0.1 * s ** 3, side * (0.32 * s + 0.1 * s ** 2)], 1)
        curves.append(beam)
        for at, d, ln in ((0.1, (0.7, 0.35, 0.05), 0.28), (0.35, (0.35, 0.8, 0.1), 0.38),
                          (0.58, (0.3, 0.85, 0.2), 0.34), (0.8, (0.45, 0.75, -0.1), 0.26)):
            p0 = beam[int(at * 29)]
            dv = nrm(np.array([d[0], d[1], d[2] * side]))
            tip = p0 + dv * ln
            curves.append(bez(p0, p0 + dv * ln * 0.5 + np.array([0, 0.04, 0]), tip, 10))
    return [turn(c) for c in curves]


class Koi:
    L = 3.0

    def __init__(self, seed, gh=0.045):
        self.seed = seed
        self.body = TubeText(self.L, 0.42, gh, line0=700 + seed * 50, seed=seed)
        fan = [(0, 0.06), (0.45, 0.42), (0.9, 0.64), (0.82, 0.22), (0.7, 0.0), (0.82, -0.22), (0.9, -0.64),
               (0.45, -0.42), (0, -0.06)]
        self.tail = SheetText(fan, gh * 0.9, line0=760 + seed * 30, seed=seed + 1)
        self.fin = SheetText([(0, 0.05), (0.32, 0.28), (0.48, 0.12), (0.36, -0.04), (0, -0.04)], gh * 0.9,
                             line0=800 + seed * 20, seed=seed + 2)
        u, th = self.body.u, self.body.th
        top = np.cos(th) > -0.25
        f = np.sin(11 * u + seed * 2.1) + 0.8 * np.sin(23 * u + 2.5 * np.sin(th) + seed)
        self.red = (f > 0.25) & top | ((u < 0.13) & top & (seed % 2 == 0))

    @staticmethod
    def radius(s):
        a = np.sin(np.clip((s + 0.05) / 0.35, 0, 1) * np.pi / 2) ** 0.6
        return 0.42 * a * (1 - smooth((s - 0.35) / 0.65) * 0.85)

    def build(self, t, center, rp, phi0, sense):
        m = 60
        s = np.linspace(0, 1, m)
        phi = phi0 + sense * 0.55 * t - sense * s * self.L / rp
        rad = rp + 0.16 * s ** 1.5 * np.sin(TAU * 1.5 * t - 7 * s + self.seed)
        C = np.stack([center[0] + rad * np.cos(phi), np.full(m, -0.25), center[2] + rad * np.sin(phi)], 1)
        P, N, keep = self.body.eval(C, self.radius(s), ry=0.6, rz=1.0)
        red = self.red[keep]
        col = np.where(red[:, None], np.array([1.0, 0.32, 0.12]), np.array([0.96, 0.94, 0.9]))
        T = nrm(np.gradient(C, axis=0))
        Nf, Bf = side_frames(T)
        flap = 0.35 * math.sin(TAU * 1.5 * t + self.seed)
        lat = nrm(Bf[-1] * math.cos(flap) + T[-1] * math.sin(flap) * 0.4)
        TP, TN = self.tail.place(C[-1] + 0.05 * (C[-1] - C[-2]), -T[-1], lat)
        fins = []
        for side in (1, -1):
            root = C[12] + side * Bf[12] * 0.3
            d = nrm(-T[12] * 0.6 + side * Bf[12])
            fins.append(self.fin.place(root, d, nrm(T[12] - (T[12] @ d) * d)))
        Ps = [P, TP] + [f[0] for f in fins]
        Ns = [N, TN] + [f[1] for f in fins]
        chs = [self.body.ch[keep], self.tail.ch] + [self.fin.ch] * 2
        cols = [col, np.broadcast_to([1.0, 0.55, 0.35], TP.shape)] + [np.broadcast_to([0.95, 0.9, 0.85], f[0].shape)
                                                                   for f in fins]
        return np.concatenate(Ps), np.concatenate(Ns), np.concatenate(chs), np.concatenate(cols)


def pointed_arch(cx, hw, y0, hs, m=24):
    """Outline of an equilateral Gothic arch, from the left foot to the right foot."""
    la = np.linspace(math.pi, 2 * math.pi / 3, m)
    ra = np.linspace(math.pi / 3, 0.0, m)
    left = np.stack([cx + hw + 2 * hw * np.cos(la), hs + 2 * hw * np.sin(la)], 1)
    right = np.stack([cx - hw + 2 * hw * np.cos(ra), hs + 2 * hw * np.sin(ra)], 1)
    return np.concatenate([[[cx - hw, y0]], left, right, [[cx + hw, y0]]])


def _poly3(poly2, z):
    return np.concatenate([poly2, np.full((len(poly2), 1), z)], 1)


class Cathedral:
    """A Gothic front whose stones are lines of this file."""

    FW, FH, GA = 8.0, 18.0, 27.0          # central front: half width, wall height, gable apex
    TX, TW, TH, SA, TD = 11.0, 3.0, 28.0, 41.0, 6.0   # towers: centre x, half width, height, spire apex, depth
    ROSE = (16.0, 3.8)

    def __init__(self, gh=0.26):
        self.gh = gh
        P, N, ch, cls, kind, rnd = [], [], [], [], [], []
        FW, FH, GA, TX, TW, TH, SA, TD = self.FW, self.FH, self.GA, self.TX, self.TW, self.TH, self.SA, self.TD
        z0, z1 = 0.6, 0.6 - TD

        def add(p, n, c, k, kd, seed):
            P.append(p)
            N.append(np.broadcast_to(n, p.shape) if np.ndim(n) == 1 else n)
            ch.append(c)
            cls.append(k)
            kind.append(np.full(len(p), kd))
            rnd.append(rand01(len(p), seed))

        ry, rr = self.ROSE
        ring = np.linspace(0, TAU, 64)
        rose = np.stack([rr * np.cos(ring), ry + rr * np.sin(ring)], 1)
        oculus = np.stack([1.2 * np.cos(ring), 23.3 + 1.2 * np.sin(ring)], 1)
        portal = pointed_arch(0, 2.8, 0, 5.0)
        front = SheetText([(-FW, 0), (FW, 0), (FW, FH), (0, GA), (-FW, FH)], gh, line0=0, seed=1,
                          holes=(rose, oculus, portal))
        p, n = front.place((0, 0, 0), (1, 0, 0), (0, 1, 0))
        add(p, n, front.ch, front.cls, 0, 1)
        for side in (1, -1):
            cx = TX * side
            lancets = [pointed_arch(cx, 0.8, 10.0, 14.5), pointed_arch(cx, 0.8, 18.0, 22.5)]
            sp = pointed_arch(cx, 1.4, 0, 4.0)
            tw = SheetText([(cx - TW, 0), (cx + TW, 0), (cx + TW, TH), (cx - TW, TH)], gh, line0=300 + side * 50,
                           seed=2 + side, holes=lancets + [sp])
            p, n = tw.place((0, 0, z0), (1, 0, 0), (0, 1, 0))
            add(p, n, tw.ch, tw.cls, 0, 3 + side)
            for i, lp in enumerate(lancets):
                g = SheetText(lp, gh * 0.8, line0=900 + i * 20 + side * 7, seed=40 + i + side)
                p, n = g.place((0, 0, z0 + 0.02), (1, 0, 0), (0, 1, 0))
                add(p, n, g.ch, g.cls, 2, 40 + i + side)
            sd = SheetText([(0, 0), (TD, 0), (TD, TH), (0, TH)], gh, line0=500 + side * 30, seed=6 + side)
            if side > 0:
                p, n = sd.place((cx + TW, 0, z0), (0, 0, -1), (0, 1, 0))
            else:
                p, n = sd.place((cx - TW, 0, z1), (0, 0, 1), (0, 1, 0))
            add(p, n, sd.ch, sd.cls, 0, 7 + side)
            apex = np.array([cx, SA, (z0 + z1) / 2])
            corners = [(cx - TW, TH, z0), (cx + TW, TH, z0), (cx + TW, TH, z1), (cx - TW, TH, z1)]
            for f in range(4):
                A, B = np.array(corners[f], float), np.array(corners[(f + 1) % 4], float)
                mid = (A + B) / 2
                L, Hh = np.linalg.norm(B - A), np.linalg.norm(apex - mid)
                tri = SheetText([(0, 0), (L, 0), (L / 2, Hh)], gh, line0=600 + f * 31 + side * 9, seed=20 + f + side)
                p, n = tri.place(A, nrm(B - A), nrm(apex - mid))
                add(p, n, tri.ch, tri.cls, 0, 20 + f + side)
            for px in (cx - TW, cx + TW):
                pin = SheetText([(-0.5, 0), (0.5, 0), (0, 5.0)], gh * 0.8, line0=700 + int(px), seed=30)
                p, n = pin.place((px, TH, z0 + 0.05), (1, 0, 0), (0, 1, 0))
                add(p, n, pin.ch, pin.cls, 0, 31)
            # nave wall and roof running back from the towers
            wins = [pointed_arch(z, 0.9, 6.5, 11.5) for z in np.arange(3.0, 28.0, 4.0)]
            wall = SheetText([(0, 0), (29, 0), (29, FH - 1), (0, FH - 1)], gh * 1.1, line0=1000 + side * 40,
                             seed=50 + side, holes=wins)
            slope = np.array([-FW * side, GA - 3 - (FH - 1), 0.0])
            roof = SheetText([(0, 0), (29, 0), (29, np.linalg.norm(slope)), (0, np.linalg.norm(slope))], gh * 1.2,
                             line0=1200 + side * 40, seed=60 + side)
            if side > 0:
                wp_o, wp_u = (FW, 0, z1), (0, 0, -1)
                rf_o = (FW, FH - 1, z1)
            else:
                wp_o, wp_u = (-FW, 0, z1 - 29), (0, 0, 1)
                rf_o = (-FW, FH - 1, z1 - 29)
            p, n = wall.place(wp_o, wp_u, (0, 1, 0))
            add(p, n, wall.ch, wall.cls, 0, 50 + side)
            p, n = roof.place(rf_o, wp_u, nrm(slope))
            add(p, n, roof.ch, roof.cls, 0, 61 + side)
            for i, wpoly in enumerate(wins):
                g = SheetText(wpoly, gh * 0.8, line0=1400 + i * 13, seed=70 + i)
                p, n = g.place(np.asarray(wp_o) + np.array([0.02 * side, 0, 0]), wp_u, (0, 1, 0))
                add(p, n, g.ch, g.cls, 2, 70 + i)
            # side portal archivolts
            for k in range(4):
                arc = pointed_arch(cx, 1.4 + 0.28 * k, 0, 4.0)
                q, c, cl, _ = curve_text(_poly3(arc, z0 + 0.1 + 0.05 * k), gh * 0.85, offset=1500 + k * 90)
                add(q, np.array([0, 0, 1.0]), c, cl, 3, 80 + k)
        for k in range(5):
            arc = pointed_arch(0, 2.8 + 0.25 * k, 0, 5.0)
            q, c, cl, _ = curve_text(_poly3(arc, 0.1 + 0.06 * k), gh * 0.9, offset=2000 + k * 120)
            add(q, np.array([0, 0, 1.0]), c, cl, 3, 90 + k)
        for px in (-FW, FW):
            pin = SheetText([(-0.45, 0), (0.45, 0), (0, 4.5)], gh * 0.8, line0=760, seed=33)
            p, n = pin.place((px, FH, 0.2), (1, 0, 0), (0, 1, 0))
            add(p, n, pin.ch, pin.cls, 0, 34)
        ground = SheetText([(-40, -30), (40, -30), (40, 30), (-40, 30)], gh * 2.2, line0=1700, seed=99)
        p, n = ground.place((0, -0.05, -10), (1, 0, 0), (0, 0, -1))
        keep = rand01(len(p), 98) < 0.35
        add(p[keep], np.array([0, 1.0, 0]), ground.ch[keep], ground.cls[keep], 5, 99)
        self.P, self.N = np.concatenate(P), np.concatenate(N)
        self.ch, self.cls = np.concatenate(ch), np.concatenate(cls)
        self.kind, self.rnd = np.concatenate(kind), np.concatenate(rnd)
        self.gh_arr = np.where(self.kind == 5, gh * 2.0, gh)
        k = np.nonzero(self.kind == 3)[0]
        self.arch_rank = np.zeros(len(self.P))
        self.arch_rank[k] = np.abs(self.P[k, 2])


class Silhouette:
    """A soft 2D mask rasterised from a point cloud, for projection mapping."""

    def __init__(self, xy, res=(160, 90)):
        self.lo, self.hi = xy.min(0) - 0.2, xy.max(0) + 0.2
        self.res = res
        gx = ((xy[:, 0] - self.lo[0]) / (self.hi[0] - self.lo[0]) * (res[0] - 1)).astype(int)
        gy = ((xy[:, 1] - self.lo[1]) / (self.hi[1] - self.lo[1]) * (res[1] - 1)).astype(int)
        g = np.bincount(gy * res[0] + gx, minlength=res[0] * res[1]).reshape(res[1], res[0]).astype(np.float32)
        g = boxblur(boxblur((g > 0).astype(np.float32)[..., None], 2), 1)[..., 0]
        self.grid = np.clip(g * 1.8, 0, 1)

    def sample(self, x, y):
        fx = (x - self.lo[0]) / (self.hi[0] - self.lo[0]) * (self.res[0] - 1)
        fy = (y - self.lo[1]) / (self.hi[1] - self.lo[1]) * (self.res[1] - 1)
        ok = (fx >= 0) & (fx < self.res[0] - 1) & (fy >= 0) & (fy < self.res[1] - 1)
        out = np.zeros(len(x), np.float32)
        out[ok] = self.grid[fy[ok].astype(int), fx[ok].astype(int)]
        return out


@lru_cache(maxsize=1)
def whale_model():
    return Whale()


@lru_cache(maxsize=1)
def horse_rig():
    return Rig(horse_pose, 0.055, seed=3)


@lru_cache(maxsize=1)
def deer_rig():
    return Rig(deer_pose, 0.045, seed=5)


@lru_cache(maxsize=1)
def koi_pair():
    return Koi(0), Koi(1)


@lru_cache(maxsize=1)
def cathedral_model():
    return Cathedral()


@lru_cache(maxsize=1)
def whale_silhouette():
    parts, _ = whale_model().build(0.8)
    xy = np.concatenate([p[0][:, :2] for p in parts[:4]])
    return Silhouette(xy)


@lru_cache(maxsize=1)
def lily_pads():
    rng = np.random.default_rng(8)
    pads = []
    for i, (x, z, r) in enumerate(((-3.6, -1.2, 1.0), (3.4, 1.8, 1.25), (-1.0, 3.6, 0.8), (2.4, -3.1, 0.9),
                                   (-3.2, 2.9, 0.7), (4.4, -0.9, 0.65), (0.6, -4.2, 0.75), (-4.6, -3.6, 1.1),
                                   (0.0, 0.0, 0.55))):
        a0 = rng.uniform(0, TAU)
        ang = np.linspace(a0 + 0.3, a0 + TAU - 0.3, 48)
        poly = np.concatenate([[[0.0, 0.0]], np.stack([r * np.cos(ang), r * np.sin(ang)], 1)])
        pads.append((np.array([x, 0.0, z]), SheetText(poly, 0.065, line0=1100 + i * 17, seed=200 + i)))
    return pads


# ------------------------------------------------------------------ timing --
# Times shared by the picture and the soundtrack, so clicks land on keys and
# booms land on bursts.

SCENES = (
    ("editor", 0.0, 3.0, 0.0),
    ("stream", 3.0, 5.5, 0.35),
    ("whale", 5.5, 11.5, 0.4),
    ("vortex", 11.5, 12.5, 0.2),
    ("horse", 12.5, 15.0, 0.0),
    ("koi", 15.0, 17.5, 0.0),
    ("deer", 17.5, 20.5, 0.0),
    ("spiral", 20.5, 21.5, 0.0),
    ("sphere", 21.5, 22.5, 0.0),
    ("torus", 22.5, 23.5, 0.0),
    ("mandala", 23.5, 25.0, 0.0),
    ("tunnel", 25.0, 26.0, 0.0),
    ("cathedral", 26.0, 36.5, 0.0),
    ("dissolve", 36.5, 38.0, 0.0),
    ("coda", 38.0, 40.0, 0.7),
)
BEAT_CUTS = tuple(s[1] for s in SCENES if 12.4 < s[1] < 26.5)
CATHEDRAL_CUES = (1.0, 2.5, 3.7, 5.0, 6.5, 8.0, 9.0)
FIREWORKS = ((35.0, -15.0, 45.0, 0), (35.3, 14.0, 48.0, 1), (35.62, -1.0, 52.0, 2),
             (35.95, -8.0, 41.0, 1), (36.25, 8.0, 42.0, 3), (36.6, -13.0, 50.0, 2))
FW_RGB = np.array([[1.0, 0.3, 0.8], [1.0, 0.78, 0.3], [0.4, 0.9, 1.0], [0.6, 1.0, 0.5]], np.float32)
INTRO_LINE = 1
OUTRO_LINE = max(i for i, ln in enumerate(LINES) if ln.startswith("# it's all code"))
INTRO_TYPING, OUTRO_TYPING = (0.1, 1.3, 3), (38.6, 39.6, 4)


def typing_times(which):
    line = INTRO_LINE if which == "intro" else OUTRO_LINE
    t0, t1, seed = INTRO_TYPING if which == "intro" else OUTRO_TYPING
    n = max(1, len(LINES[line]))
    gaps = np.random.default_rng(seed).gamma(4.0, 1.0, n)
    return t0 + (t1 - t0) * np.cumsum(gaps) / gaps.sum()


# ------------------------------------------------------------------ scenes --


@lru_cache(maxsize=64)
def page_layout(line0, nrows, ncols=92):
    cols, rows, chs, cls, lines = [], [], [], [], []
    for j in range(nrows):
        li = (line0 + j) % len(LINES)
        text = LINES[li][:ncols]
        for codes, c0, k in ((_codes(text), 0, LINE_CLS[li][:ncols]),
                             (_codes("%4d" % (li + 1)), -6, np.full(4, K_LINENO, np.int8))):
            if not len(codes):
                continue
            keep = codes > 0
            cols.append((np.arange(len(codes)) + c0)[keep])
            rows.append(np.full(keep.sum(), j))
            chs.append(codes[keep])
            cls.append(k[keep])
            lines.append(np.full(keep.sum(), li))
    return tuple(np.concatenate(a) for a in (cols, rows, chs, cls, lines))


def draw_page(cv, origin, yaw, line0, nrows, gh, alpha=1.0, typing=None, peel=0.0, ncols=92):
    if alpha <= 0.01:
        return
    cols, rows, ch, cls, lines = page_layout(line0, nrows, ncols)
    au, av = rot_y(yaw) @ np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    an = np.cross(au, av)
    cw, lh = gh * ASPECT, gh
    inten = np.full(len(ch), alpha)
    if typing is not None:
        line, typed, t = typing
        on = lines == line
        inten = np.where(on & (cols >= typed), 0.0, inten)
        crow = np.nonzero(on)[0]
        if len(crow) and (t * 2.2) % 1 < 0.62:
            cp = np.asarray(origin) + (typed * cw - cw * 0.5) * au - rows[crow[0]] * lh * av
            cv.glyphs([cp], gh * 1.1, CHAR_ID.get("|", 1), (0.9, 0.95, 1.0), 1.6 * alpha)
    P = np.asarray(origin) + (cols * cw)[:, None] * au - (rows * lh)[:, None] * av
    if peel > 0:
        rr = rand01(nrows, line0 + 7)[rows]
        P = P + an * (peel ** 2 * (3 + 12 * rr))[:, None] + au * (peel ** 2 * 4 * (rr - 0.5))[:, None]
        inten = inten * (1 + 1.5 * peel)
    cv.panel([np.asarray(origin) + a * au + b * av for a, b in
              ((-7 * cw, lh), (ncols * cw, lh), (ncols * cw, -nrows * lh), (-7 * cw, -nrows * lh))],
             (0.05, 0.055, 0.075), alpha * (1 - peel) * 0.9)
    cv.glyphs(P, gh, ch, SYNTAX_RGB[cls], inten)


EXTRA_PAGES = (((5.5, 9.5, -12.0), -0.5, 200), ((-19.0, 5.0, -9.0), 0.6, 420),
               ((-7.0, -7.5, -19.0), 0.25, 640), ((11.0, -5.0, -25.0), -0.35, 860))


def scene_editor(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.03, 0.035, 0.05), (0.01, 0.012, 0.018)).copy()
    cv.exposure, cv.bloom = 1.4, 0.35
    k = ease(span(u, 1.0, 3.0))
    eye = lerp((-0.3, 0.0, 18.4), (7.5, 3.0, 11.0), k)
    cv.camera(eye, lerp((-0.3, 0.0, 0.0), (-1.0, 0.5, -3.0), k), 40.0, roll=-0.12 * k)
    typed = int(np.searchsorted(typing_times("intro"), cv.t, side="right"))
    peel = span(u, 2.2, 3.0)
    draw_page(cv, (-5.0, 6.6, 0.0), 0.0, 0, 54, 0.25, 1.0, typing=(INTRO_LINE, typed, cv.t), peel=peel)
    fade = smooth(span(u, 1.2, 2.0))
    for pos, yaw, l0 in EXTRA_PAGES:
        draw_page(cv, pos, yaw, l0, 40, 0.25, fade * 0.75, peel=peel)


@lru_cache(maxsize=1)
def stream_table():
    rng = np.random.default_rng(21)
    n = 560
    ang, rad = rng.uniform(0, TAU, n), 0.8 + 8.0 * rng.random(n) ** 0.9
    z0, ln, l0 = rng.uniform(0, 148, n), rng.integers(10, 46, n), rng.integers(0, 4000, n)
    tint = hsv(0.42 + 0.12 * rng.random(n), 0.25 + 0.5 * rng.random(n), 1.0)
    cols, ids, chs = [], [], []
    for i in range(n):
        c, _ = text_block(1, int(ln[i]), int(l0[i]))
        c = c[0]
        keep = c > 0
        cols.append(np.arange(len(c))[keep] - len(c) / 2)
        ids.append(np.full(keep.sum(), i))
        chs.append(c[keep])
    return ang, rad, z0, tint, np.concatenate(cols), np.concatenate(ids), np.concatenate(chs)


def scene_stream(cv, u, dur):
    ang, rad, z0, tint, cols, ids, ch = stream_table()
    cv.bg = gradient(cv.W, cv.H, (0.01, 0.03, 0.04), (0.0, 0.01, 0.015))
    cv.exposure, cv.bloom = 1.3 + 1.2 * span(u, 1.9, 2.5), 0.8
    cv.fog = (25.0, 0.02)
    cv.camera((0, 0, 0), (0, 0, -1), 55.0, roll=0.25 * u)
    gh = 0.28
    pull = smooth(span(u, 1.6, 2.5))
    z = -150 + (z0 + 60 * u) % 148
    r = rad * (1 - 0.9 * pull)
    zi = z[ids] * (1 - pull) + (-30.0) * pull
    P = np.stack([r[ids] * np.cos(ang[ids]) + cols * gh * ASPECT, r[ids] * np.sin(ang[ids]), zi], 1)
    near = clamp01((-zi - 1.5) / 6)
    cv.glyphs(P, gh, ch, tint[ids], 1.25 * near * (1 + pull) * (0.6 + 0.8 * rand01(len(rad), 22))[ids])


def scene_whale(cv, u, dur):
    W = whale_model()
    cv.bg = gradient(cv.W, cv.H, (0.015, 0.10, 0.13), (0.0, 0.012, 0.025)) + god_rays(cv.W, cv.H, cv.t,
                                                                                      (0.10, 0.30, 0.34))
    cv.exposure, cv.bloom = 1.25, 0.75
    cv.fog = (18.0, 0.03)
    cv.occlusion = (0.7, 0.2)
    Rw = rot_y(-0.55) @ rot_z(0.18)
    drift = Rw @ np.array([0.45 * u, 0.0, 0.0])
    parts, eyes = W.build(u + 3.0)
    k = smooth(span(u, 0.0, 4.4))
    base_eye = lerp((-2.6, -4.0, 21.0), (-1.2, -2.6, 14.5), k) + drift * 0.8
    base_tgt = np.array([0.5, 0.3, 0.0]) + drift
    E, En = Rw @ eyes[0][0] + drift, Rw @ eyes[0][1]
    p = ease(span(u, 4.3, 6.0))
    cv.camera(lerp(base_eye, E + En * 3.2 + np.array([-0.6, 0.3, 0.0]), p), lerp(base_tgt, E, p), 40 - 6 * p)
    # drifting pages and marine snow, far behind
    for i, (pos, yaw, l0) in enumerate((((-9, 8, -16), 0.3, 300), ((7, 10, -22), -0.4, 520), ((-2, 14, -30), 0.1, 760))):
        rows, ncols = 22, 60
        c, cl = text_block(rows, ncols, l0)
        jj, ii = np.meshgrid(np.arange(rows), np.arange(ncols), indexing="ij")
        au = rot_y(yaw) @ np.array([1.0, 0, 0])
        org = np.asarray(pos, float) + np.array([0.15 * u, 0.1 * math.sin(u + i), 0])
        P = org + (ii.ravel() * 0.3 * ASPECT)[:, None] * au - (jj.ravel() * 0.3)[:, None] * np.array([0, 1.0, 0])
        cv.glyphs(P, 0.3, c.ravel(), (0.45, 0.85, 0.9), 0.28)
    n = 1600
    sp = np.random.default_rng(4).random((n, 3)) * np.array([44, 28, 40]) - np.array([22, 14, 30])
    sp[:, 1] = (sp[:, 1] - 0.25 * u + 14) % 28 - 14
    sch, _ = text_run(n, 3000)
    cv.glyphs(sp, 0.06, sch, (0.6, 0.85, 0.9), 0.25 + 0.3 * rand01(n, 5))
    for pi, (P, N, ch, cls, kind, tag) in enumerate(parts):
        Pw, Nw = P @ Rw.T + drift, N @ Rw.T
        n = len(Pw)
        r = rand01(n, 100 + pi)
        s01 = clamp01((P[:, 0] + 8.4) / 14.0)
        prog = smooth((u - 0.5 * (1 - s01) - 0.3 * r) / 0.8)
        start = Pw + rand_dirs(n, 200 + pi) * (4 + 9 * r)[:, None]
        Pd = start + (Pw - start) * prog[:, None]
        inten = shade(cv, Pw, Nw, amb=0.32, dif=1.0, rim=1.3, back=0.1) * np.sqrt(prog) * 1.15
        col = np.broadcast_to(np.array([0.68, 0.88, 1.0], np.float32), (n, 3))
        gh = W.gh * (0.9 if kind in (1, 2) else 1.0)
        if kind == 3:
            gold = tag < 0.1
            col = np.where(gold[:, None], np.array([1.0, 0.74, 0.3]),
                           np.where((tag < 0.2)[:, None], np.array([1.0, 0.88, 0.6]), np.array([0.8, 0.92, 1.0])))
            inten = np.where(gold, 2.4, np.where(tag < 0.2, 1.5, 1.0)) * np.sqrt(prog)
            inten = inten * np.where(np.sum(Nw * (cv.eye - Pw), 1) < 0, 0.1, 1.0)
            gh = 0.05
        cv.glyphs(Pd, gh, ch, col, inten, solid=True)


def scene_vortex(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.03, 0.02, 0.01), (0.0, 0.0, 0.0))
    cv.exposure, cv.bloom = 1.3, 0.9
    k = ease(span(u, 0.0, 1.0))
    cv.camera(lerp((0.0, 1.6, 1.2), (0.0, 6.5, 7.8), k), (0, 0, 0), 46.0, roll=0.6 * u)
    rings = np.arange(1.3, 6.6, 0.1)
    Ps, chs, cols, ints = [], [], [], []
    for j, r in enumerate(rings):
        n = int(TAU * r / (0.1 * ASPECT))
        a = np.arange(n) / n * TAU + j * 0.37 + u * 2.6 / r ** 1.2
        Ps.append(np.stack([r * np.cos(a), 0.03 * np.sin(a * 3 + j), r * np.sin(a)], 1))
        c, _ = text_run(n, 5000 + j * 211)
        chs.append(c)
        w = math.exp(-((r - 2.1) / 1.7) ** 2) * (0.75 + 0.25 * math.sin(r * 9)) + 0.12
        cols.append(np.broadcast_to(lerp((1.0, 0.93, 0.72), (0.95, 0.45, 0.12), clamp01((r - 1.3) / 4.5)), (n, 3)))
        ints.append(np.full(n, 1.5 * w))
    cv.glyphs(np.concatenate(Ps), 0.1, np.concatenate(chs), np.concatenate(cols), np.concatenate(ints))
    n = 420
    d = rand_dirs(n, 9)
    r = rand01(n, 10)
    P = d * (1.0 + 16 * (u + 0.3 * r)[:, None] ** 1.3)
    c, _ = text_run(n, 7000)
    cv.glyphs(P, 0.18 + 0.4 * r, c, lerp((1.0, 0.9, 0.7), (1.0, 1.0, 1.0), r[:, None]), 0.9)


def scene_horse(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.02, 0.03, 0.07), (0.0, 0.0, 0.01))
    cv.exposure, cv.bloom = 1.35, 0.8
    cv.fog = (14.0, 0.03)
    cv.occlusion = (0.35, 0.25)
    cv.camera((0.4 + 0.4 * math.sin(u * 0.8), 2.0, 11.5), (0.1, 1.6, 0.0), 40.0)
    moon = np.array([-7.0, 8.5, -30.0])
    cv.glow(moon, 9.0, (0.25, 0.3, 0.45), 0.5)
    m = SheetText(np.stack([4 * np.cos(np.linspace(0, TAU, 60)), 4 * np.sin(np.linspace(0, TAU, 60))], 1), 0.35,
                  line0=1300, seed=3)
    mp_, _ = m.place(moon, (1, 0, 0), (0, 1, 0))
    cv.glyphs(mp_, 0.35, m.ch, (0.85, 0.88, 0.96), 0.55)
    # ground: rows of code rolling like waves
    speed, gh = 6.0, 0.14
    cw = gh * ASPECT
    ncol = int(56 / cw)
    zs = 3.0 - 0.55 * np.arange(30) ** 1.25
    shift = speed * u
    base = int(shift / cw)
    c, _ = text_block(len(zs), ncol + 400, 1500)
    jj, ii = np.meshgrid(np.arange(len(zs)), np.arange(ncol), indexing="ij")
    x = -28 + ii * cw - (shift % cw)
    z = zs[jj]
    y = -0.05 + 0.22 * np.sin(0.55 * x + 0.9 * z + 2.0 * u) + 0.1 * np.sin(1.3 * x - 0.4 * z + 3.1 * u)
    crest = clamp01((y + 0.3) / 0.6)
    ch = c[jj, (ii + base) % (ncol + 400)]
    cv.glyphs(np.stack([x.ravel(), y.ravel(), z.ravel()], 1), gh, ch.ravel(), (0.68, 0.84, 1.0),
              (0.15 + 0.75 * crest ** 2).ravel())
    P, N, ch, cls, ids = horse_rig().build(cv.t)
    inten = shade(cv, P, N, amb=0.3, dif=0.8, rim=0.9, back=0.15)
    gold = np.array([1.0, 0.72, 0.32], np.float32)
    cv.glyphs(P, 0.055, ch, gold, inten * 1.1, solid=True)
    sub = np.arange(0, len(P), 3)
    for k in range(1, 6):
        jitter = rand_dirs(len(sub), 50 + k) * 0.04 * k
        Q = P[sub] + np.array([-0.32 * k, 0.03 * k, 0.0]) + jitter
        cv.glyphs(Q, 0.05, ch[sub], lerp(gold, (1.0, 0.3, 0.1), k / 5), 0.45 * (1 - k / 6))


def scene_koi(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.01, 0.035, 0.05), (0.005, 0.02, 0.03))
    cv.exposure, cv.bloom = 1.3, 0.7
    a = 0.18 * u
    cv.camera((3.5 * math.sin(a), 11.0, 3.5 * math.cos(a)), (0.0, 0.0, 0.0), 42.0)
    # water: faint text far below the surface
    n = 2600
    w = np.random.default_rng(12).random((n, 2)) * 16 - 8
    wc, _ = text_run(n, 9000)
    wy = -1.4 + 0.05 * np.sin(w[:, 0] * 2 + u * 2)
    cv.glyphs(np.stack([w[:, 0], wy, w[:, 1]], 1), 0.09, wc, (0.35, 0.6, 0.85), 0.22)
    for i, (center, sheet) in enumerate(lily_pads()):
        P, _ = sheet.place(center + np.array([0, 0.02 * math.sin(u * 2 + i), 0]), (1, 0, 0), (0, 0, 1))
        g = 0.75 + 0.25 * sheet.rnd
        cv.glyphs(P, 0.065, sheet.ch, np.stack([0.3 * g, 0.85 * g, 0.4 * g], 1), 0.75)
    for (x, z, t0) in ((1.5, 0.8, -0.5), (-2.4, -1.6, 0.4), (0.4, -2.6, 1.2), (-1.2, 2.2, 1.8)):
        age = u - t0
        if age <= 0:
            continue
        for k in range(3):
            r = 0.45 * (age - 0.25 * k)
            if r <= 0.05:
                continue
            P, c, _, _ = curve_text(circle((x, 0.03, z), r, (1, 0, 0), (0, 0, 1), 64), 0.05, offset=k * 300 + int(x * 99))
            cv.glyphs(P, 0.05, c, (0.6, 0.85, 1.0), 0.5 * math.exp(-age * 0.7) * (1 - 0.25 * k))
    for koi, rp, phi0, sense in zip(koi_pair(), (2.15, 1.75), (0.0, math.pi), (1, 1)):
        P, N, ch, col = koi.build(u + 15, (0, 0, 0), rp, phi0 + u * 0.1, sense)
        inten = shade(cv, P, N, amb=0.35, dif=0.85, rim=0.5, back=0.2)
        cv.glyphs(P, koi.body.gh, ch, col, inten * 1.05)


@lru_cache(maxsize=1)
def rain_table():
    rng = np.random.default_rng(17)
    n = 90
    return (rng.uniform(-10, 10, n), rng.uniform(-16, -3.5, n), rng.uniform(1.5, 4.0, n), rng.uniform(0, 30, n),
            rng.integers(0, 6000, n))


def scene_deer(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.02, 0.025, 0.05), (0.0, 0.0, 0.005))
    cv.exposure, cv.bloom = 1.35, 0.85
    cv.fog = (10.0, 0.04)
    cv.occlusion = (0.3, 0.25)
    k = smooth(u / dur)
    cv.camera(lerp((2.8, 2.0, 7.2), (-0.8, 2.15, 7.6), k), (0.25, 1.75, 0.0), 40.0)
    moon = np.array([4.5, 5.6, -20.0])
    cv.glow(moon, 6.0, (0.25, 0.27, 0.35), 0.45)
    m = SheetText(np.stack([2.6 * np.cos(np.linspace(0, TAU, 60)), 2.6 * np.sin(np.linspace(0, TAU, 60))], 1), 0.25,
                  line0=1350, seed=4)
    P, _ = m.place(moon, (1, 0, 0), (0, 1, 0))
    cv.glyphs(P, 0.25, m.ch, (0.8, 0.82, 0.9), 0.35)
    xs, zs, sp, ph, l0 = rain_table()
    gh, rows = 0.2, 48
    jj = np.arange(rows)
    for i in range(len(xs)):
        y = 9.0 - jj * gh
        head = 9.0 - ((sp[i] * u + ph[i]) % 14.0)
        d = y - head
        inten = np.where(d >= 0, np.exp(-d / 2.2), 0.0) * 0.55
        c, _ = text_block(1, rows, int(l0[i]))
        cv.glyphs(np.stack([np.full(rows, xs[i]), y, np.full(rows, zs[i])], 1), gh, c[0], (0.6, 0.8, 0.9), inten)
    rot = rot_y(-0.55)
    P, N, ch, cls, ids = deer_rig().build(cv.t)
    P, N = P @ rot.T, N @ rot.T
    cv.glyphs(P, 0.045, ch, (0.9, 0.93, 1.0), shade(cv, P, N, amb=0.3, dif=0.8, rim=1.0, back=0.12) * 1.05, solid=True)
    for i, curve in enumerate(deer_antlers(cv.t)):
        for o, off in enumerate(((0, 0, 0), (0, 0.02, 0.012), (0, -0.02, -0.012))):
            Q, c, _, _ = curve_text(curve @ rot.T + np.asarray(off), 0.04, offset=i * 50 + o * 17)
            tw = 0.75 + 0.25 * np.sin(np.arange(len(Q)) * 1.7 + cv.t * 9)
            cv.glyphs(Q, 0.04, c, (1.0, 0.78, 0.32), 2.0 * tw, solid=True)
    n = 260
    r = rand01(n, 31)
    q = np.random.default_rng(32).random((n, 3)) * np.array([4, 3, 3]) - np.array([1.5, 0.0, 1.5])
    q[:, 1] = (q[:, 1] + 0.25 * u) % 3.2
    c, _ = text_run(n, 8000)
    cv.glyphs(q @ rot.T, 0.035, c, (1.0, 0.82, 0.45), 0.8 * (0.5 + 0.5 * np.sin(r * 30 + u * 4)))


def scene_spiral(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.01, 0.01, 0.02), (0.0, 0.0, 0.0))
    cv.exposure, cv.bloom = 1.4, 0.75
    cv.camera((0, 0, 11), (0, 0, 0), 48.0, roll=0.5 * u)
    Ps, chs, cols, ints = [], [], [], []
    ns = 56
    for i in range(ns):
        n = 420
        kk = np.arange(n)
        p = (kk / n + 0.42 * u + i * 0.013) % 1.0
        r = 11.0 * np.exp(-math.log(11.0 / 0.12) * p)
        th = i / ns * TAU + 1.7 * np.log(r) + 0.8 * u
        Ps.append(np.stack([r * np.cos(th), r * np.sin(th), -3.0 / (r + 0.35)], 1))
        c, _ = text_run(n, i * 400)
        chs.append(c)
        cols.append(np.broadcast_to(hsv(i / ns * 0.8 + 0.5, 0.45, 1.0), (n, 3)))
        ints.append(np.clip(r / 2.0, 0, 1) * 1.35)
    gh = np.clip(np.linalg.norm(np.concatenate(Ps)[:, :2], axis=1) * 0.05, 0.03, 0.22)
    cv.glyphs(np.concatenate(Ps), gh, np.concatenate(chs), np.concatenate(cols), np.concatenate(ints))


def scene_sphere(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.01, 0.012, 0.03), (0.0, 0.0, 0.0))
    cv.exposure, cv.bloom = 1.35, 0.6
    cv.camera((0, 1.0, 9.5), (0, 0, 0), 40.0)
    R, gh = 2.7, 0.12
    lats = np.arange(-1.45, 1.45, gh / R)
    rows = []
    for j, la in enumerate(lats):
        n = int(TAU * R * math.cos(la) / (gh * ASPECT))
        c, cl = text_block(1, n, 2500 + j)
        rows.append((la, n, c[0], cl[0]))
    Ps, chs, cls = [], [], []
    for la, n, c, cl in rows:
        a = np.arange(n) / n * TAU
        Ps.append(np.stack([R * math.cos(la) * np.cos(a), np.full(n, R * math.sin(la)), R * math.cos(la) * np.sin(a)], 1))
        chs.append(c)
        cls.append(cl)
    P = np.concatenate(Ps) @ (rot_x(0.35) @ rot_y(0.9 * u)).T
    N = P / R
    ch, cl = np.concatenate(chs), np.concatenate(cls)
    keep = ch > 0
    inten = shade(cv, P, N, amb=0.35, dif=0.7, rim=0.9, back=0.08)
    col = lerp(SYNTAX_RGB[cl], (0.6, 0.85, 1.0), 0.45).astype(np.float32)
    cv.glyphs(P[keep], gh, ch[keep], col[keep], inten[keep])


def scene_torus(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.02, 0.01, 0.02), (0.0, 0.0, 0.0))
    cv.exposure, cv.bloom = 1.35, 0.7
    cv.camera((0, 0, 11), (0, 0, 0), 40.0)
    Rm, rm, gh = 2.6, 1.1, 0.12
    Ps, Ns, chs, vs = [], [], [], []
    vv = np.arange(0, TAU, gh / rm)
    for j, v in enumerate(vv):
        ring = Rm + rm * math.cos(v)
        n = int(TAU * ring / (gh * ASPECT))
        a = np.arange(n) / n * TAU + u * (0.6 + 0.4 * math.cos(v))
        c, _ = text_block(1, n, 3100 + j)
        Ps.append(np.stack([ring * np.cos(a), np.full(n, rm * math.sin(v)), ring * np.sin(a)], 1))
        Ns.append(np.stack([math.cos(v) * np.cos(a), np.full(n, math.sin(v)), math.cos(v) * np.sin(a)], 1))
        chs.append(c[0])
        vs.append(np.full(n, v))
    M = rot_x(1.05 + 0.15 * math.sin(u)) @ rot_z(0.3 * u)
    P, N = np.concatenate(Ps) @ M.T, np.concatenate(Ns) @ M.T
    v = np.concatenate(vs)
    col = lerp((1.0, 0.45, 0.75), (1.0, 0.8, 0.45), (0.5 + 0.5 * np.cos(v))[:, None]).astype(np.float32)
    cv.glyphs(P, gh, np.concatenate(chs), col, shade(cv, P, N, amb=0.3, dif=0.75, rim=0.8, back=0.1))


def scene_mandala(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.012, 0.01, 0.03), (0.0, 0.0, 0.0))
    cv.exposure, cv.bloom = 1.4, 0.8
    cv.camera((0, 0, 12), (0, 0, 0), 40.0, roll=0.15 * u)
    grow = ease(span(u, 0.0, 0.6))
    layers = ((8, 3.9, 0.28, 0.12, (1.0, 0.8, 0.35)), (8, 3.4, 0.3, -0.1, (0.5, 0.9, 1.0)),
              (12, 2.8, 0.25, 0.16, (0.85, 0.55, 1.0)), (6, 2.2, 0.35, -0.2, (1.0, 0.6, 0.4)),
              (10, 1.6, 0.3, 0.25, (0.6, 1.0, 0.75)), (16, 1.0, 0.2, -0.3, (1.0, 0.9, 0.7)),
              (5, 0.55, 0.3, 0.4, (0.9, 0.7, 1.0)))
    for li, (k, R, amp, spin, rgb) in enumerate(layers):
        th = np.linspace(0, TAU, 900)
        r = R * grow * (1 - amp + amp * np.abs(np.cos(k * th / 2)) ** 0.7)
        a = th + spin * u * TAU * 0.25
        for o, s in enumerate((1.0, 0.94)):
            pts = np.stack([s * r * np.cos(a), s * r * np.sin(a), np.full(len(a), -0.1 * li)], 1)
            P, c, _, q = curve_text(pts, 0.1, offset=li * 700 + o * 90)
            pulse = 0.7 + 0.3 * np.sin(q * TAU * k + u * 6)
            cv.glyphs(P, 0.1, c, rgb, (1.1 - 0.35 * o) * pulse)


def scene_tunnel(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.01, 0.0, 0.02), (0.0, 0.0, 0.0))
    cv.exposure, cv.bloom = 1.4, 0.8
    cv.fog = (8.0, 0.05)
    z_cam = -14.0 * u
    cv.camera((0, 0, z_cam), (0, 0, z_cam - 10), 55.0, roll=0.8 * u)
    Ps, chs, cols = [], [], []
    for k in range(48):
        z = -k * 1.6
        if z > z_cam + 0.5:
            continue
        r = 4.0 + 0.6 * math.sin(k * 0.7)
        n = int(TAU * r / (0.16 * ASPECT))
        a = np.arange(n) / n * TAU + (1 if k % 2 else -1) * u * 1.5 + k * 0.3
        Ps.append(np.stack([r * np.cos(a), r * np.sin(a), np.full(n, z)], 1))
        c, _ = text_run(n, 11000 + k * 333)
        chs.append(c)
        cols.append(np.broadcast_to(hsv(0.72 - 0.25 * (k % 12) / 12, 0.5, 1.0), (n, 3)))
    if Ps:
        cv.glyphs(np.concatenate(Ps), 0.16, np.concatenate(chs), np.concatenate(cols), 1.3)


def cathedral_light(m, u, t):
    """Projection-mapping show: colour and brightness for each stone glyph."""
    x, y, rnd, kind = m.P[:, 0], m.P[:, 1], m.rnd, m.kind
    x = np.where(m.N[:, 2] > 0.5, x, 1e3)  # projections only land on the front faces
    n = len(x)
    col = np.empty((n, 3), np.float32)
    white = np.array([0.82, 0.87, 1.0], np.float32)
    if u < 1.0:
        front = -2 + u * 46
        inten = np.where(y < front, 0.85, 0.0) + 1.8 * np.exp(-((y - front) / 1.4) ** 2)
        col[:] = white
    elif u < 2.5:
        sil = whale_silhouette().sample((x - lerp(-30, 26, span(u, 1.0, 2.5))) / 1.7, (y - 15.0) / 1.7)
        col[:] = lerp((0.22, 0.42, 1.0), (0.95, 0.97, 1.0), sil[:, None])
        inten = 0.42 + 1.4 * sil
    elif u < 3.7:
        sil = whale_silhouette().sample((x - lerp(28, -24, span(u, 2.5, 3.7))) / -1.6, (y - 17.0) / 1.6)
        col[:] = lerp((1.0, 0.5, 0.82), (0.18, 0.32, 1.0), sil[:, None])
        inten = 0.75 + 0.6 * sil
    elif u < 5.0:
        P, _, _, _, _ = horse_rig().build(t)
        sil = Silhouette(P[:, :2], (90, 60)).sample((x - lerp(-26, 20, span(u, 3.7, 5.0))) / 4.0, (y - 0.5) / 4.0)
        col[:] = (1.0, 0.62, 0.25)
        inten = 0.85 * (1 - 0.9 * sil)
    elif u < 6.5:
        col[:] = (1.0, 0.86, 0.62)
        inten = 0.55 + 1.6 * (np.sin(rnd * 97 + t * 7) > 0.93)
    elif u < 8.0:
        col[:] = SYNTAX_RGB[m.cls]
        inten = 0.75 + 0.35 * np.sin(y * 0.6 - t * 5)
    elif u < 9.0:
        col[:] = (1.0, 0.75, 0.38)
        inten = np.full(n, 0.22)
    else:
        col[:] = (1.0, 0.72, 0.32)
        inten = 0.8 + 0.9 * (np.sin(rnd * 131 + t * 11) > 0.9)
    glass = kind == 2
    if glass.any():
        g = np.nonzero(glass)[0]
        patch = np.floor(m.P[g, 0] * 2.0) + np.floor(m.P[g, 1] * 1.6) * 7 + np.floor(m.P[g, 2] * 2)
        hue = (np.sin(patch * 12.9898) * 43758.5453) % 1.0
        stained = hsv(np.choose((hue * 5).astype(int) % 5, [0.62, 0.0, 0.12, 0.33, 0.78]), 0.85, 1.0)
        on = 1.6 if 6.5 <= u < 8.0 else 0.7
        col[g] = stained
        inten[g] = on
    arcs = kind == 3
    if arcs.any() and 8.0 <= u < 9.0:
        a = np.nonzero(arcs)[0]
        rank = (m.arch_rank[a] - 0.1) / 0.3
        lit = smooth((u - 8.0) * 6 - rank)
        col[a] = (1.0, 0.82, 0.45)
        inten[a] = 0.25 + 1.6 * lit
    gr = kind == 5
    inten[gr] = 0.12
    col[gr] = (0.5, 0.55, 0.7)
    return col, inten


def draw_rose(cv, t, mode):
    c = np.array([0.0, Cathedral.ROSE[0], 0.35])
    rmax = Cathedral.ROSE[1] - 0.1
    Ps, chs, cols, ints = [], [], [], []
    for k, rho in enumerate(np.arange(0.35, rmax, 0.2)):
        n = int(TAU * rho / (0.18 * ASPECT))
        a = np.arange(n) / n * TAU + (1 if k % 2 else -1) * t * (0.9 - rho * 0.15) + k
        Ps.append(c + rho * np.stack([np.cos(a), np.sin(a), np.zeros(n)], 1))
        ch, _ = text_run(n, 12000 + k * 97)
        chs.append(ch)
        if mode == "rainbow":
            cols.append(hsv(a / TAU + t * 0.15 + k * 0.05, 0.75, 1.0))
            ints.append(np.full(n, 1.5))
        else:
            cols.append(np.broadcast_to(mode, (n, 3)))
            ints.append(np.full(n, 0.9))
    for sp in range(16):
        a = sp / 16 * TAU + t * 0.2
        pts = c + np.outer(np.linspace(0.35, rmax, 20), [math.cos(a), math.sin(a), 0])
        P, ch, _, _ = curve_text(pts, 0.18, offset=13000 + sp * 31)
        Ps.append(P)
        chs.append(ch)
        cols.append(np.broadcast_to((1.0, 0.9, 0.7) if mode == "rainbow" else mode, (len(P), 3)))
        ints.append(np.full(len(P), 0.9))
    cv.glyphs(np.concatenate(Ps), 0.18, np.concatenate(chs), np.concatenate(cols), np.concatenate(ints), solid=True)


def draw_fireworks(cv, t, fade=1.0):
    for k, (tb, x, yb, ci) in enumerate(FIREWORKS):
        tl = tb - 0.7
        if tl <= t < tb:
            p = (t - tl) / 0.7
            head = np.array([x, 2 + (yb - 2) * (1 - (1 - p) ** 2), 2.0])
            tail = head - np.outer(np.linspace(0, 1, 14), [0, 3.0, 0])
            c, _ = text_run(14, 14000 + k * 50)
            cv.glyphs(tail, 0.45, c, (1.0, 0.85, 0.6), np.linspace(1.4, 0.1, 14) * fade)
        tau = t - tb
        if 0 <= tau < 2.6:
            n = 520
            d = rand_dirs(n, 300 + k)
            sp = 14.0 * (0.75 + 0.5 * rand01(n, 400 + k))
            c, _ = text_run(n, 15000 + k * 400)
            rgb = FW_RGB[ci]
            for j in range(6):
                tj = max(tau - j * 0.045, 0.0)
                drag = (1 - math.exp(-1.7 * tj)) / 1.7
                P = np.array([x, yb, 2.0]) + d * (sp * drag)[:, None] - np.array([0, 2.6 * tj * tj, 0])
                tw = 0.7 + 0.3 * np.sin(np.arange(n) * 7.1 + t * 30)
                inten = 2.2 * math.exp(-tau * 1.15) * (1 - j / 6) * tw * fade
                cv.glyphs(P, 0.6, c, lerp(rgb, (1, 1, 1), 0.4 if j == 0 else 0.0), inten)


CATHEDRAL_SHOTS = (
    (0.0, 2.5, ((-22, 7, 56), (-17, 9, 52)), ((0, 19.5, -4), (0, 19.5, -4)), 42.0),
    (2.5, 5.0, ((24, 6, 55), (19, 8, 51)), ((0, 19.5, -4), (0, 19.5, -4)), 42.0),
    (5.0, 6.5, ((9, 2.5, 14), (4.5, 10, 13.5)), ((-3, 16, 0), (-1, 18, 0)), 50.0),
    (6.5, 8.0, ((0, 16, 16.5), (0, 16, 13)), ((0, 16, 0), (0, 16, 0)), 42.0),
    (8.0, 9.0, ((0, 6, 21), (0, 6, 18)), ((0, 6, 0), (0, 6, 0)), 40.0),
    (9.0, 99.0, ((0, 16, 74), (0, 17, 70)), ((0, 26, 0), (0, 26, 0)), 46.0),
)


def cathedral_camera(cv, u):
    for a, b, eyes, tgts, fov in CATHEDRAL_SHOTS:
        if u < b:
            k = smooth(span(u, a, min(b, a + 1.6)))
            cv.camera(lerp(*eyes, k), lerp(*tgts, k), fov)
            return


def scene_cathedral(cv, u, dur):
    m = cathedral_model()
    cv.bg = gradient(cv.W, cv.H, (0.02, 0.025, 0.05), (0.004, 0.004, 0.01))
    cv.exposure, cv.bloom = 1.35, 0.7
    cv.occlusion = (1.2, 0.08)
    cathedral_camera(cv, u)
    col, inten = cathedral_light(m, u, cv.t)
    lit = shade(cv, m.P, m.N, amb=1.0, dif=0.0, rim=0.0, back=0.0, graze=0.3)
    cv.glyphs(m.P, m.gh_arr, m.ch, col, inten * lit, solid=True)
    rose_mode = "rainbow" if 6.5 <= u < 8.0 else (tuple(col[np.argmin(np.abs(m.P[:, 1] - 14) + np.abs(m.P[:, 0]))]))
    draw_rose(cv, cv.t, rose_mode)
    draw_fireworks(cv, cv.t)


def scene_dissolve(cv, u, dur):
    m = cathedral_model()
    k = smooth(span(u, 0.0, 1.5))
    vis = 1 - smooth(span(u, 0.6, 2.0))
    cv.bg = gradient(cv.W, cv.H, (0.02, 0.025, 0.05), (0.004, 0.004, 0.01))
    cv.exposure, cv.bloom = 1.35, 0.7
    cv.camera((0, 17, 70 - 6 * k), (0, 26, 0), 46.0)
    col, inten = cathedral_light(m, 10.0, cv.t)
    n = len(m.P)
    P = m.P + rand_dirs(n, 77) * (k ** 2 * 26 * m.rnd)[:, None] + np.array([0, 0, 30.0]) * (k ** 2) * m.rnd[:, None]
    cv.glyphs(P, m.gh_arr, m.ch, col, inten * vis * (1 + k))
    draw_fireworks(cv, cv.t, vis)


def scene_coda(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.03, 0.035, 0.05), (0.01, 0.012, 0.018)).copy()
    cv.exposure, cv.bloom = 1.4, 0.35
    k = ease(span(u, 0.0, 0.6))
    cv.camera(lerp((6.0, 2.5, 13.0), (-0.3, 0.0, 18.4), k), lerp((-1.0, 0.5, -3.0), (-0.3, 0.0, 0.0), k), 40.0,
              roll=-0.1 * (1 - k))
    typed = int(np.searchsorted(typing_times("outro"), cv.t, side="right"))
    fade = smooth(span(u, 0.0, 0.5)) * (1 - 0.6 * smooth(span(u, 1.75, 2.0)))
    # 50 rows ending on the typed line, so the last row sits inside the frame
    draw_page(cv, (-5.0, 6.2, 0.0), 0.0, OUTRO_LINE - 49, 50, 0.25, fade, typing=(OUTRO_LINE, typed, cv.t))


SCENE_FUNCS = {
    "editor": scene_editor, "stream": scene_stream, "whale": scene_whale, "vortex": scene_vortex,
    "horse": scene_horse, "koi": scene_koi, "deer": scene_deer, "spiral": scene_spiral, "sphere": scene_sphere,
    "torus": scene_torus, "mandala": scene_mandala, "tunnel": scene_tunnel, "cathedral": scene_cathedral,
    "dissolve": scene_dissolve, "coda": scene_coda,
}


def draw_scene(i, u):
    name, t0, t1, _ = SCENES[i]
    cv = Canvas(RW, RH, t0 + u)
    SCENE_FUNCS[name](cv, u, t1 - t0)
    if t0 in BEAT_CUTS:
        cv.exposure *= 1 + 0.7 * math.exp(-u / 0.06)
    return cv.render()


def render_at(t):
    i = next((k for k, s in enumerate(SCENES) if s[1] <= t < s[2]), len(SCENES) - 1)
    name, t0, t1, xf = SCENES[i]
    img = draw_scene(i, t - t0)
    if xf > 0 and i > 0 and t - t0 < xf:
        prev = draw_scene(i - 1, t - SCENES[i - 1][1])
        k = smooth((t - t0) / xf)
        img = prev * (1 - k) + img * k
    return img


def frame_bytes(t):
    img = render_at(t)
    grain = np.random.default_rng(int(t * 1000) + 1).standard_normal((RH, RW, 1)).astype(np.float32) * 0.01
    return (np.clip(img + grain, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes()


def configure(scale):
    global RW, RH
    RW, RH = int(round(BASE_W * scale / 2)) * 2, int(round(BASE_H * scale / 2)) * 2


def prepare():
    whale_model(), horse_rig(), deer_rig(), koi_pair(), lily_pads(), cathedral_model(), whale_silhouette()
    stream_table(), rain_table()


# ------------------------------------------------------------------- sound --
# Everything you hear is summed sine waves and shaped noise.

SR = 48000


def tvec(dur):
    return np.arange(int(dur * SR)) / SR


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def fft_filter(x, lo=None, hi=None):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    H = np.ones_like(f)
    if hi:
        H /= np.sqrt(1 + (f / hi) ** 4)
    if lo:
        H *= (f / lo) ** 2 / np.sqrt(1 + (f / lo) ** 4)
    return np.fft.irfft(X * H, n=len(x))


def shaped_noise(dur, fc, width, seed=0):
    """White noise pushed through a moving band; fc(t) and width(t) per frame."""
    n, nfft, hop = int(dur * SR), 2048, 512
    x = np.random.default_rng(seed).standard_normal(n + nfft)
    win = np.hanning(nfft)
    starts = np.arange(0, n, hop)
    frames = np.lib.stride_tricks.sliding_window_view(x, nfft)[starts] * win
    S = np.fft.rfft(frames, axis=1)
    f = np.fft.rfftfreq(nfft, 1 / SR)
    tt = starts / SR
    mask = np.exp(-0.5 * ((np.log(f[None, :] + 20) - np.log(fc(tt)[:, None])) / width(tt)[:, None]) ** 2)
    y = np.fft.irfft(S * mask, n=nfft, axis=1) * win
    out = np.zeros(n + nfft)
    for i, s in enumerate(starts):
        out[s:s + nfft] += y[i]
    out = out[:n]
    return out / (np.abs(out).max() + 1e-9)


def pluck(f, dur=0.6, bright=1.0):
    t = tvec(dur)
    out = np.zeros_like(t)
    for k in range(1, 9):
        if f * k > 15000:
            break
        out += np.sin(TAU * f * k * t + k) / k ** 1.1 * np.exp(-t * (3 + k * 2.2 / bright))
    return out * np.minimum(1, t / 0.002)


def fm_bell(f, dur=1.6, index=2.5, ratio=3.5, decay=2.8):
    t = tvec(dur)
    mod = index * np.exp(-t * 4) * np.sin(TAU * f * ratio * t)
    return np.sin(TAU * f * t + mod) * np.exp(-t * decay) * np.minimum(1, t / 0.003)


def church_bell(f, dur=4.5, seed=0):
    t = tvec(dur)
    out = np.zeros_like(t)
    for r, a, d in zip((0.5, 1.0, 1.183, 1.506, 2.0, 2.514, 2.662, 3.011, 4.166),
                       (0.5, 1.0, 0.6, 0.45, 0.5, 0.3, 0.25, 0.2, 0.15),
                       (0.5, 0.8, 1.1, 1.4, 1.6, 2.2, 2.5, 3.0, 4.0)):
        out += a * np.sin(TAU * f * r * t + r * 3) * np.exp(-t * d)
    strike = np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-t * 60) * 0.3
    return (out + strike) * np.minimum(1, t / 0.002)


def additive(freqs, dur, harm, attack=0.05, release=0.4, detune=0.0015, trem=0.0):
    t = tvec(dur + release)
    env = np.minimum(1, t / attack) * np.where(t > dur, np.exp(-(t - dur) / (release / 4)), 1.0)
    out = np.zeros_like(t)
    for f in freqs:
        for h, a in harm:
            for dt in (-detune, detune):
                if f * h * (1 + dt) < 16000:
                    out += a * np.sin(TAU * f * h * (1 + dt) * t + h * f % 6.28)
    if trem:
        out *= 1 + trem * np.sin(TAU * 5.5 * t)
    return out * env / max(1, len(freqs))


def pad(freqs, dur, attack=0.8, release=1.2):
    harm = [(k, 1 / k * math.exp(-k / 4.0)) for k in range(1, 11)]
    return additive(freqs, dur, harm, attack, release, detune=0.004)


def organ(freqs, dur):
    harm = [(0.5, 0.45), (1, 1.0), (2, 0.6), (3, 0.3), (4, 0.4), (6, 0.15), (8, 0.18)]
    return additive(freqs, dur, harm, attack=0.06, release=0.5, detune=0.0012, trem=0.04)


def bass(f, dur):
    t = tvec(dur)
    env = np.minimum(1, t / 0.005) * np.exp(-t * 6)
    return (np.sin(TAU * f * t) + 0.35 * np.sin(TAU * 2 * f * t) + 0.15 * np.sin(TAU * 3 * f * t)) * env


def kick():
    t = tvec(0.5)
    f = 45 + 95 * np.exp(-t * 30)
    body = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t * 7)
    click = np.random.default_rng(1).standard_normal(len(t)) * np.exp(-t * 400) * 0.25
    return body + click


def noise_hit(dur, decay, lo=None, hi=None, seed=0):
    t = tvec(dur)
    x = fft_filter(np.random.default_rng(seed).standard_normal(len(t)), lo, hi)
    return x / (np.abs(x).max() + 1e-9) * np.exp(-t * decay)


def clap(seed=0):
    t = tvec(0.35)
    n = fft_filter(np.random.default_rng(seed).standard_normal(len(t)), 900, 5000)
    env = np.exp(-t * 22) + sum(np.exp(-np.maximum(t - d, 0) * 120) * (t >= d) for d in (0.0, 0.011, 0.022)) * 0.6
    return n / (np.abs(n).max() + 1e-9) * env


def boom(seed=0):
    t = tvec(2.2)
    f = 30 + 40 * np.exp(-t * 6)
    sub = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t * 2.2)
    rumble = fft_filter(np.random.default_rng(seed).standard_normal(len(t)), None, 180)
    return sub + rumble / (np.abs(rumble).max() + 1e-9) * np.exp(-t * 3) * 0.6


def key_click(rng):
    t = tvec(0.06)
    n = rng.standard_normal(len(t))
    f = 1700 + 1100 * rng.random()
    s = n * np.exp(-t * 700) * 0.7 + np.sin(TAU * f * t) * np.exp(-t * 380) * 0.35
    s += np.sin(TAU * (150 + 60 * rng.random()) * t) * np.exp(-t * 90) * 0.3
    return fft_filter(s, 120, None)


def crackle(dur, seed=0):
    rng = np.random.default_rng(seed)
    t = tvec(dur)
    out = np.zeros_like(t)
    hits = rng.random(int(dur * 260)) ** 1.6 * dur
    for h in hits:
        i = int(h * SR)
        m = min(160, len(t) - i)
        out[i:i + m] += rng.standard_normal(m) * np.exp(-np.arange(m) / 25) * rng.uniform(0.2, 1.0)
    return fft_filter(out, 1500, None) * np.exp(-t * 1.4)


def whale_call(dur, keys, seed=0):
    t = tvec(dur)
    kt, kf = zip(*keys)
    f = np.interp(t, kt, kf) * (1 + 0.012 * np.sin(TAU * 4.5 * t))
    ph = TAU * np.cumsum(f) / SR
    out = np.sin(ph) + 0.45 * np.sin(2 * ph + 0.3) + 0.2 * np.sin(3 * ph + 0.9)
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.8
    return fft_filter(out * env, 60, 1400)


def chirp(f0, f1, dur):
    t = tvec(dur)
    f = f0 * (f1 / f0) ** (t / dur)
    return np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t * 18)


CHORDS = {"Dm": (50, 53, 57, 62), "Bb": (46, 53, 58, 62), "F": (48, 53, 57, 60), "C": (48, 52, 55, 60),
          "Gm": (43, 50, 55, 58), "A": (45, 52, 57, 61), "Dm9": (38, 50, 57, 60, 64, 65)}
ROOTS = {"Dm": 38, "Bb": 34, "F": 41, "C": 36, "Gm": 31, "A": 33, "Dm9": 38}


class Mix:
    def __init__(self, dur):
        self.n = int(dur * SR)
        self.dry, self.music, self.send = (np.zeros((2, self.n)) for _ in range(3))
        self.kicks = []

    def add(self, sig, t0, gain=1.0, pan=0.0, rev=0.0, bus="dry"):
        i0 = int(round(t0 * SR))
        if i0 >= self.n or len(sig) == 0:
            return
        if i0 < 0:
            sig, i0 = sig[-i0:], 0
        sig = sig[:self.n - i0]
        g = np.array([math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)]) * gain
        target = self.music if bus == "music" else self.dry
        target[:, i0:i0 + len(sig)] += g[:, None] * sig
        if rev:
            self.send[:, i0:i0 + len(sig)] += g[:, None] * sig * rev

    def kick(self, t0, gain=0.55):
        self.add(kick(), t0, gain)
        self.kicks.append(t0)

    def master(self):
        t = np.arange(self.n) / SR
        duck = np.ones(self.n)
        for tk in self.kicks:
            i = int(tk * SR)
            m = min(int(0.4 * SR), self.n - i)
            duck[i:i + m] -= 0.45 * np.exp(-np.arange(m) / (0.11 * SR))
        mix = self.dry + self.music * np.clip(duck, 0.4, 1)
        ir_t = tvec(3.2)
        rng = np.random.default_rng(99)
        size = 1 << int(math.ceil(math.log2(self.n + len(ir_t))))
        for ch in range(2):
            ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t / 0.55)
            ir = fft_filter(ir, 150, 6500)
            ir[: int(0.025 * SR)] = 0
            ir /= np.sqrt(np.sum(ir ** 2))
            wet = np.fft.irfft(np.fft.rfft(self.send[ch], size) * np.fft.rfft(ir, size), size)[:self.n]
            mix[ch] += wet * 0.5
        for ch in range(2):
            mix[ch] = fft_filter(mix[ch], 28, None)
        mix /= np.abs(mix).max() + 1e-9
        mix = np.tanh(1.3 * mix) / math.tanh(1.3)
        fade = np.minimum(1, t / 0.01) * np.minimum(1, (t[-1] - t) / 0.5)
        return mix * fade * 0.9


def compose(dur=DURATION):
    mx = Mix(dur)
    rng = np.random.default_rng(5)
    # editor: room tone and keys
    mx.add(pad([mtof(m) for m in (38, 50, 57)], 5.0, attack=1.5), 0.0, 0.12, rev=0.4, bus="music")
    for tt in typing_times("intro"):
        mx.add(key_click(rng), tt, 0.32, pan=rng.uniform(-0.25, 0.25), rev=0.05)
    mx.add(shaped_noise(2.7, lambda s: 250 * 28 ** (s / 2.7), lambda s: 0.45 + 0 * s, 1), 2.8, 0.22, rev=0.3)
    # stream: data blips over a rising wind
    for k in range(20):
        f = mtof(int(rng.choice([74, 77, 79, 81, 84, 86, 89])))
        mx.add(fm_bell(f, 0.25, 1.2, 2.0, 12), 3.0 + k * 0.125, 0.05, pan=rng.uniform(-0.7, 0.7), rev=0.3)
    mx.add(shaped_noise(1.0, lambda s: 6000 * (0.05 ** (s / 1.0)), lambda s: 0.6 + 0 * s, 2), 5.1, 0.25, rev=0.4)
    # whale: ocean, calls, pings
    brown = fft_filter(np.cumsum(rng.standard_normal(int(6.6 * SR))), 25, 320)
    brown = brown / np.abs(brown).max() * np.minimum(1, tvec(6.6) / 0.8) * np.minimum(1, (6.6 - tvec(6.6)) / 0.6)
    mx.add(brown, 5.3, 0.35, rev=0.2)
    mx.add(boom(3), 5.5, 0.35, rev=0.3)
    mx.add(pad([mtof(m) for m in (38, 45, 50, 57)], 3.0), 5.5, 0.12, rev=0.6, bus="music")
    mx.add(pad([mtof(m) for m in (34, 46, 50, 53)], 3.0), 8.5, 0.12, rev=0.6, bus="music")
    mx.add(whale_call(2.4, [(0, 180), (0.6, 320), (1.4, 260), (2.4, 140)]), 6.0, 0.3, pan=-0.3, rev=0.9)
    mx.add(whale_call(2.6, [(0, 240), (0.8, 430), (1.6, 380), (2.6, 200)], 1), 8.7, 0.26, pan=0.3, rev=0.9)
    mx.add(fm_bell(mtof(86), 2.5, 1.5, 1.41, 1.5), 7.2, 0.07, pan=0.4, rev=0.8)
    mx.add(fm_bell(mtof(81), 2.5, 1.5, 1.41, 1.5), 9.9, 0.07, pan=-0.4, rev=0.8)
    mx.add(shaped_noise(1.9, lambda s: 200 * 45 ** (s / 1.9), lambda s: 0.35 + 0 * s, 3), 10.6, 0.3, rev=0.3)
    for k in range(16):
        tt = 11.5 + k / 16
        mx.add(clap(k), tt, 0.04 + 0.16 * k / 16, rev=0.1)
    for f0 in (mtof(62), mtof(69), mtof(74)):
        t = tvec(1.9)
        sweep = np.sin(TAU * np.cumsum(f0 * 2 ** (t / 1.9 * 1.0)) / SR) * (t / 1.9) ** 2
        mx.add(sweep, 10.6, 0.05, rev=0.4, bus="music")
    # groove: animals and shapes
    prog = ((12.5, "Dm"), (14.5, "Bb"), (16.5, "F"), (18.5, "C"), (20.5, "Dm"), (22.5, "Bb"), (24.5, "Gm"),
            (25.25, "A"), (26.0, None))
    mx.add(boom(4), 12.5, 0.5, rev=0.3)
    for tt, g in ((12.5, 0.3), (20.5, 0.25), (15.0, 0.12), (17.5, 0.12)):
        mx.add(noise_hit(2.0, 2.2, 2500, None, int(tt * 10)), tt, g, rev=0.3)
    for (t0, name), (t1, _) in zip(prog[:-1], prog[1:]):
        notes = CHORDS[name]
        mx.add(pad([mtof(m) for m in notes], t1 - t0, attack=0.2, release=0.6), t0, 0.1, rev=0.35, bus="music")
        k = 0
        while t0 + k * 0.25 < t1 - 1e-6:
            tt = t0 + k * 0.25
            mx.add(bass(mtof(ROOTS[name] + (12 if k % 2 else 0)), 0.24), tt, 0.24, bus="music")
            tones = sorted(notes) + [n + 12 for n in sorted(notes)]
            pat = (0, 2, 4, 6, 5, 3, 1, 4)
            for j in range(2):
                ta = tt + j * 0.125
                note = tones[pat[(2 * k + j) % 8]] + 12
                if ta < 20.5:
                    mx.add(pluck(mtof(note), 0.5), ta, 0.08, pan=0.35 if j else -0.35, rev=0.25, bus="music")
                else:
                    mx.add(fm_bell(mtof(note + 12), 0.4, 1.8, 3.0, 7), ta, 0.06, pan=0.4 if j else -0.4, rev=0.3,
                           bus="music")
            k += 1
    for k in range(int((26.0 - 12.5) / 0.5)):
        tt = 12.5 + k * 0.5
        mx.kick(tt)
        mx.add(noise_hit(0.08, 70, 7000, None, k), tt + 0.25, 0.1, pan=0.2)
        if k % 2:
            mx.add(clap(k), tt, 0.22, rev=0.2)
        if tt >= 20.5:
            mx.add(noise_hit(0.05, 90, 8000, None, k + 500), tt + 0.125, 0.05, pan=-0.3)
            mx.add(noise_hit(0.05, 90, 8000, None, k + 900), tt + 0.375, 0.05, pan=0.3)
    for tt in BEAT_CUTS:
        if tt > 21:
            mx.add(chirp(2400, 180, 0.15), tt, 0.12, rev=0.2)
    for k in range(16):
        mx.add(clap(k + 40), 25.0 + k / 16, 0.05 + 0.18 * k / 16, rev=0.15)
    mx.add(shaped_noise(1.5, lambda s: 300 * 30 ** (s / 1.5), lambda s: 0.4 + 0 * s, 5), 24.5, 0.22, rev=0.3)
    # cathedral: organ, bells, then fireworks
    mx.add(boom(6), 26.0, 0.5, rev=0.4)
    mx.add(noise_hit(2.5, 1.8, 2500, None, 77), 26.0, 0.25, rev=0.4)
    for t0, d, name in ((26.0, 2.5, "Dm"), (28.5, 2.5, "Bb"), (31.0, 2.5, "F"), (33.5, 1.5, "Gm"), (35.0, 1.5, "A")):
        notes = CHORDS[name]
        mx.add(organ([mtof(m) for m in notes] + [mtof(ROOTS[name])], d), t0, 0.16, rev=0.55, bus="music")
    for i, cue in enumerate((0.0,) + CATHEDRAL_CUES):
        note = (50, 57, 53, 55, 50, 62, 57, 45)[i]
        mx.add(church_bell(mtof(note), 4.0, i), 26.0 + cue, 0.16 if i else 0.3, pan=(-0.3, 0.3)[i % 2], rev=0.6)
    for k in range(12):
        note = (74, 77, 81, 86, 81, 77)[k % 6]
        mx.add(fm_bell(mtof(note), 0.9, 1.6, 3.5, 4), 32.5 + k * 0.125, 0.05, pan=rng.uniform(-0.6, 0.6), rev=0.5)
    for k in range(5):
        mx.add(pluck(mtof((62, 65, 69, 74, 77)[k]), 1.2, 1.5), 34.0 + k * 0.16, 0.12, rev=0.5, bus="music")
    for k in range(4):
        mx.kick(31.0 + k, 0.45)
        mx.add(bass(mtof(ROOTS["F" if k < 2 else "Gm"]), 0.9), 31.0 + k, 0.22, bus="music")
    for k in range(3):
        mx.kick(35.0 + k * 0.5, 0.5)
    for tb, x, yb, ci in FIREWORKS:
        t = tvec(0.65)
        whistle = np.sin(TAU * np.cumsum(700 * 3.5 ** (t / 0.65)) / SR) * np.minimum(1, t / 0.1) * (1 - t / 0.65)
        mx.add(whistle, tb - 0.7, 0.05, pan=x / 20, rev=0.3)
        mx.add(boom(int(tb * 7)), tb, 0.32, pan=x / 25, rev=0.4)
        mx.add(crackle(1.6, int(tb * 13)), tb + 0.25, 0.2, pan=x / 18, rev=0.3)
    # outro
    mx.add(shaped_noise(1.2, lambda s: 6000 * (0.04 ** (s / 1.2)), lambda s: 0.5 + 0 * s, 8), 36.3, 0.2, rev=0.3)
    mx.add(pad([mtof(m) for m in CHORDS["Dm9"]], 3.0, attack=0.05, release=1.0), 36.5, 0.14, rev=0.6, bus="music")
    mx.add(church_bell(mtof(50), 4.0, 9), 36.5, 0.3, rev=0.7)
    mx.add(boom(9), 36.5, 0.3, rev=0.4)
    for tt in typing_times("outro"):
        mx.add(key_click(rng), tt, 0.32, pan=rng.uniform(-0.25, 0.25), rev=0.05)
    return mx.master()


def write_wav(path, stereo):
    data = (np.clip(stereo.T, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


# -------------------------------------------------------------------- main --


def main(argv=None, default_out=None, description="Render the film made of its own source."):
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--out", default=default_out or os.path.join(os.path.dirname(os.path.abspath(__file__)), "out",
                                                                  "its_all_code.mp4"))
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=DURATION)
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--still", type=float)
    ap.add_argument("--png")
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--wav", help="only write the soundtrack to this path")
    args = ap.parse_args(argv)
    configure(args.scale)
    if args.wav:
        os.makedirs(os.path.dirname(os.path.abspath(args.wav)), exist_ok=True)
        write_wav(args.wav, compose())
        return
    if args.still is not None:
        if not 0.0 <= args.still < DURATION:
            ap.error("--still must be between 0 and %g seconds" % DURATION)
        img = (np.clip(render_at(args.still), 0, 1) * 255 + 0.5).astype(np.uint8)
        png = args.png or "still_%05.2f.png" % args.still
        os.makedirs(os.path.dirname(os.path.abspath(png)), exist_ok=True)
        Image.fromarray(img).save(png)
        return
    prepare()
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    times = args.start + np.arange(int(round((args.end - args.start) * args.fps))) / args.fps
    with tempfile.TemporaryDirectory() as tmp:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (RW, RH),
               "-r", str(args.fps), "-i", "-"]
        if not args.no_audio:
            wav = os.path.join(tmp, "sound.wav")
            write_wav(wav, compose())
            cmd += ["-ss", "%.3f" % args.start, "-i", wav, "-c:a", "aac", "-b:a", "192k", "-shortest"]
        cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(args.crf), "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", args.out]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        t_start = time.time()
        ctx = mp.get_context("fork")
        with ctx.Pool(args.jobs) as pool:
            for i, buf in enumerate(pool.imap(frame_bytes, times, chunksize=2)):
                proc.stdin.write(buf)
                if i % 30 == 0:
                    el = time.time() - t_start
                    eta = el / (i + 1) * (len(times) - i - 1)
                    print("frame %4d/%d  t=%5.2fs  %.0fs elapsed, ~%.0fs left" % (i, len(times), times[i], el, eta),
                          file=sys.stderr, flush=True)
        proc.stdin.close()
        if proc.wait() != 0:
            sys.exit("ffmpeg failed while writing %s" % args.out)
    print("wrote", args.out, file=sys.stderr)


if __name__ == "__main__":
    main()
# it's all code. literally.
