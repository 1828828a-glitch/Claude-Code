"""美術館の公式 API から、画家名で公開ドメインの作品を探す。

所蔵先ごとに iter_<名前>(artist, kind, budget) があり、Artwork を順に返す。
公開ドメインか CC0 だと所蔵先が示しているものだけを返し、示していないものは捨てる。
画家名が本当に合っているか、工房作や追随者の作でないかは find() でまとめて確かめる。

入れていない所蔵先と、その理由
- Artvee: robots.txt で Anthropic と Claude を名指しで断っている
- Rijksmuseum: 画像を配る iiif.micr.io の robots.txt が ClaudeBot、anthropic-ai、Claude-Web を断っている
- Art Institute of Chicago: 画像サーバーが、名乗りに Claude を含む取得だけを 403 で断る
名乗りを変えてすり抜けることはしない。断るのをやめたと分かったら入れ直す。
"""

from __future__ import annotations

import csv
import http.client
import json
import os
import re
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

# 名乗りは環境変数で差し替えられないようにしてある。断っている所蔵先を、名乗りを変えてすり抜けないため
UA = "pd-paintings-skill/0.1 (Claude Code skill; public domain art research)"
SIZES = ("web", "large", "original")
CACHE = Path(os.environ.get("PD_PAINTINGS_CACHE", Path.home() / ".cache" / "pd-paintings"))
# robots.txt に Crawl-delay がある画像サーバー。1枚ごとにこの秒数を空ける
HOST_DELAY = {"api.nga.gov": 10.0}
_host_locks = {h: threading.Lock() for h in HOST_DELAY}
_host_last = {}

# 種類ごとに、所蔵先の分類名に入っていれば当たりとみなす語
KINDS = {
    "painting": ("painting",),
    "print": ("print", "etching", "engraving", "woodcut", "woodblock", "lithograph",
              "mezzotint", "aquatint", "drypoint"),
    "drawing": ("drawing", "watercolor", "watercolour", "pastel", "sketch"),
    "any": (),
}


@dataclass
class Artwork:
    source: str
    id: str
    title: str
    artist: str
    date: str
    kind: str
    page_url: str
    license: str
    images: dict = field(default_factory=dict)
    credit: str = ""
    # 画家名の照合に使う作者欄。工房作などの但し書きも含めて所蔵先の書き方のまま入れる
    creators: list = field(default_factory=list)

    @property
    def key(self):
        return f"{self.source}:{self.id}"

    def image_urls(self, size):
        """指定の大きさから順に、落とせなかったときに試す小さい方までを並べる"""
        order = list(SIZES[: SIZES.index(size) + 1])[::-1]
        urls = []
        for s in order:
            u = self.images.get(s)
            if u and u not in urls:
                urls.append(u)
        return urls


class SourceError(Exception):
    pass


def _safe(url):
    return url[:110]


def http_get(url, params=None, headers=None, timeout=30, retries=2, raw=False):
    url = urllib.parse.quote(url, safe=":/?&=%#~+,;@!$'()*[]")
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params, doseq=True)
    h = {"User-Agent": UA, "Accept": "application/json"}
    h.update(headers or {})
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
                data = r.read()
                ctype = r.headers.get("Content-Type", "")
            return (data, ctype) if raw else json.loads(data)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                after = e.headers.get("Retry-After", "")
                time.sleep(min(float(after), 30) if after.isdigit() else 3 * (attempt + 1))
                continue
            raise SourceError(f"HTTP {e.code} {_safe(url)}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt < retries:
                time.sleep(2)
                continue
            reason = getattr(e, "reason", None) or type(e).__name__
            raise SourceError(f"{reason} {_safe(url)}") from None
        except json.JSONDecodeError:
            raise SourceError(f"JSON ではない応答 {_safe(url)}") from None
        except (http.client.HTTPException, ValueError, OSError) as e:
            raise SourceError(f"{type(e).__name__} {_safe(url)}") from None


def polite_wait(url):
    """Crawl-delay のあるホストには、前の取得から決まった秒数を空けてから取りに行く"""
    host = urllib.parse.urlsplit(url).hostname or ""
    if host not in HOST_DELAY:
        return None
    lock = _host_locks[host]
    lock.acquire()
    wait = _host_last.get(host, 0) + HOST_DELAY[host] - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    return lock


def polite_done(url, lock):
    if lock:
        _host_last[urllib.parse.urlsplit(url).hostname] = time.monotonic()
        lock.release()


def license_from_url(url):
    if "publicdomain/zero" in url:
        return "CC0 1.0"
    if "publicdomain/mark" in url:
        return "Public Domain Mark 1.0"
    return url


def _first(value, default=""):
    if isinstance(value, list):
        return value[0] if value else default
    return value or default


def _tolerant(fn):
    """1件の記録の形が想定と違っても、その1件を捨てるだけで所蔵先ごとは止めない"""
    def wrapped(*a):
        try:
            return fn(*a)
        except (AttributeError, KeyError, TypeError, ValueError, IndexError):
            return None
    return wrapped


def _rows(fn, rows):
    for r in rows:
        art = _tolerant(fn)(r)
        if art:
            yield art


def _resolve_all(fn, ids, workers=6, chunk=12):
    """作品ごとに詳しい記録を取りに行く所蔵先で、少しずつまとめて並行に取る"""
    fn = _tolerant(fn)
    with ThreadPoolExecutor(workers) as pool:
        for i in range(0, len(ids), chunk):
            for art in pool.map(fn, ids[i : i + chunk]):
                if art:
                    yield art


# ── 画家名の照合 ─────────────────────────────────────

FOLD = str.maketrans({"ø": "o", "Ø": "o", "æ": "ae", "Æ": "ae", "ß": "ss", "ł": "l", "Ł": "l",
                      "đ": "d", "Đ": "d", "œ": "oe", "Œ": "oe"})
# 名前の照合では数えない語。前置詞や、父子を分ける呼び名
NOISE = {"the", "elder", "younger", "de", "van", "von", "der", "den", "del", "della", "di", "da",
         "du", "la", "le", "les", "y", "and", "et", "i", "ii", "iii", "iv", "jr", "sr", "senior",
         "junior", "called", "il"}
# 親子や代替わりで同じ名前を名乗る画家を分ける語。父を1代目、子を2代目と数える
ELDER = {"elder", "sr", "senior"}
YOUNGER = {"younger", "jr", "junior"}
NUMERAL = {"i": 1, "ii": 2, "iii": 3, "iv": 4}
# 本人の作でないことを示す但し書き。英語、デンマーク語、オランダ語
NOT_BY = {"workshop", "studio", "follower", "followers", "circle", "school", "style", "manner",
          "after", "copy", "copyist", "imitator", "pupil", "vaerksted", "skole", "efter",
          "werkplaats", "atelier", "navolger", "kopie", "naar", "kring", "stijl",
          "assistant", "assistants"}


def tokens(text):
    text = unicodedata.normalize("NFKD", str(text).translate(FOLD))
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).lower()
    return re.findall(r"\w+", text)


def _strip_life(text):
    # 「(Dutch, 1606–1669)」のような国籍と生没年の括弧は名前の照合から外す
    return re.sub(r"\([^)]*\d[^)]*\)", " ", str(text))


def _generation(toks):
    """(何代目か, ローマ数字で書いてあったか)。代の印が無ければ (None, False)"""
    nums = [NUMERAL[t] for t in toks if t in NUMERAL]
    if nums:
        return max(nums), True
    if set(toks) & YOUNGER:
        return 2, False
    if set(toks) & ELDER:
        return 1, False
    return None, False


def same_generation(query, creator):
    q, q_numeral = _generation(tokens(query))
    # 括弧の中は「Utagawa Kunisada (Toyokuni III)」のような別名なので、代の判定には使わない
    c, c_numeral = _generation(tokens(re.sub(r"\([^)]*\)", " ", str(creator))))
    if q and c:
        return q == c
    # 広重や豊国のように二代目からだけ数字が付く名前は、数字の無い方を初代とみなす。
    # Elder と Younger は父にも子にも付く呼び名なので、印の無い名前はどちらの代か決められない。片方に印が無ければ残す
    if q is None:
        return not (c_numeral and c >= 2)
    return not (c is None and q_numeral and q >= 2)


def name_matches(query, creator):
    """creator の欄が query の画家本人を指しているか。但し書きは見ない"""
    q = [t for t in tokens(query) if t not in NOISE] or tokens(query)
    c_all = tokens(_strip_life(creator))
    c = [t for t in c_all if t not in NOISE and t not in NOT_BY]
    if not q or not c:
        return False
    # 名前の語が全部そろっているか、所蔵先の表記の方が短くて全部が問い合わせに入っている
    same_name = set(q) <= set(c_all) or set(c) <= set(q)
    return same_name and same_generation(query, creator)


def is_by(query, creator):
    """画家本人の作か。工房作、追随者、模写などの但し書きがあれば外す"""
    return name_matches(query, creator) and not (set(tokens(creator)) & NOT_BY)


def kind_matches(kind, text):
    words = KINDS[kind]
    return not words or any(w in str(text).lower() for w in words)


# ── 1. The Met ───────────────────────────────────────

MET_MEDIUM = {"painting": "Paintings", "print": "Prints", "drawing": "Drawings"}


def iter_met(artist, kind, budget):
    params = {"q": artist, "artistOrCulture": "true", "hasImages": "true", "limit": budget}
    if kind in MET_MEDIUM:
        params["medium"] = MET_MEDIUM[kind]
    d = http_get("https://collectionapi.metmuseum.org/public/collection/v1.1/search", params)

    failed = []

    def resolve(oid):
        try:
            o = http_get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}", retries=1)
        except SourceError as e:
            failed.append(str(e))
            return None
        if not (o.get("isPublicDomain") and (o.get("primaryImage") or o.get("primaryImageSmall"))):
            return None
        # artistPrefix に「Workshop of」などの但し書きが入る
        creator = f"{o.get('artistPrefix', '')} {o.get('artistDisplayName', '')}".strip()
        return Artwork(
            "met", str(oid), o.get("title", ""), creator, o.get("objectDate", ""),
            o.get("classification") or o.get("objectName", ""), o.get("objectURL", ""), "CC0 1.0",
            {"web": o.get("primaryImageSmall", ""), "large": o.get("primaryImage", ""),
             "original": o.get("primaryImage", "")},
            o.get("creditLine", ""), [creator])

    ids = (d.get("objectIDs") or [])[:budget]
    yield from _resolve_all(resolve, ids)
    # 取りこぼしを、公開ドメインの作品が無いことと取り違えないよう、全部落ちたときは SourceError で理由を伝える
    if ids and len(failed) == len(ids):
        raise SourceError(f"作品の記録を1件も取れなかった。{failed[-1]}")


# ── 2. Cleveland Museum of Art ───────────────────────

CMA_TYPE = {"painting": "Painting", "print": "Print", "drawing": "Drawing"}


def iter_cleveland(artist, kind, budget):
    params = {"artists": artist, "cc0": "1", "has_image": "1", "limit": budget}
    if kind in CMA_TYPE:
        params["type"] = CMA_TYPE[kind]
    d = http_get("https://openaccess-api.clevelandart.org/api/artworks/", params)

    def row(r):
        if r.get("share_license_status") != "CC0":
            return None
        imgs = r.get("images") or {}
        web = (imgs.get("web") or {}).get("url", "")
        # full は数百 MB の TIFF になるので、いちばん大きくても印刷用の JPEG で止める
        big = (imgs.get("print") or {}).get("url", "") or web
        if not web and not big:
            return None
        creators = []
        for c in r.get("creators") or []:
            text = f"{c.get('qualifier') or ''} {c.get('description') or ''}".strip()
            # 「and Studio」は前の画家との共作。ほかの所蔵先と同じく1つの作者欄にまとめて照合する
            if creators and (c.get("qualifier") or "").lower().startswith("and"):
                creators[-1] += f" {text}"
            else:
                creators.append(text)
        shown = " / ".join(_strip_life(c).strip() for c in creators) or ""
        return Artwork(
            "cleveland", str(r.get("id")), r.get("title", ""), re.sub(r"\s+", " ", shown),
            r.get("creation_date", ""), r.get("type", ""), r.get("url", ""), "CC0 1.0",
            {"web": web, "large": big, "original": big}, r.get("credit_line", ""), creators)

    yield from _rows(row, d.get("data") or [])


# ── 3. SMK, Statens Museum for Kunst ─────────────────

SMK_NAME = {"painting": "Painting", "drawing": "Drawing"}


def iter_smk(artist, kind, budget):
    filters = "[public_domain:true],[has_image:true]"
    if kind in SMK_NAME:
        filters += f",[object_names:{SMK_NAME[kind]}]"
    d = http_get("https://api.smk.dk/api/v1/art/search/", {
        "keys": artist, "filters": filters, "offset": 0, "rows": min(budget, 2000), "lang": "en",
    })
    def row(r):
        if not r.get("public_domain"):
            return None
        iiif = r.get("image_iiif_id", "")
        thumb = r.get("image_thumbnail", "")
        if not (iiif or thumb):
            return None
        creators = []
        for i, p in enumerate(p for p in r.get("production") or [] if p.get("creator")):
            role = " ".join(dict.fromkeys(filter(None, (p.get("creator_qualifier"), p.get("creator_role")))))
            # 2人目からの役割つきの名前は、模写の元や以前の帰属先。作者としては数えない
            if i and role:
                continue
            creators.append(f"{role} {p['creator']}".strip())
        names = [str(n.get("name", "")) for n in r.get("object_names") or []]
        names += [str(t) for t in r.get("techniques") or []]
        date = _first(r.get("production_date"), {}).get("period", "")
        title = _first(r.get("titles"), {}).get("title", "")
        number = r.get("object_number", "")
        return Artwork(
            "smk", number or str(r.get("id", "")), title, " / ".join(creators), date,
            ", ".join(names), r.get("frontend_url") or f"https://open.smk.dk/artwork/image/{number}",
            license_from_url(r.get("rights", "")) or "Public Domain",
            {"web": f"{iiif}/full/!1000,1000/0/default.jpg" if iiif else thumb,
             "large": f"{iiif}/full/!2500,2500/0/default.jpg" if iiif else thumb,
             "original": f"{iiif}/full/max/0/default.jpg" if iiif else thumb},
            "", creators)

    yield from _rows(row, d.get("items") or [])


# ── 4. National Gallery of Art, Washington ───────────

NGA_DATA = "https://raw.githubusercontent.com/NationalGalleryOfArt/opendata/main/data"
NGA_FILES = {"objects": "objects.csv", "images": "published_images.csv"}
# match-cut が先に取り込んでいれば、画像の一覧はそれを使う
NGA_SHARED = {"images": Path(os.environ.get("MATCHCUT_CACHE", Path.home() / ".cache" / "match-cut"))
              / "nga_published_images.csv"}


def _nga_path(name, fresh=30 * 86400):
    own = CACHE / f"nga_{NGA_FILES[name]}"
    for path in (own, NGA_SHARED.get(name)):
        if path and path.exists() and time.time() - path.stat().st_mtime < fresh:
            return path
    return None


def nga_ready():
    return all(_nga_path(n) for n in NGA_FILES)


def _nga_fetch(name):
    path = _nga_path(name)
    if path:
        return path
    path = CACHE / f"nga_{NGA_FILES[name]}"
    print(f"  nga: 公開データ {NGA_FILES[name]} を取り込む。合わせて約175MB、初回だけ",
          file=sys.stderr, flush=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    req = urllib.request.Request(f"{NGA_DATA}/{NGA_FILES[name]}", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
    except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException, OSError) as e:
        tmp.unlink(missing_ok=True)
        raise SourceError(f"NGA の公開データを取れなかった。{type(e).__name__}") from None
    tmp.replace(path)
    return path


def _nga_images():
    csv.field_size_limit(1 << 24)
    out = {}
    with open(_nga_fetch("images"), newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("openaccess") == "1" and row.get("viewtype") == "primary" and row.get("iiifurl"):
                out.setdefault(row.get("depictstmsobjectid", ""), row["iiifurl"])
    return out


def iter_nga(artist, kind, budget):
    images = _nga_images()
    with open(_nga_fetch("objects"), newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            oid = row.get("objectid", "")
            iiif = images.get(oid)
            creator = row.get("attribution") or ""
            # 15万件を全部 Artwork にすると遅いので、名前の合うものだけ組み立てる
            if not iiif or not name_matches(artist, creator):
                continue
            yield Artwork(
                "nga", oid, row.get("title", ""), creator, row.get("displaydate", ""),
                row.get("classification", ""),
                f"https://www.nga.gov/collection/art-object-page.{oid}.html", "CC0 1.0",
                {"web": f"{iiif}/full/!1000,1000/0/default.jpg",
                 "large": f"{iiif}/full/!2500,2500/0/default.jpg",
                 "original": f"{iiif}/full/max/0/default.jpg"},
                row.get("creditline", ""), [creator])


# 名前 -> (所蔵先の表示名, 日本語の短い名前, 探す関数)
SOURCES = {
    "met": ("The Metropolitan Museum of Art", "メトロポリタン", iter_met),
    "cleveland": ("Cleveland Museum of Art", "クリーブランド", iter_cleveland),
    "smk": ("SMK - Statens Museum for Kunst", "デンマーク", iter_smk),
    "nga": ("National Gallery of Art, Washington", "ワシントン", iter_nga),
}


def default_sources():
    """NGA は初回に約175MBを落とすので、取り込み済みのときだけ既定に入れる"""
    return [n for n in SOURCES if n != "nga" or nga_ready()]


def search_source(name, artist, kind="painting", per_source=20, include_workshop=False):
    """1つの所蔵先で、画家本人の作で、種類の合うものを per_source 件まで集める"""
    fn = SOURCES[name][2]
    # 画家名で引いても別人や工房作が混じるので、多めに見て絞る
    budget = max(per_source * 4, 40)
    out, seen = [], set()
    check = name_matches if include_workshop else is_by
    for art in fn(artist, kind, budget):
        if art.key in seen:
            continue
        seen.add(art.key)
        if kind != "any" and not kind_matches(kind, art.kind):
            continue
        if not any(check(artist, c) for c in art.creators or [art.artist]):
            continue
        out.append(art)
        if len(out) >= per_source:
            break
    return out


def find(artist, kind="painting", per_source=20, sources=None, include_workshop=False):
    """所蔵先を並行に回す。(所蔵先ごとの結果, 所蔵先ごとのつまずき) を返す"""
    names = sources or default_sources()
    results, errors = {}, {}

    def run(name):
        try:
            return name, search_source(name, artist, kind, per_source, include_workshop), None
        except SourceError as e:
            return name, [], str(e)
        except Exception as e:  # 所蔵先の応答の形が変わったときも、ほかの所蔵先は続ける
            return name, [], f"{type(e).__name__}: {e}"

    with ThreadPoolExecutor(len(names)) as pool:
        for name, arts, err in pool.map(run, names):
            results[name] = arts
            if err:
                errors[name] = err
    return results, errors
