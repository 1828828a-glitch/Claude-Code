#!/usr/bin/env python3
"""crack: a 40 second film drawn only with words from crack Inc.'s website.

Same engine as film.py, new scenes and a new score. Apart from the clock and
floor numbers, the notes and the cursor, every character on screen is cut
from COPY below, the lines crack puts on its own site. Only the glow and the
backdrops are painted.

    python3 code_film/crack_film.py                                   # 1080x1350
    python3 code_film/crack_film.py --scale 0.5 --out code_film/out/c.mp4
    python3 code_film/crack_film.py --logo logo.png    # fill a logo image instead of the word
"""
from __future__ import annotations

import argparse
import math
import os
import sys
from functools import lru_cache
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import film as F  # noqa: E402
from film import (SR, TAU, Mix, SheetText, TubeText, bass, boom, church_bell, circle, clap,  # noqa: E402
                  curve_text, ease, fft_filter, fm_bell, gradient, hsv, key_click, lerp, mtof, noise_hit, nrm,
                  organ, pad, pluck, rand01, rand_dirs, rot_y, rot_z, shade, shaped_noise, side_frames, smooth, span,
                  text_block, text_run, tvec)

# ---------------------------------------------------------------- material --
# Lines copied as they appear on https://www.crack-inc.co.jp/ .

COPY = (
    "誰も喜んでいない常識に、ヒビを",
    "自社が思っている以上に、自社のことを魅力的に表現されるお覚悟はございますか？",
    "新しい価値観を駆使して既存の概念に、ヒビを入れる。",
    "守っていきたいものがあるからこそ、新しい概念にトライできる。",
    "今までのやり方に少しヒビを入れて未来に向けた挑戦をしたい",
    "飾って自慢したくなる、企業理念を。",
    "歌って聞かせたくなる、企業理念を。",
    "crack社は、企業の独自性や素晴らしき理念をミッション、ビジョン、バリューに代表されるような言葉の表現だけに"
    "とどまらず、ARTや音楽で表現するブランディング会社です。",
    "若い世代に選ばれる企業になる",
    "自分達を誇れる組織にする",
    "今の若者が好んで使うInstagramでは、一投稿あたり平均1.8秒しか見ていません。",
    "この短時間で興味を引けなければ、若者は深掘りしません。",
    "企業に、一瞬で伝わる魅力をもたらす",
    "御社の魅力、もっとパッと一瞬で伝わるように、させてください。説得するのは、その後でも良いはずです。",
    "Are you ready to express your company more attractively than you think?",
    "This path leads to darkness. However, your company still has many untapped potentials.",
)

JP_FONTS = ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf")
WORD_FONTS = ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")
LOGO = {"path": None}


def zen(s):
    """Half-width ASCII to full-width, so every glyph fills the same square cell."""
    return "".join(chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in s)


F.use_material([zen(s) for s in COPY], [np.full(len(s), i, np.int8) for i, s in enumerate(COPY)],
               font_files=JP_FONTS, ref="あ", extra=zen("0123456789F|") + "♪♫")


def ids(text):
    return F._codes(text)


WHITE = np.array([0.95, 0.96, 1.0], np.float32)
GOLD = np.array([1.0, 0.78, 0.38], np.float32)
GREY = np.array([0.62, 0.64, 0.7], np.float32)

# ------------------------------------------------------------------ timing --

HEAD = ("誰も喜んでいない", "常識に、ヒビを")
HEAD_TYPING, END_TYPING = (0.3, 2.3, 11), (36.8, 38.5, 12)
CRACK_T0, SHATTER_T0 = 2.55, 4.0
GALLERY_TITLE = ("飾って自慢したくなる、", "企業理念を。")
SONG_TITLE = ("歌って聞かせたくなる、", "企業理念を。")
TITLE_T0, TITLE_T1 = 16.5, 18.0
WORD_CRACK = 34.0
END_CRACK = 38.65

SCENES = (
    ("wall", 0.0, 5.5, 0.0),
    ("sky", 5.5, 11.0, 0.6),
    ("clock", 11.0, 12.75, 0.0),
    ("eye", 12.75, 14.5, 0.25),
    ("gallery", 14.5, 20.5, 0.0),
    ("staves", 20.5, 23.0, 0.0),
    ("violin", 23.0, 25.5, 0.0),
    ("eq", 25.5, 27.5, 0.0),
    ("elevator", 27.5, 32.5, 0.0),
    ("word", 32.5, 36.5, 0.35),
    ("end", 36.5, 40.0, 0.5),
)


def typing_times(which):
    t0, t1, seed = HEAD_TYPING if which == "head" else END_TYPING
    n = sum(len(s) for s in HEAD)
    gaps = np.random.default_rng(seed).gamma(4.0, 1.0, n)
    return t0 + (t1 - t0) * np.cumsum(gaps) / gaps.sum()


def title_times():
    n = sum(len(s) for s in GALLERY_TITLE)
    return TITLE_T0 + (TITLE_T1 - TITLE_T0) * np.arange(n) / (n - 1)


# ----------------------------------------------------------------- helpers --


def text_rows(lines, gh, center, z=0.0, lead=1.3):
    """Centred rows of the given strings: positions and glyph ids, in reading order."""
    P, ch = [], []
    k = len(lines)
    for li, line in enumerate(lines):
        c = ids(line)
        n = len(c)
        x = center[0] + (np.arange(n) - (n - 1) / 2) * gh * F.ASPECT
        y = np.full(n, center[1] + ((k - 1) / 2 - li) * gh * lead)
        P.append(np.stack([x, y, np.full(n, center[2] + z)], 1))
        ch.append(c)
    return np.concatenate(P), np.concatenate(ch)


def headline(gh, center):
    P, ch = text_rows(HEAD, gh, center)
    col = np.tile(WHITE, (len(ch), 1))
    col[len(HEAD[0]) + 4:] = GOLD  # ヒビを
    return P, ch, col


def draw_typed(cv, t, which, gh, center=(0.0, 0.0, 0.0), P=None, inten=1.3):
    hp, hc, hcol = headline(gh, center)
    if P is not None:
        hp = P
    typed = int(np.searchsorted(typing_times(which), t, side="right"))
    if typed:
        cv.glyphs(hp[:typed], gh, hc[:typed], hcol[:typed], inten)
    if (t * 2.2) % 1 < 0.62 and inten > 0.05:
        half = np.array([gh * F.ASPECT * 0.55, 0, 0])
        cp = hp[-1] + half if typed >= len(hc) else hp[typed] - half
        cv.glyphs([cp], gh * 1.05, ids("｜"), WHITE, inten)


def nearest(A, B):
    d, idx = np.empty(len(A)), np.empty(len(A), int)
    for a in range(0, len(A), 2000):
        dd = ((A[a:a + 2000, None, :] - B[None, :, :]) ** 2).sum(-1)
        idx[a:a + 2000] = dd.argmin(1)
        d[a:a + 2000] = np.sqrt(dd.min(1))
    return d, idx


class Fracture:
    """A branching crack in a plane: points, and the moment each one opens."""

    def __init__(self, origin, seed, angles, length=(6.0, 14.0), step=0.2, speed=9.0, fork=0.07, depth=3,
                 wobble=0.22):
        rng = np.random.default_rng(seed)
        pts, ts, lv, starts = [], [], [], []

        def grow(p, ang, t0, d, L):
            starts.append(t0)
            p = np.array(p, float)
            for i in range(int(L / step)):
                ang += rng.normal(0, wobble)
                p = p + step * np.array([math.cos(ang), math.sin(ang)])
                ti = t0 + (i + 1) * step / speed
                pts.append(p.copy())
                ts.append(ti)
                lv.append(d)
                if d < depth and rng.random() < fork:
                    grow(p, ang + rng.choice([-1, 1]) * rng.uniform(0.35, 1.0), ti, d + 1, L * 0.5)

        for a in angles:
            grow(origin, a + rng.uniform(-0.15, 0.15), rng.uniform(0, 0.1), 0, rng.uniform(*length))
        self.pts, self.t, self.level = np.array(pts), np.array(ts), np.array(lv)
        self.starts = np.array(sorted(starts))
        self.ch = text_run(len(self.pts), int(seed) * 37)[0]


def wing(sheet, root, fwd, side, lift, scale=1.0):
    up = np.array([0.0, 1.0, 0.0])
    lat = nrm(np.cross(fwd, up)) * side
    return sheet.place(root, nrm(lat * math.cos(lift) + up * math.sin(lift)) * scale, fwd * scale)[0]


def draw_butterfly(cv, assets, p, fwd, t, hue, phase, scale=1.0, inten=1.2):
    lift = 0.1 + 1.25 * abs(math.sin(TAU * 3.2 * t + phase))
    for sheet, tone in ((assets.upper, 0.0), (assets.lower, 0.06)):
        for side in (1, -1):
            P = wing(sheet, p, fwd, side, lift, scale)
            r = np.hypot(sheet.uv[:, 0], sheet.uv[:, 1])
            col = hsv(hue + tone + 0.08 * r, 0.75 - 0.3 * np.clip(1 - r * 1.6, 0, 1), 1.0)
            cv.glyphs(P, 0.055 * scale, sheet.ch, col, inten * (0.7 + 0.5 * np.clip(1 - r, 0, 1)))
    body = p + np.outer(np.linspace(-0.3, 0.35, 8), fwd) * scale
    cv.glyphs(body, 0.07 * scale, text_run(8, int(hue * 1000))[0], (0.3, 0.25, 0.2), 0.8)


# ------------------------------------------------------------------ assets --


@lru_cache(maxsize=1)
def wall_assets():
    gh = 0.42
    cw = gh * F.ASPECT
    xs, ys = np.arange(-11.0, 11.0, cw), np.arange(14.0, -14.0, -gh)
    X, Y = np.meshgrid(xs, ys)
    jj, ii = np.meshgrid(np.arange(len(ys)), np.arange(len(xs)), indexing="ij")
    ch = ids("常識")[(ii + jj) % 2].ravel()
    P = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], 1)
    keep = rand01(len(P), 3) > 0.05
    P, ch = P[keep], ch[keep]
    head_gh = 1.2
    hp, hc, hcol = headline(head_gh, (0.0, 0.0, 0.4))
    hi = len(HEAD[0]) + 4
    origin = ((hp[hi, 0] + hp[hi + 1, 0]) / 2, hp[hi, 1] - 0.2)
    net = Fracture(origin, 5, [k / 9 * TAU for k in range(9)], length=(8, 16), speed=10.0)
    d, near = nearest(P[:, :2], net.pts)
    rng = np.random.default_rng(6)
    seeds = np.concatenate([net.pts[rng.choice(len(net.pts), 30, replace=False)],
                            rng.uniform([-11, -14], [11, 14], (24, 2))])
    allp = np.concatenate([P[:, :2], net.pts, hp[:, :2]])
    _, sid = nearest(allp, seeds)
    ns = len(seeds)
    cnt = np.maximum(np.bincount(sid, minlength=ns), 1)
    centers = np.stack([np.bincount(sid, weights=allp[:, k], minlength=ns) / cnt for k in range(2)]
                       + [np.zeros(ns)], 1)
    away = nrm(np.concatenate([centers[:, :2] - np.asarray(origin), np.zeros((ns, 1))], 1))
    vel = away * (2.0 + 5.0 * rand01(ns, 7))[:, None] + np.array([0, 0, 1.0]) * (5.0 + 12.0 * rand01(ns, 8))[:, None]
    n_wall, n_net = len(P), len(net.pts)
    return SimpleNamespace(P=P, ch=ch, d=d, tp=net.t[near], net=net, hp=hp, head_gh=head_gh,
                           origin=np.array([origin[0], origin[1], 0.0]), sid_wall=sid[:n_wall],
                           sid_net=sid[n_wall:n_wall + n_net], sid_head=sid[n_wall + n_net:], centers=centers,
                           vel=vel, axis=rand_dirs(ns, 9), spin=1.5 + 4.5 * rand01(ns, 10))


def shard_move(P, sid, A, tau):
    if tau <= 0:
        return P
    c, k = A.centers[sid], A.axis[sid]
    th = (A.spin[sid] * tau)[:, None]
    p = P - c
    rot = p * np.cos(th) + np.cross(k, p) * np.sin(th) + k * np.sum(k * p, 1, keepdims=True) * (1 - np.cos(th))
    return c + rot + A.vel[sid] * tau + np.array([0.0, -2.5, 0.0]) * tau * tau


@lru_cache(maxsize=1)
def sky_assets():
    rng = np.random.default_rng(14)
    clouds = []
    for i in range(11):
        rx, ry = rng.uniform(3.5, 7.5), rng.uniform(1.2, 2.4)
        a = np.linspace(0, TAU, 48)
        wob = 1 + 0.18 * np.sin(a * 5 + i) + 0.1 * np.sin(a * 9 + 2 * i)
        sh = SheetText(np.stack([rx * wob * np.cos(a), ry * wob * np.sin(a)], 1), 0.34, line0=i * 3, seed=100 + i)
        rr = np.sqrt((sh.uv[:, 0] / rx) ** 2 + (sh.uv[:, 1] / ry) ** 2)
        c = np.array([rng.uniform(-16, 16), rng.uniform(-7, 8), -8 - i * 6.5 + rng.uniform(-2, 2)])
        clouds.append((c, sh, np.clip(1 - rr, 0, 1) ** 0.8, np.clip(sh.uv[:, 1] / ry, -1, 1)))
    gulls = [((-14, 3.5, -20), (3.2, 0.2, 0.6), 0.0), ((-18, 1.0, -30), (3.6, 0.1, 0.0), 1.3),
             ((12, 5.0, -24), (-3.0, 0.0, 0.8), 2.1), ((-10, -2.0, -14), (2.8, 0.3, 1.5), 0.7),
             ((16, 2.0, -40), (-3.4, 0.2, 0.0), 2.9), ((-6, 6.0, -36), (2.5, -0.1, 0.5), 1.9)]
    flies = []
    for i in range(12):
        flies.append((np.array([rng.uniform(-6, 6), rng.uniform(-3, 4), rng.uniform(-32, 0)]),
                      np.array([rng.uniform(-1.2, 1.2), rng.uniform(-0.2, 0.5), rng.uniform(0.5, 2.5)]),
                      float(rng.choice([0.02, 0.08, 0.55, 0.6, 0.85, 0.92])), rng.uniform(0, TAU)))
    return SimpleNamespace(
        clouds=clouds, gulls=gulls, flies=flies,
        gull_wing=SheetText([(0, 0.24), (0.7, 0.19), (1.2, 0.1), (1.75, 0.0), (1.5, -0.08), (0.8, -0.18), (0, -0.14)],
                            0.07, line0=4, seed=120),
        gull_body=TubeText(0.95, 0.12, 0.07, line0=6, seed=121),
        upper=SheetText([(0, 0.05), (0.35, 0.45), (0.75, 0.55), (0.95, 0.3), (0.7, 0.05), (0.2, -0.02)], 0.055,
                        line0=7, seed=122),
        lower=SheetText([(0, -0.02), (0.55, -0.1), (0.7, -0.45), (0.45, -0.65), (0.15, -0.35)], 0.055, line0=8,
                        seed=123))


def paint(kind, U, V, t):
    """Colour of a painting at (U, V) in [0, 1]^2."""
    n = len(U)
    col = np.empty((n, 3), np.float32)
    inten = np.full(n, 0.9)
    if kind == 0:  # sunset over the sea
        col[:] = lerp((1.0, 0.55, 0.3), (0.3, 0.3, 0.75), V[:, None])
        sun = np.hypot(U - 0.5, (V - 0.6) * 1.2) < 0.17
        col[sun] = (1.0, 0.88, 0.45)
        inten[sun] = 1.5
        sea = V < 0.38
        col[sea] = lerp((0.15, 0.25, 0.6), (1.0, 0.7, 0.4), (np.sin(V[sea] * 60 + U[sea] * 3) > 0.6)[:, None])
    elif kind == 1:  # a breaking wave
        crest = 0.45 + 0.15 * np.sin(U * 9 + t)
        col[:] = (0.15, 0.3, 0.75)
        foam = np.abs(V - crest) < 0.06
        col[foam] = (0.92, 0.96, 1.0)
        inten[foam] = 1.4
        col[V > crest + 0.06] = (0.95, 0.88, 0.75)
    elif kind == 2:  # a portrait
        col[:] = (0.1, 0.35, 0.35)
        head = ((U - 0.5) / 0.18) ** 2 + ((V - 0.63) / 0.22) ** 2 < 1
        body = (V < 0.34) & (np.abs(U - 0.5) < 0.18 + (0.34 - V) * 0.9)
        col[head] = (1.0, 0.78, 0.62)
        col[body] = (0.85, 0.22, 0.32)
        inten[head | body] = 1.3
    elif kind == 3:  # a butterfly
        x = np.abs(U - 0.5)
        up = ((x - 0.2) / 0.17) ** 2 + ((V - 0.6) / 0.2) ** 2 < 1
        lo = ((x - 0.15) / 0.12) ** 2 + ((V - 0.33) / 0.14) ** 2 < 1
        col[:] = (0.95, 0.9, 0.8)
        col[up] = (0.95, 0.3, 0.75)
        col[lo] = (0.3, 0.8, 1.0)
        inten[up | lo] = 1.4
    elif kind == 4:  # mountains
        col[:] = (1.0, 0.75, 0.55)
        far = V < 0.62 - 0.6 * np.abs(U - 0.38)
        near = V < 0.42 - 0.7 * np.abs(U - 0.75)
        col[far] = (0.42, 0.3, 0.65)
        col[near] = (0.62, 0.38, 0.78)
    elif kind == 5:  # colour field
        col[:] = hsv(U * 0.6 + V * 0.4 + t * 0.08, 0.6, 1.0)
        inten[:] = 1.1
    elif kind == 6:  # target
        col[:] = hsv(np.hypot(U - 0.5, V - 0.5) * 3 + t * 0.1, 0.65, 1.0)
        inten[:] = 1.1
    else:  # a crack of light
        col[:] = (0.25, 0.25, 0.3)
        line = np.abs(V - (0.5 + 0.25 * np.sin(U * 7) * U)) < 0.035
        col[line] = GOLD
        inten[line] = 2.0
    return col, inten


@lru_cache(maxsize=1)
def gallery_assets():
    frames = []
    for k in range(8):
        for side in (-1, 1):
            z = -2.0 - 5.0 * k - (2.5 if side > 0 else 0.0)
            w, h = (2.4, 3.0) if (k + side) % 2 else (3.2, 2.3)
            sheet = SheetText([(0, 0), (w, 0), (w, h), (0, h)], 0.1, line0=k * 7 + (side > 0) * 3,
                              seed=300 + k * 2 + (side > 0))
            frames.append((side, z, w, h, (2 * k + (side > 0)) % 8, sheet))
    walls = SheetText([(0, 0), (48, 0), (48, 5.0), (0, 5.0)], 0.16, line0=2, seed=330)
    floor = SheetText([(-4, 0), (4, 0), (4, 48), (-4, 48)], 0.14, line0=5, seed=331)
    return SimpleNamespace(frames=frames, walls=walls, floor=floor)


@lru_cache(maxsize=1)
def violin_assets():
    y = np.linspace(0, 3.6, 140)

    def half(y):
        e1 = 1.0 * np.sqrt(np.clip(1 - ((y - 0.95) / 0.98) ** 2, 0, 1))
        e2 = 0.8 * np.sqrt(np.clip(1 - ((y - 2.75) / 0.86) ** 2, 0, 1))
        e3 = 0.6 * np.sqrt(np.clip(1 - ((y - 1.85) / 0.48) ** 2, 0, 1))
        return np.maximum(np.maximum(e1, e2), e3)

    w = half(y)
    outline = np.concatenate([np.stack([w, y], 1), np.stack([-w[::-1], y[::-1]], 1)])
    holes = []
    for sx in (-1, 1):
        a = np.linspace(0, TAU, 24)
        holes.append(np.stack([sx * 0.42 + 0.05 * np.cos(a) + 0.08 * sx * np.sin(a), 1.85 + 0.4 * np.sin(a)], 1))
    th = np.linspace(0, 4 * math.pi, 80)
    r = 0.22 * np.exp(-0.16 * th)
    return SimpleNamespace(
        outline=outline, holes=holes,
        body=SheetText(outline, 0.075, line0=2, seed=400, holes=holes),
        neck=SheetText([(-0.14, 3.55), (0.14, 3.55), (0.12, 6.0), (-0.12, 6.0)], 0.06, line0=6, seed=401),
        board=SheetText([(-0.17, 2.5), (0.17, 2.5), (0.13, 5.95), (-0.13, 5.95)], 0.06, line0=9, seed=402),
        tail=SheetText([(-0.26, 0.25), (0.26, 0.25), (0.13, 1.35), (-0.13, 1.35)], 0.06, line0=12, seed=403),
        scroll=np.stack([np.zeros_like(th), 6.2 + r * np.sin(th), 0.0 + r * np.cos(th)], 1))


@lru_cache(maxsize=1)
def shaft_assets():
    wall = SheetText([(0, 0), (6, 0), (6, 44), (0, 44)], 0.3, line0=3, seed=500)
    return SimpleNamespace(wall=wall)


def word_mask():
    if LOGO["path"]:
        im = Image.open(LOGO["path"]).convert("RGBA")
        a = np.asarray(im, np.float32)
        if a[..., 3].min() < 250:
            m = a[..., 3] > 128
        else:
            lum = a[..., :3].mean(-1)
            m = lum < 128 if lum.mean() > 128 else lum >= 128
    else:
        path = next((p for p in WORD_FONTS if os.path.exists(p)), None)
        font = ImageFont.truetype(path, 300) if path else ImageFont.load_default()
        im = Image.new("L", (1400, 420), 0)
        ImageDraw.Draw(im).text((20, 20), "crack", fill=255, font=font)
        m = np.asarray(im) > 128
    ys, xs = np.nonzero(m)
    if not len(ys):
        sys.exit("--logo: no shape found in %s (it is blank or fully transparent)" % LOGO["path"])
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


@lru_cache(maxsize=4)
def word_layout(width, gh, seed=0, max_height=None):
    """Glyphs filling the word (or logo), fitted inside width x max_height."""
    m = word_mask()
    h, w = m.shape
    scale = width / w if max_height is None else min(width / w, max_height / h)
    width, height = w * scale, h * scale
    cw = gh * F.ASPECT
    xs, ys = np.arange(-width / 2, width / 2, cw), np.arange(height / 2, -height / 2, -gh)
    X, Y = np.meshgrid(xs, ys)
    px = np.clip(((X + width / 2) / scale).astype(int), 0, w - 1)
    py = np.clip(((height / 2 - Y) / scale).astype(int), 0, h - 1)
    ch, _ = text_block(len(ys), len(xs), seed)
    keep = m[py, px] & (ch > 0)
    P = np.stack([X[keep], Y[keep], np.zeros(keep.sum())], 1)
    er = m.copy()
    k = max(1, int(round(gh / scale * 0.6)))
    for oy, ox in ((k, 0), (-k, 0), (0, k), (0, -k)):
        er &= np.roll(np.roll(m, oy, 0), ox, 1)
    ey, ex = np.nonzero(m & ~er)
    step = max(1, len(ey) // max(1, int((2 * (width + height)) / (cw * 0.8)) * 3))
    ey, ex = ey[::step], ex[::step]
    E = np.stack([ex * scale - width / 2, height / 2 - ey * scale, np.zeros(len(ex))], 1)
    return SimpleNamespace(P=P, ch=ch[keep], E=E, ech=text_run(len(E), 77)[0], height=height)


@lru_cache(maxsize=1)
def word_assets():
    L = word_layout(9.0, 0.09, 0, 3.4)
    net = Fracture((-4.8, 0.1), 21, [0.0], length=(10.5, 11.0), step=0.12, speed=8.0, fork=0.08, depth=2,
                   wobble=0.07)
    d, near = nearest(L.P[:, :2], net.pts)
    side = np.sign(L.P[:, 1] - net.pts[near, 1])
    de, ne = nearest(L.E[:, :2], net.pts)
    return SimpleNamespace(L=L, net=net, d=d, tp=net.t[near], side=side, de=de, tpe=net.t[ne],
                           sidee=np.sign(L.E[:, 1] - net.pts[ne, 1]))


# ------------------------------------------------------------------ scenes --


def scene_wall(cv, u, dur):
    A = wall_assets()
    tc, ts = u - CRACK_T0, u - SHATTER_T0
    cv.bg = gradient(cv.W, cv.H, (0.025, 0.025, 0.035), (0.005, 0.005, 0.01))
    cv.exposure, cv.bloom = 1.35, 0.8
    jolt = np.zeros(2)
    for s in A.net.starts[:14]:
        dt = tc - s
        if 0 <= dt < 0.3:
            jolt += 0.09 * math.exp(-dt * 16) * np.array([math.sin(s * 91), math.cos(s * 57)])
    push = ease(span(u, 0.0, 4.0))
    cv.camera((jolt[0], jolt[1], 24.0 - 2.0 * push), (jolt[0] * 0.5, jolt[1] * 0.5, 0.0), 40.0)
    fade = 1 - smooth(span(ts, 0.6, 2.0))
    lit = np.where(tc >= A.tp, np.exp(-A.d / 0.4), 0.0)
    zone = (np.abs(A.P[:, 1]) < 2.1) & (np.abs(A.P[:, 0]) < 5.8)
    inten = 0.3 * np.where(zone, 0.35, 1.0) + 1.5 * lit
    if ts > 0:
        inten = inten + 0.6 * smooth(ts / 0.3)  # shards catch the light behind them
    cv.glyphs(shard_move(A.P, A.sid_wall, A, ts), 0.42, A.ch, lerp(GREY, GOLD, lit[:, None]), inten * fade)
    vis = tc >= A.net.t
    if vis.any():
        heat = np.exp(-(tc - A.net.t[vis]) * 5)
        Q = np.concatenate([A.net.pts[vis], np.full((vis.sum(), 1), 0.2)], 1)
        cv.glyphs(shard_move(Q, A.sid_net[vis], A, ts), 0.3, A.net.ch[vis], lerp(GOLD, (1, 1, 1), heat[:, None]),
                  (1.6 + 2.5 * heat) * fade)
    draw_typed(cv, cv.t, "head", A.head_gh, P=shard_move(A.hp, A.sid_head, A, ts), inten=1.4 * fade)
    if tc > 0:
        if ts < 0:
            cv.glow(A.origin - np.array([0, 0, 1.0]), 1.0 + 3.0 * tc, (1.0, 0.82, 0.55), min(1.0, 0.25 + 0.3 * tc))
        else:
            cv.glow(A.origin - np.array([0, 0, 1.0]), 4.0 + 16.0 * ts, (1.0, 0.84, 0.6),
                    0.55 + 0.55 * smooth(ts / 1.4))


def scene_sky(cv, u, dur):
    S = sky_assets()
    cv.bg = gradient(cv.W, cv.H, (0.03, 0.05, 0.14), (0.24, 0.13, 0.2)).copy()
    cv.exposure, cv.bloom = 1.3, 0.8
    cv.occlusion = (0.4, 0.3)
    eye = np.array([0.6 * math.sin(u * 0.5), 0.3 + 0.3 * math.sin(u * 0.7), 12.0 - 8.5 * u])
    cv.camera(eye, eye + np.array([0.0, 0.1, -10.0]), 50.0, roll=0.05 * math.sin(u))
    cv.glow((0.0, -3.0, eye[2] - 120.0), 40.0, (1.0, 0.6, 0.4), 0.45)
    for i, (c, sh, prof, vv) in enumerate(S.clouds):
        P, _ = sh.place(c + np.array([0.3 * u * (1 if i % 2 else -1), 0, 0]), (1, 0, 0), (0, 1, 0))
        col = lerp((0.72, 0.6, 0.85), (1.0, 0.93, 0.86), ((vv + 1) / 2)[:, None])
        puff = 0.7 + 0.3 * np.sin(sh.uv[:, 0] * 1.3 + sh.uv[:, 1] * 2.1 + i + u)
        cv.glyphs(P, 0.34, sh.ch, col, prof * 0.55 * puff)
        cv.glyphs(P + np.array([0.4, -0.3, -0.8]), 0.34, sh.ch, col * 0.8, prof * 0.3 * puff)
    line = zen("新しい価値観を駆使して既存の概念に、ヒビを入れる。")
    P, c = text_rows((line,), 0.55, (6.0 - 1.4 * u, 1.2, -24.0))
    cv.glyphs(P, 0.55, c, WHITE, 0.75)
    for p0, v, ph in S.gulls:
        v = np.asarray(v, float)
        fwd = nrm(v)
        p = np.asarray(p0, float) + v * u + np.array([0.0, 0.15 * math.sin(2 * u + ph), 0.0])
        lift = 0.15 + 0.55 * math.sin(TAU * 2.2 * u + ph)
        for side in (1, -1):
            cv.glyphs(wing(S.gull_wing, p, fwd, side, lift), 0.07, S.gull_wing.ch, WHITE, 1.1, solid=True)
        Bp, _, keep = S.gull_body.eval(p + np.outer(np.linspace(-0.45, 0.5, 12), fwd),
                                       F.profile(12, [0, 0.4, 1], [0.05, 0.12, 0.06]))
        cv.glyphs(Bp, 0.07, S.gull_body.ch[keep], WHITE, 1.0, solid=True)
    for p0, v, hue, ph in S.flies:
        p = p0 + v * u + np.array([0.3 * math.sin(2.3 * u + ph), 0.25 * math.sin(4 * u + ph), 0.0])
        draw_butterfly(cv, S, p, nrm(v + np.array([0.0, 0.3, 0.0])), u, hue, ph, 1.0)


def scene_clock(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.03, 0.03, 0.05), (0.0, 0.0, 0.0))
    cv.exposure, cv.bloom = 1.35, 0.75
    k = ease(span(u, 1.2, 1.75))
    cv.camera(lerp((1.2, -1.0, 13.0), (0.0, -0.6, 4.0), k), lerp((0, 0, 0), (0, -0.9, 0), k), 42.0,
              roll=0.06 * math.sin(u * 2))
    R = 4.4
    for j, rr in enumerate((R, R + 0.22, R + 0.44)):
        P, c, _, _ = curve_text(circle((0, 0, 0), rr, (1, 0, 0), (0, 1, 0), 180), 0.18, offset=j * 200)
        cv.glyphs(P, 0.18, c, lerp(WHITE, GOLD, 0.3 + 0.3 * j), 1.1)
    for m in range(60):
        a = math.pi / 2 - m / 60 * TAU
        r0 = R - (0.75 if m % 5 == 0 else 0.35)
        d = np.array([math.cos(a), math.sin(a), 0.0])
        P, c, _, _ = curve_text(np.array([d * r0, d * (R - 0.12)]), 0.14, offset=m * 7)
        cv.glyphs(P, 0.14, c, WHITE, 1.3 if m % 5 == 0 else 0.6)
    for h in range(1, 13):
        a = math.pi / 2 - h / 12 * TAU
        P, c = text_rows((zen(str(h)),), 0.6, (3.05 * math.cos(a), 3.05 * math.sin(a), 0.0))
        cv.glyphs(P, 0.6, c, WHITE, 1.2)
    phrase = zen("一投稿あたり平均1.8秒しか見ていません")
    c = ids(phrase)
    a = -math.pi / 2 + (np.arange(len(c)) - (len(c) - 1) / 2) * 0.2 * F.ASPECT / 2.15
    cv.glyphs(np.stack([2.15 * np.cos(a), 2.15 * np.sin(a), np.zeros(len(c))], 1), 0.2, c, GOLD, 1.0)
    for ang, ln, gh, col in ((math.pi / 2 - TAU * 10 / 12, 2.0, 0.2, WHITE), (math.pi / 2 - TAU * 2 / 12, 3.0, 0.16, WHITE)):
        d = np.array([math.cos(ang), math.sin(ang), 0.05])
        P, c, _, _ = curve_text(np.array([d * 0, d * ln]), gh, offset=int(ln * 100))
        cv.glyphs(P, gh, c, col, 1.0)
    run = min(u, 1.8)
    for j in range(3):
        ang = math.pi / 2 - TAU * max(run - j * 0.012, 0) / 1.8
        d = np.array([math.cos(ang), math.sin(ang), 0.1])
        P, c, _, _ = curve_text(np.array([-d * 0.6, d * 3.9]), 0.14, offset=400)
        cv.glyphs(P, 0.14, c, (1.0, 0.35, 0.3), 1.6 * (1 - j / 3))
    value = min(1.8, math.floor(u / 1.75 * 18 + 1e-6) / 10)
    P, c = text_rows((zen("%.1f" % value) + "秒",), 0.9, (0.0, 1.25, 0.2))
    cv.glyphs(P, 0.9, c, GOLD, 1.6)


def scene_eye(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.02, 0.02, 0.04), (0.0, 0.0, 0.0))
    cv.exposure, cv.bloom = 1.35, 0.8
    cv.camera((0.3 * math.sin(u), 0.2, 15.0 - 1.0 * u), (0.0, 0.0, 0.0), 40.0)
    Wd, Hd = 4.0, 2.7
    blink = math.exp(-((u - 1.25) / 0.07) ** 2)
    opening = smooth(span(u, 0.0, 0.45)) * (1 - blink)

    def lid(x):
        return Hd * opening * np.clip(1 - (x / Wd) ** 2, 0, 1)

    x = np.linspace(-Wd, Wd, 120)
    for side in (1, -1):
        for o in range(4):
            pts = np.stack([x * (1 + 0.01 * o), side * (lid(x) + o * 0.12), np.full(len(x), 0.05)], 1)
            P, c, _, _ = curve_text(pts, 0.16, offset=o * 300 + (side > 0) * 1000)
            cv.glyphs(P, 0.16, c, WHITE, 1.2 - 0.25 * o)
    for k, rho in enumerate(np.arange(0.85, 2.55, 0.14)):
        n = int(TAU * rho / (0.15 * F.ASPECT))
        a = np.arange(n) / n * TAU + (1 if k % 2 else -1) * u * 0.6 + k
        P = np.stack([rho * np.cos(a), rho * np.sin(a), np.zeros(n)], 1)
        c, _ = text_run(n, 500 + k * 70)
        col = hsv(0.48 + 0.12 * np.sin(a * 3 + k) + 0.04 * k, 0.65, 1.0)
        inn = np.abs(P[:, 1]) < lid(P[:, 0])
        cv.glyphs(P[inn], 0.15, c[inn], col[inn], 1.2)
    c = ids(zen("企業に、一瞬で伝わる魅力をもたらす　") * 3)
    a = np.pi / 2 - np.arange(len(c)) * TAU / len(c) - u * 0.4
    P = np.stack([3.1 * np.cos(a), 3.1 * np.sin(a), np.zeros(len(c))], 1)
    inn = np.abs(P[:, 1]) < lid(P[:, 0])
    cv.glyphs(P[inn], 0.3, c[inn], WHITE, 1.4)
    if opening > 0.3:
        hl, _ = text_run(5, 60)
        cv.glyphs(np.array([[-0.45, 0.55, 0.2], [-0.3, 0.62, 0.2], [-0.55, 0.42, 0.2], [-0.38, 0.4, 0.2],
                            [0.5, -0.45, 0.2]]), 0.18, hl, WHITE, 2.0 * opening)


def scene_gallery(cv, u, dur):
    G = gallery_assets()
    cv.bg = gradient(cv.W, cv.H, (0.03, 0.025, 0.03), (0.01, 0.008, 0.01))
    cv.exposure, cv.bloom = 1.3, 0.7
    cv.occlusion = (0.35, 0.15)
    eye = np.array([0.4 * math.sin(0.6 * u), 1.75, 5.0 - 3.3 * u])
    yaw = 0.42 * math.sin(TAU * u / 4.5)
    cv.camera(eye, eye + 8 * np.array([math.sin(yaw), -0.02, -math.cos(yaw)]), 52.0)
    for side in (-1, 1):
        x = 4.0 * side
        if side < 0:
            P, _ = G.walls.place((x, 0, -42), (0, 0, 1), (0, 1, 0))
        else:
            P, _ = G.walls.place((x, 0, 6), (0, 0, -1), (0, 1, 0))
        cv.glyphs(P, 0.16, G.walls.ch, (0.75, 0.7, 0.62), 0.15, solid=True)
    P, _ = G.floor.place((0, 0, 6), (1, 0, 0), (0, 0, -1))
    cv.glyphs(P[::3], 0.14, G.floor.ch[::3], (0.6, 0.55, 0.5), 0.1)
    for side, z, w, h, kind, sheet in G.frames:
        y0 = 2.1 - h / 2
        if side < 0:
            P, _ = sheet.place((-3.97, y0, z + w / 2), (0, 0, -1), (0, 1, 0))
        else:
            P, _ = sheet.place((3.97, y0, z - w / 2), (0, 0, 1), (0, 1, 0))
        col, inten = paint(kind, sheet.uv[:, 0] / w, sheet.uv[:, 1] / h, cv.t)
        cv.glyphs(P, 0.1, sheet.ch, col, inten, solid=True)
        x = -3.95 if side < 0 else 3.95
        for k in range(3):
            m = 0.1 + 0.1 * k
            za, zb = z + w / 2 + m, z - w / 2 - m
            pts = np.array([(x, y0 - m, za), (x, y0 - m, zb), (x, y0 + h + m, zb), (x, y0 + h + m, za),
                            (x, y0 - m, za)], float)
            Q, c, _, _ = curve_text(pts, 0.1, offset=k * 77 + int(z * 13) % 500)
            cv.glyphs(Q, 0.1, c, GOLD, 1.3 - 0.3 * k, solid=True)
    P, c = text_rows(GALLERY_TITLE, 0.8, (0.0, 2.4, -44.0))
    shown = title_times() <= cv.t
    age = np.clip(cv.t - title_times(), 0, None)
    cv.glyphs(P[shown], 0.8, c[shown], lerp(GOLD, WHITE, np.exp(-age[shown] * 4)[:, None]),
              1.5 + 2.0 * np.exp(-age[shown] * 4))


def scene_staves(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.02, 0.015, 0.04), (0.0, 0.0, 0.0))
    cv.exposure, cv.bloom = 1.35, 0.8
    cv.camera((0.0, 0.5, 13.0 - 1.5 * u), (0.0, 0.0, 0.0), 46.0, roll=0.1 * math.sin(u * 1.3))
    beat = math.exp(-(u % 0.5) / 0.12)
    notes = ids("♪♫")
    for r, (rgb, ph, depth) in enumerate(((GOLD, 0.0, 0.0), ((0.45, 0.9, 1.0), 2.1, -3.0),
                                           ((1.0, 0.5, 0.85), 4.2, -6.0))):
        s = np.linspace(-14, 14, 400)
        C = np.stack([s, 1.6 * np.sin(0.35 * s + u * 1.5 + ph) + (1 - r) * 2.2,
                      depth + 1.2 * np.cos(0.25 * s + u + ph)], 1)
        N, _ = side_frames(nrm(np.gradient(C, axis=0)))
        for k in range(-2, 3):
            P, c, _, _ = curve_text(C + N * k * 0.24, 0.13, offset=r * 900 + k * 120 + int(u * 40))
            cv.glyphs(P, 0.13, c, rgb, 0.85)
        rng = np.random.default_rng(40 + r)
        for j in range(18):
            sj = -13.0 + 1.6 * j + (u * 3.0) % 1.6
            i = int(np.clip((sj + 14) / 28 * 399, 0, 399))
            k = int(rng.integers(-2, 3))
            p = C[i] + N[i] * (k * 0.24 + 0.15 * beat)
            cv.glyphs([p], 0.55, notes[j % 2], lerp(rgb, (1, 1, 1), 0.4), 1.4 + 1.2 * beat)


def scene_violin(cv, u, dur):
    V = violin_assets()
    cv.bg = gradient(cv.W, cv.H, (0.04, 0.02, 0.02), (0.0, 0.0, 0.0))
    cv.exposure, cv.bloom = 1.35, 0.75
    cv.occlusion = (0.12, 0.25)
    cv.camera((0.0, 0.2, 9.4), (0.0, 0.0, 0.0), 42.0)
    M = rot_y(-0.7 + 0.56 * u) @ rot_z(0.32)
    piv = np.array([0.0, 3.0, 0.0])

    def tf(P):
        return (np.asarray(P, float) - piv) @ M.T

    beat = math.exp(-(u % 0.5) / 0.15)
    grain = 0.5 + 0.5 * np.sin(V.body.uv[:, 0] * 22 + np.sin(V.body.uv[:, 1] * 3) * 2)
    wood = lerp((0.95, 0.48, 0.16), (1.0, 0.72, 0.36), grain[:, None])
    for z, k in ((0.13, 1.0), (-0.13, 0.35)):
        P, N = V.body.place((0, 0, z), (1, 0, 0), (0, 1, 0))
        Pw, Nw = tf(P), N @ M.T * (1 if z > 0 else -1)
        cv.glyphs(Pw, 0.075, V.body.ch, wood, k * shade(cv, Pw, Nw, amb=0.5, dif=0.6, rim=0.6, back=0.3),
                  solid=True)
    for z in (-0.09, 0.0, 0.09):
        P, c, _, _ = curve_text(np.concatenate([V.outline, V.outline[:1]], 0) @ np.array([[1, 0, 0], [0, 1, 0]])
                                + np.array([0, 0, z]), 0.07, offset=int(z * 1000) + 300)
        cv.glyphs(tf(P), 0.07, c, (1.0, 0.65, 0.3), 1.1, solid=True)
    for hole in V.holes:
        P, c, _, _ = curve_text(np.concatenate([hole, hole[:1]]) @ np.array([[1, 0, 0], [0, 1, 0]])
                                + np.array([0, 0, 0.14]), 0.05, offset=700)
        cv.glyphs(tf(P), 0.05, c, GOLD, 1.6)
    for sheet, z, rgb, k in ((V.neck, 0.12, (0.9, 0.55, 0.25), 1.0), (V.board, 0.2, (0.5, 0.45, 0.55), 0.8),
                             (V.tail, 0.2, (0.45, 0.35, 0.35), 0.7)):
        P, _ = sheet.place((0, 0, z), (1, 0, 0), (0, 1, 0))
        cv.glyphs(tf(P), 0.06, sheet.ch, rgb, k, solid=True)
    P, c, _, _ = curve_text(V.scroll, 0.05, offset=800)
    cv.glyphs(tf(P), 0.05, c, (1.0, 0.7, 0.35), 1.3)
    for j, xs in enumerate((-0.15, -0.05, 0.05, 0.15)):
        s = np.linspace(0, 1, 60)
        amp = 0.035 * beat * np.sin(np.pi * s) * math.sin(TAU * 30 * u + j)
        pts = np.stack([xs * (1 - 0.4 * s) + amp, 1.75 + 4.1 * s, 0.42 - 0.18 * s], 1)
        P, c, _, _ = curve_text(pts, 0.05, offset=900 + j * 60)
        cv.glyphs(tf(P), 0.05, c, WHITE, 1.7)
    bow = 0.8 * math.sin(TAU * u / 1.25)
    for off, gh, rgb in ((0.0, 0.06, (0.95, 0.9, 0.8)), (0.12, 0.07, (0.75, 0.45, 0.25))):
        pts = np.array([(-2.6 + bow, 1.45 + off, 0.5), (2.6 + bow, 1.05 + off, 0.5)])
        P, c, _, _ = curve_text(pts, gh, offset=1000 + int(off * 100))
        cv.glyphs(tf(P), gh, c, rgb, 1.2)
    notes = ids("♪♫")
    for j in range(8):
        age = (u * 1.6 + j / 8) % 1.0
        sx = -0.42 if j % 2 else 0.42
        p = tf([(sx + 0.6 * age * (1 if sx > 0 else -1), 1.9 + 2.2 * age, 0.6 + age)])
        cv.glyphs(p, 0.4, notes[j % 2], GOLD, 1.6 * (1 - age))


def scene_eq(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.02, 0.01, 0.04), (0.0, 0.0, 0.0))
    cv.exposure, cv.bloom = 1.4, 0.85
    cv.camera((0.0, 0.0, 11.0), (0.0, 0.0, 0.0), 44.0, roll=0.2 * u)
    beat = math.exp(-(u % 0.5) / 0.12)
    nb, r0, gh = 56, 2.4, 0.16
    for k in range(nb):
        a = k / nb * TAU
        L = 0.4 + 2.6 * beat * (0.35 + 0.65 * (0.5 + 0.5 * math.sin(k * 0.9 + u * 5)) ** 2)
        n = max(1, int(L / gh))
        r = r0 + np.arange(n) * gh
        P = np.stack([r * math.cos(a), r * math.sin(a), np.zeros(n)], 1)
        c, _ = text_run(n, 2000 + k * 13)
        cv.glyphs(P, gh, c, hsv(k / nb, 0.6, 1.0), np.linspace(1.5, 0.7, n))
    for j in range(3):
        age = (u % 0.5) + j * 0.5
        rr = r0 + 1.0 + 5.0 * age
        Q, c, _, _ = curve_text(circle((0, 0, -0.2), rr, (1, 0, 0), (0, 1, 0), 160), 0.2, offset=j * 400)
        cv.glyphs(Q, 0.2, c, (0.8, 0.7, 1.0), 0.9 * math.exp(-age * 1.8))
    P, c = text_rows(SONG_TITLE, 0.36, (0.0, 0.0, 0.3))
    cv.glyphs(P, 0.36, c, WHITE, 1.3 + 0.6 * beat)


FLOOR_STEP = 0.5


def floor_pos(u):
    i = math.floor(u / FLOOR_STEP)
    frac = (u - i * FLOOR_STEP) / FLOOR_STEP
    return min(9.0, i + ease(min(1.0, frac / 0.7)))


def scene_elevator(cv, u, dur):
    S = shaft_assets()
    cv.bg = gradient(cv.W, cv.H, (0.02, 0.02, 0.03), (0.0, 0.0, 0.0)).copy()
    cv.exposure, cv.bloom = 1.35, 0.8
    cv.occlusion = (0.3, 0.2)
    f = floor_pos(u)
    yc = 4.0 * f + 1.7
    cv.camera((0.0, yc, 2.6), (0.0, yc + 0.15, -3.0), 62.0)
    wall = S.wall
    for origin, au in (((-3, -2, -3), (1, 0, 0)), ((-3, -2, 3), (0, 0, -1)), ((3, -2, -3), (0, 0, 1))):
        P, _ = wall.place(origin, au, (0, 1, 0))
        near = np.abs(P[:, 1] - yc) < 9
        cv.glyphs(P[near], 0.3, wall.ch[near], (0.6, 0.62, 0.7), 0.16, solid=True)
    promises = (zen("若い世代に選ばれる企業になる"), zen("自分達を誇れる組織にする"))
    for fl in range(10):
        y = 4.0 * fl
        if abs(y - yc) > 10:
            continue
        ring = np.array([(-2.98, y, 3), (-2.98, y, -2.98), (2.98, y, -2.98), (2.98, y, 3)], float)
        Q, c, _, _ = curve_text(ring, 0.2, offset=fl * 90)
        cv.glyphs(Q, 0.2, c, GOLD, 1.2)
        P, c = text_rows((zen("%dF" % fl),), 1.3, (0.0, y + 2.0, -2.9))
        here = math.exp(-((f - fl) / 0.5) ** 2)
        cv.glyphs(P, 1.3, c, lerp(GOLD, WHITE, here), 0.9 + 1.2 * here)
        P, c = text_rows((promises[fl % 2],), 0.24, (0.0, y + 0.8, -2.9))
        cv.glyphs(P, 0.24, c, WHITE, 0.8 + 0.6 * here)
    if u > 4.4:
        cv.glow((0.0, 37.7, -3.2), 1.0 + 10 * (u - 4.4), (1.0, 0.9, 0.75), 2.5 * (u - 4.4))


def scene_word(cv, u, dur):
    A = word_assets()
    L = A.L
    cv.bg = gradient(cv.W, cv.H, (0.03, 0.025, 0.03), (0.0, 0.0, 0.0)).copy()
    cv.exposure, cv.bloom = 1.35, 0.85
    a = lerp(-0.55, 0.0, ease(span(u, 0.0, 2.2)))
    cv.camera((19.0 * math.sin(a), 1.2 * math.cos(u * 0.6), 19.0 * math.cos(a)), (0.0, 0.0, 0.0), 42.0)
    tc = cv.t - WORD_CRACK
    n = len(L.P)
    r = rand01(n, 3)
    prog = smooth((u - 0.6 * r) / 0.6)
    start = L.P + rand_dirs(n, 4) * (5 + 8 * r)[:, None]
    lit = np.where(tc >= A.tp, np.exp(-A.d / 0.35), 0.0)
    split = 0.3 * smooth(tc / 0.5) if tc > 0 else 0.0
    sep = np.array([0.0, 1.0, 0.0]) * (A.side * split)[:, None]
    base = start + (L.P - start) * prog[:, None] + sep
    col = lerp(WHITE, GOLD, lit[:, None])
    for z, k in ((0.15, 1.0), (-0.15, 0.35)):
        cv.glyphs(base + np.array([0, 0, z]), 0.12, L.ch, col, (0.85 + 1.6 * lit) * k * np.sqrt(prog))
    sep_e = np.array([0.0, 1.0, 0.0]) * (A.sidee * split)[:, None]
    lit_e = np.where(tc >= A.tpe, np.exp(-A.de / 0.35), 0.0)
    cv.glyphs(L.E + sep_e + np.array([0, 0, 0.2]), 0.11, L.ech, lerp(WHITE, GOLD, lit_e[:, None]),
              1.3 * smooth(span(u, 0.5, 1.2)))
    if tc > 0:
        vis = A.net.t <= tc
        heat = np.exp(-(tc - A.net.t[vis]) * 5)
        Q = np.concatenate([A.net.pts[vis], np.full((vis.sum(), 1), 0.25)], 1)
        cv.glyphs(Q, 0.2, A.net.ch[vis], lerp(GOLD, (1, 1, 1), heat[:, None]), 2.2 + 2.5 * heat)
        cv.glow((0.0, 0.1, -1.0), 2.0 + 4.0 * smooth(tc / 0.8), (1.0, 0.8, 0.5), 0.6 * smooth(tc / 0.4))
    if tc > 0.9:
        S = sky_assets()
        for j, (p0, v, hue, ph) in enumerate(S.flies[:8]):
            age = tc - 0.9 - j * 0.08
            if age <= 0:
                continue
            src = A.net.pts[int(j * 37) % len(A.net.pts)]
            p = np.array([src[0], src[1], 0.3]) + np.array([0.6 * math.sin(ph) * age, 0.8 * age, 3.2 * age])
            draw_butterfly(cv, S, p, nrm(np.array([math.sin(ph) * 0.3, 0.4, 1.0])), cv.t, hue, ph, 0.9)


def scene_end(cv, u, dur):
    cv.bg = gradient(cv.W, cv.H, (0.025, 0.025, 0.035), (0.005, 0.005, 0.01))
    cv.exposure, cv.bloom = 1.35, 0.6
    cv.camera((0.15 * math.sin(u * 0.5), 0.0, 16.0), (0.0, 0.0, 0.0), 40.0)
    fade = 1 - 0.5 * smooth(span(u, 3.15, 3.5))
    gh = 1.0
    draw_typed(cv, cv.t, "end", gh, (0.0, 0.9, 0.0), inten=1.3 * fade)
    tc = cv.t - END_CRACK
    if tc > 0:
        hp, _, _ = headline(gh, (0.0, 0.9, 0.0))
        i = len(HEAD[0])
        net = hairline(tuple(np.round((hp[i, :2] + hp[i + 1, :2]) / 2, 3)))
        vis = net.t <= tc
        Q = np.concatenate([net.pts[vis], np.full((vis.sum(), 1), 0.1)], 1)
        cv.glyphs(Q, 0.12, net.ch[vis], GOLD, 2.2 * fade)
    L = word_layout(4.2, 0.06, 5, 1.4)
    k = smooth(span(cv.t, END_CRACK + 0.2, END_CRACK + 0.8))
    if k > 0:
        cv.glyphs(L.P + np.array([0.0, -2.4, 0.0]), 0.06, L.ch, WHITE, 1.4 * k * fade)
        cv.glyphs(L.E + np.array([0.0, -2.4, 0.05]), 0.06, L.ech, WHITE, 1.6 * k * fade)


@lru_cache(maxsize=2)
def hairline(at):
    return Fracture(at, 31, [math.pi / 2, -math.pi / 2], length=(0.8, 1.3), step=0.05, speed=4.0, fork=0.1,
                    depth=1, wobble=0.35)


SCENE_FUNCS = {"wall": scene_wall, "sky": scene_sky, "clock": scene_clock, "eye": scene_eye,
               "gallery": scene_gallery, "staves": scene_staves, "violin": scene_violin, "eq": scene_eq,
               "elevator": scene_elevator, "word": scene_word, "end": scene_end}


def prepare():
    wall_assets(), sky_assets(), gallery_assets(), violin_assets(), shaft_assets(), word_assets()
    word_layout(4.2, 0.06, 5, 1.4)


# ------------------------------------------------------------------- sound --


def crack_snap(seed):
    rng = np.random.default_rng(seed)
    t = tvec(0.35)
    snap = fft_filter(rng.standard_normal(len(t)), 1800, None) * np.exp(-t * 70)
    snap /= np.abs(snap).max() + 1e-9
    thud = np.sin(TAU * (80 + 30 * rng.random()) * t) * np.exp(-t * 22)
    return snap * 0.8 + thud * 0.7


def glass(seed, dur=1.6, n=40):
    rng = np.random.default_rng(seed)
    out = np.zeros(int(dur * SR))
    for _ in range(n):
        at = rng.exponential(dur / 4)
        if at >= dur - 0.05:
            continue
        s = fm_bell(rng.uniform(2200, 6500), 0.5, rng.uniform(0.5, 2.0), rng.uniform(1.4, 3.7), rng.uniform(6, 14))
        i = int(at * SR)
        m = min(len(s), len(out) - i)
        out[i:i + m] += s[:m] * rng.uniform(0.2, 1.0) * math.exp(-at * 1.5)
    return out / (np.abs(out).max() + 1e-9)


def gull(seed):
    rng = np.random.default_rng(seed)
    t = tvec(0.5)
    f = np.interp(t, [0, 0.1, 0.3, 0.5], [1250, 1650 + 200 * rng.random(), 1000, 850])
    ph = TAU * np.cumsum(f) / SR
    s = (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)) * np.sin(np.pi * t / 0.5) ** 0.6
    return fft_filter(s, 600, 4500)


def tick(high):
    t = tvec(0.06)
    f = 3200 if high else 2100
    return np.sin(TAU * f * t) * np.exp(-t * 300) + np.random.default_rng(int(high)).standard_normal(len(t)) * np.exp(
        -t * 900) * 0.3


def string_lead(f, dur):
    t = tvec(dur + 0.2)
    vib = 1 + 0.006 * np.sin(TAU * 5.5 * t) * np.minimum(1, t / 0.25)
    ph = TAU * f * np.cumsum(vib) / SR
    out = sum(np.sin(k * ph) / k * math.exp(-k / 7) for k in range(1, 12) if f * k < 15000)
    env = np.minimum(1, t / 0.07) * np.where(t > dur, np.exp(-(t - dur) / 0.06), 1.0)
    return out * env


CHORDS = {"Dm": (50, 53, 57, 62), "Bb": (46, 53, 58, 62), "F": (53, 57, 60, 65), "C": (48, 52, 55, 60),
          "Am": (45, 52, 57, 60), "Fmaj9": (41, 53, 57, 60, 64, 67), "Csus": (48, 53, 55, 60),
          "Fadd9": (41, 53, 55, 57, 60)}
ROOTS = {"Dm": 38, "Bb": 34, "F": 41, "C": 36, "Am": 33, "Fmaj9": 29, "Csus": 36, "Fadd9": 29}


def groove(mx, t0, t1, prog, rng, arp="pluck", hats16=False, gain=1.0):
    for k in range(int(round((t1 - t0) / 0.5))):
        tt = t0 + k * 0.5
        mx.kick(tt, 0.5 * gain)
        mx.add(noise_hit(0.08, 70, 7000, None, k), tt + 0.25, 0.09, pan=0.2)
        if k % 2:
            mx.add(clap(k), tt, 0.2 * gain, rev=0.2)
        if hats16:
            mx.add(noise_hit(0.05, 90, 8000, None, k + 500), tt + 0.125, 0.045, pan=-0.3)
            mx.add(noise_hit(0.05, 90, 8000, None, k + 900), tt + 0.375, 0.045, pan=0.3)
    edges = [p[0] for p in prog] + [t1]
    for (c0, name), c1 in zip(prog, edges[1:]):
        notes = CHORDS[name]
        mx.add(pad([mtof(m) for m in notes], c1 - c0, attack=0.15, release=0.5), c0, 0.09, rev=0.35, bus="music")
        tones = sorted(notes) + [n + 12 for n in sorted(notes)]
        k = 0
        while c0 + k * 0.25 < c1 - 1e-6:
            tt = c0 + k * 0.25
            mx.add(bass(mtof(ROOTS[name] + (12 if k % 2 else 0)), 0.24), tt, 0.22 * gain, bus="music")
            for j in range(2):
                note = tones[(0, 2, 4, 6, 5, 3, 1, 4)[(2 * k + j) % 8]] + 12
                ta = tt + j * 0.125
                if arp == "pluck":
                    mx.add(pluck(mtof(note), 0.5), ta, 0.07, pan=0.35 if j else -0.35, rev=0.25, bus="music")
                else:
                    mx.add(fm_bell(mtof(note + 12), 0.4, 1.8, 3.0, 7), ta, 0.05, pan=0.4 if j else -0.4, rev=0.3,
                           bus="music")
            k += 1


MELODY = ((0.0, 69, 0.5), (0.5, 72, 0.25), (0.75, 74, 0.75), (1.5, 77, 0.25), (1.75, 76, 0.5), (2.25, 74, 0.25),
          (2.5, 72, 0.75), (3.25, 70, 0.25), (3.5, 69, 0.5), (4.0, 72, 0.25), (4.25, 77, 0.5), (4.75, 81, 0.5),
          (5.25, 79, 0.75), (6.0, 76, 0.5), (6.5, 74, 0.5))


def compose():
    mx = Mix(F.DURATION)
    rng = np.random.default_rng(3)
    A = wall_assets()
    # the wall: a low hum, keys, then the crack
    mx.add(pad([mtof(m) for m in (26, 38, 45)], 4.0, attack=1.2, release=0.6), 0.0, 0.14, rev=0.3, bus="music")
    for tt in typing_times("head"):
        mx.add(key_click(rng), tt, 0.34, pan=rng.uniform(-0.2, 0.2), rev=0.06)
    for i, s in enumerate(A.net.starts[:16]):
        mx.add(crack_snap(i), CRACK_T0 + s, 0.35 if i < 9 else 0.18, pan=rng.uniform(-0.5, 0.5), rev=0.2)
    mx.add(shaped_noise(1.5, lambda s: 200 * 30 ** (s / 1.5), lambda s: 0.4 + 0 * s, 1), 2.5, 0.2, rev=0.3)
    mx.add(boom(1), SHATTER_T0, 0.55, rev=0.4)
    mx.add(noise_hit(2.5, 2.0, 2500, None, 2), SHATTER_T0, 0.3, rev=0.4)
    mx.add(glass(3), SHATTER_T0, 0.3, pan=-0.3, rev=0.5)
    mx.add(glass(4), SHATTER_T0 + 0.05, 0.3, pan=0.3, rev=0.5)
    mx.add(pad([mtof(m) for m in CHORDS["Fmaj9"]], 2.0, attack=0.5, release=1.0), SHATTER_T0, 0.12, rev=0.6,
           bus="music")
    # the sky
    for t0, name, d in ((5.5, "F", 1.75), (7.25, "C", 1.25), (8.5, "Dm", 1.25), (9.75, "Bb", 1.25)):
        mx.add(pad([mtof(m) for m in CHORDS[name]], d, attack=0.3, release=0.8), t0, 0.11, rev=0.5, bus="music")
    mx.add(shaped_noise(5.5, lambda s: 500 + 250 * np.sin(s * 1.3), lambda s: 0.6 + 0 * s, 5), 5.5, 0.08, rev=0.2)
    for i, tt in enumerate((6.6, 7.9, 9.3, 10.2)):
        mx.add(gull(i), tt, 0.08, pan=(-0.5, 0.4, -0.2, 0.6)[i], rev=0.6)
    for k in range(10):
        mx.add(fm_bell(mtof(int(rng.choice([84, 88, 91, 93, 96]))), 0.6, 1.0, 3.0, 6), 8.5 + k * 0.25, 0.035,
               pan=rng.uniform(-0.6, 0.6), rev=0.5)
    for k in range(5):
        mx.kick(8.5 + k * 0.5, 0.28)
        mx.add(noise_hit(0.06, 80, 6000, None, 60 + k), 8.75 + k * 0.5, 0.06)
    # one point eight seconds
    for k in range(8):
        mx.add(tick(k % 2 == 0), 11.0 + k * 0.25, 0.25, pan=0.1 if k % 2 else -0.1)
    mx.add(pad([mtof(m) for m in CHORDS["Csus"]], 3.4, attack=0.6, release=0.8), 11.0, 0.1, rev=0.5, bus="music")
    mx.add(fm_bell(mtof(84), 1.5, 1.2, 2.0, 2.5), 12.8, 0.12, rev=0.6)
    mx.add(shaped_noise(1.7, lambda s: 300 * 25 ** (s / 1.7), lambda s: 0.4 + 0 * s, 6), 12.8, 0.2, rev=0.3)
    # the gallery
    mx.add(boom(7), 14.5, 0.4, rev=0.3)
    groove(mx, 14.5, 20.5, ((14.5, "F"), (16.0, "Am"), (17.5, "Bb"), (19.0, "C")), rng)
    for i, tt in enumerate(title_times()):
        mx.add(fm_bell(mtof((77, 81, 84, 89)[i % 4]), 0.8, 1.0, 2.0, 4), tt, 0.05, pan=(i % 5 - 2) * 0.2, rev=0.5)
    # the song
    mx.add(noise_hit(2.0, 2.2, 2500, None, 20), 20.5, 0.25, rev=0.3)
    groove(mx, 20.5, 27.5, ((20.5, "Dm"), (22.25, "Bb"), (24.0, "F"), (25.75, "C")), rng, arp="bell", hats16=True)
    for off, note, d in MELODY:
        mx.add(string_lead(mtof(note), d), 20.5 + off, 0.09, pan=0.15, rev=0.45, bus="music")
    mx.add(boom(8), 25.5, 0.4, rev=0.3)
    # the lift
    groove(mx, 27.5, 32.5, ((27.5, "Bb"), (28.75, "C"), (30.0, "Dm"), (31.25, "C")), rng, gain=0.8)
    for fl in range(9):
        tt = 27.5 + fl * FLOOR_STEP + FLOOR_STEP * 0.7
        mx.add(pluck(mtof((72, 74, 77, 79, 81, 84, 86, 89, 91)[fl]), 0.4, 1.4), tt, 0.09, rev=0.4)
    mx.add(fm_bell(mtof(88), 1.2, 1.0, 2.0, 3), 32.0, 0.14, rev=0.5)
    mx.add(fm_bell(mtof(84), 1.4, 1.0, 2.0, 3), 32.18, 0.14, rev=0.5)
    mx.add(shaped_noise(1.0, lambda s: 400 * 20 ** (s / 1.0), lambda s: 0.4 + 0 * s, 9), 31.5, 0.18, rev=0.3)
    # the word
    mx.add(boom(10), 32.5, 0.5, rev=0.4)
    mx.add(organ([mtof(m) for m in CHORDS["F"]] + [mtof(29)], 1.5), 32.5, 0.13, rev=0.55, bus="music")
    mx.add(church_bell(mtof(53), 4.0, 1), 32.5, 0.22, rev=0.6)
    for i in range(3):
        mx.add(crack_snap(40 + i), WORD_CRACK + i * 0.12, 0.4, pan=(-0.4, 0.0, 0.4)[i], rev=0.3)
    mx.add(boom(11), WORD_CRACK, 0.45, rev=0.4)
    mx.add(glass(12), WORD_CRACK + 0.1, 0.25, rev=0.5)
    mx.add(organ([mtof(m) for m in CHORDS["Bb"]] + [mtof(34)], 1.25), WORD_CRACK, 0.13, rev=0.55, bus="music")
    mx.add(organ([mtof(m) for m in CHORDS["C"]] + [mtof(36)], 1.25), WORD_CRACK + 1.25, 0.13, rev=0.55, bus="music")
    for k in range(6):
        mx.add(fm_bell(mtof((81, 84, 88, 91, 93, 96)[k]), 1.0, 1.4, 3.5, 4), 35.0 + k * 0.125, 0.05,
               pan=rng.uniform(-0.6, 0.6), rev=0.5)
    # the last line
    mx.add(pad([mtof(m) for m in CHORDS["Fadd9"]], 3.5, attack=0.4, release=1.0), 36.5, 0.12, rev=0.6, bus="music")
    for tt in typing_times("end"):
        mx.add(key_click(rng), tt, 0.32, pan=rng.uniform(-0.2, 0.2), rev=0.05)
    mx.add(crack_snap(60), END_CRACK, 0.3, rev=0.4)
    mx.add(glass(13, 1.2, 12), END_CRACK + 0.05, 0.12, rev=0.6)
    mx.add(church_bell(mtof(41), 3.0, 2), END_CRACK + 0.25, 0.2, rev=0.7)
    return mx.master()


# -------------------------------------------------------------------- main --

F.SCENES = SCENES
F.SCENE_FUNCS = SCENE_FUNCS
F.BEAT_CUTS = (14.5, 20.5, 23.0, 25.5, 27.5)
F.compose = compose
F.prepare = prepare


def main(argv=None):
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--logo", help="an image whose shape replaces the word crack in the last scenes")
    args, rest = ap.parse_known_args(argv)
    if args.logo and not os.path.isfile(args.logo):
        ap.error("--logo: no such file: %s" % args.logo)
    LOGO["path"] = args.logo
    F.main(rest, default_out=os.path.join(HERE, "out", "crack.mp4"),
           description="Render the film drawn with crack Inc.'s own words. Also takes --logo IMAGE.")


if __name__ == "__main__":
    main()
