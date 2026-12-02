"""公開ドメインの画像を10のライブラリから探す。

どのソースも search(query, limit) で Candidate の並びを返す。
公開ドメインかどうかはソースごとに確かめ、確かめられないものは返さない。
鍵が要るソースは環境変数から読む。無ければ SourceError で飛ばす。
"""

from __future__ import annotations

import csv
import functools
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

UA = os.environ.get(
    "MATCHCUT_USER_AGENT",
    "match-cut-skill/0.1 (Claude Code skill; public domain image research)",
)
CACHE = Path(os.environ.get("MATCHCUT_CACHE", Path.home() / ".cache" / "match-cut"))
LD = {"Accept": "application/ld+json"}


@dataclass
class Candidate:
    source: str
    id: str
    title: str
    page_url: str
    image_url: str
    license: str
    fallback_url: str = ""
    query: str = ""


class SourceError(Exception):
    pass


SECRET_PARAM = re.compile(r"((?:wskey|api_key|apikey|key|token)=)[^&#\s]+", re.I)


def _safe(url):
    """エラー文に載せる URL。鍵の値は伏せる"""
    return SECRET_PARAM.sub(r"\1***", url)[:110]


def http_get(url, params=None, headers=None, timeout=30, retries=2, raw=False):
    # 所蔵先の返す URL に空白などがそのまま入っていることがあるので、ここで直す
    url = urllib.parse.quote(url, safe=":/?&=%#~+,;@!$'()*[]")
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params, doseq=True)
    h = {"User-Agent": UA, "Accept": "application/json"}
    h.update(headers or {})
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
                data = r.read()
            return data if raw else json.loads(data)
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
            reason = SECRET_PARAM.sub(r"\1***", str(getattr(e, "reason", None) or type(e).__name__))
            raise SourceError(f"{reason} {_safe(url)}") from None
        except json.JSONDecodeError:
            raise SourceError(f"JSON ではない応答 {_safe(url)}") from None
        except (http.client.HTTPException, ValueError, OSError) as e:
            raise SourceError(f"{type(e).__name__} {_safe(url)}") from None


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


# ── 1. Wikimedia Commons ─────────────────────────────

PD_SHORT = re.compile(r"public domain|^pd\b|^pd-|cc0|cc-zero|no restrictions", re.I)


def wikimedia(query, limit):
    d = http_get("https://commons.wikimedia.org/w/api.php", {
        "action": "query", "format": "json", "generator": "search",
        # 著作権の状態が公開ドメイン（P6216=Q19652）か、ライセンスが CC0（P275=Q6938433）のものだけ
        "gsrsearch": f"{query} filetype:bitmap haswbstatement:P6216=Q19652|P275=Q6938433",
        "gsrnamespace": 6, "gsrlimit": min(limit * 3, 50),
        "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1600,
        "iiextmetadatafilter": "LicenseShortName",
    })
    pages = sorted((d.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    out = []
    for p in pages:
        ii = _first(p.get("imageinfo"), {})
        lic = ((ii.get("extmetadata") or {}).get("LicenseShortName") or {}).get("value", "")
        url = ii.get("thumburl") or ii.get("url")
        if not (url and PD_SHORT.search(lic.strip())):
            continue
        title = re.sub(r"^File:|\.\w+$", "", p.get("title", ""))
        out.append(Candidate("wikimedia", str(p.get("pageid")), title, ii.get("descriptionurl", ""), url, lic))
        if len(out) >= limit:
            break
    return out


# ── 2. Europeana ─────────────────────────────────────

def europeana(query, limit):
    d = http_get("https://api.europeana.eu/record/v2/search.json", {
        "wskey": os.environ.get("EUROPEANA_API_KEY") or "api2demo",
        "query": query, "qf": ["TYPE:IMAGE", "RIGHTS:*publicdomain*"],
        "media": "true", "rows": limit * 2,
    })
    out = []
    for it in d.get("items", []):
        rights = _first(it.get("rights"))
        full, preview = _first(it.get("edmIsShownBy")), _first(it.get("edmPreview"))
        if "publicdomain" not in rights or not (full or preview):
            continue
        out.append(Candidate(
            "europeana", it["id"], _first(it.get("title")), f"https://www.europeana.eu/item{it['id']}",
            full or preview, license_from_url(rights), fallback_url=preview if full else "",
        ))
        if len(out) >= limit:
            break
    return out


# ── 3. Internet Archive ──────────────────────────────

def archive(query, limit):
    d = http_get("https://archive.org/advancedsearch.php", {
        "q": f"({query}) AND mediatype:image AND licenseurl:*publicdomain*",
        "fl[]": ["identifier", "title", "licenseurl"], "rows": limit * 2, "output": "json",
    })

    def resolve(doc):
        ident = doc["identifier"]
        try:
            meta = http_get(f"https://archive.org/metadata/{urllib.parse.quote(ident)}", retries=1)
        except SourceError:
            return None
        files = [f for f in meta.get("files", [])
                 if f.get("source") == "original" and re.search(r"\.(jpe?g|png)$", f.get("name", ""), re.I)
                 and int(f.get("size") or 0) < 25_000_000]
        if not files:
            return None
        best = max(files, key=lambda f: int(f.get("size") or 0))
        url = f"https://archive.org/download/{urllib.parse.quote(ident)}/{urllib.parse.quote(best['name'])}"
        return Candidate("archive", ident, _first(doc.get("title")), f"https://archive.org/details/{ident}",
                         url, license_from_url(doc.get("licenseurl", "")))

    docs = (d.get("response") or {}).get("docs", [])
    with ThreadPoolExecutor(4) as pool:
        return [c for c in pool.map(resolve, docs) if c][:limit]


# ── 4. Library of Congress ───────────────────────────

LOC_FREE = re.compile(r"no known restrictions|public domain", re.I)


def loc(query, limit):
    # loc.gov は問い合わせの回数制限がきつい。429 が続いたら待たずに諦める
    d = http_get("https://www.loc.gov/photos/", {
        "q": query, "fo": "json", "c": max(limit * 3, 20), "fa": "online-format:image",
    }, retries=1)
    out = []
    for r in d.get("results", []):
        item = r.get("item") or {}
        rights = json.dumps([item.get("rights_advisory"), item.get("rights_information")])
        urls = [u for u in r.get("image_url") or [] if u]
        if not (urls and LOC_FREE.search(rights)):
            continue

        def width(u):
            m = re.search(r"#h=\d+&w=(\d+)", u)
            return int(m.group(1)) if m else 0

        url = max(urls, key=width).split("#")[0]
        out.append(Candidate("loc", r.get("id", ""), _first(r.get("title")),
                             r.get("id", "").replace("http://", "https://"), url, "No known restrictions (LoC)"))
        if len(out) >= limit:
            break
    return out


# ── 5. Smithsonian Open Access ───────────────────────

def smithsonian(query, limit):
    key = os.environ.get("SMITHSONIAN_API_KEY") or "DEMO_KEY"
    d = http_get("https://api.si.edu/openaccess/api/v1.0/search",
                 {"q": f'{query} AND online_media_type:"Images"', "rows": limit * 3},
                 headers={"X-Api-Key": key})
    out = []
    for row in (d.get("response") or {}).get("rows", []):
        dnr = (row.get("content") or {}).get("descriptiveNonRepeating") or {}
        media = (dnr.get("online_media") or {}).get("media") or []
        m = next((m for m in media if m.get("type") == "Images"
                  and (m.get("usage") or {}).get("access") == "CC0" and m.get("content")), None)
        if not m:
            continue
        url = m["content"]
        if "ids.si.edu" in url and "max=" not in url:
            url += "&max=1600"
        out.append(Candidate("smithsonian", row.get("id", ""), row.get("title", ""),
                             dnr.get("record_link", ""), url, "CC0 1.0"))
        if len(out) >= limit:
            break
    return out


# ── 6. Rijksmuseum ───────────────────────────────────

def _rijks_name(obj):
    names = [n for n in obj.get("identified_by", []) if n.get("type") == "Name" and n.get("content")]
    english = [n for n in names if "300388277" in json.dumps(n.get("language", []))]
    return (english or names or [{}])[0].get("content", "")


def _rijks_number(obj):
    for n in obj.get("identified_by", []):
        if n.get("type") == "Identifier" and "object number" in json.dumps(n.get("classified_as", [])):
            return n.get("content", "")
    return ""


def rijksmuseum(query, limit):
    d = http_get("https://data.rijksmuseum.nl/search/collection",
                 {"description": query, "imageAvailable": "true"}, headers=LD)
    ids = [x["id"] for x in d.get("orderedItems", [])][: limit * 2]

    def resolve(oid):
        try:
            obj = http_get(oid, headers=LD, retries=1)
            vis = http_get(_first(obj.get("shows"), {})["id"], headers=LD, retries=1)
            if not re.search(r"publicdomain|Public Domain", json.dumps(vis.get("subject_to") or [])):
                return None
            dobj = http_get(_first(vis.get("digitally_shown_by"), {})["id"], headers=LD, retries=1)
            url = _first(dobj.get("access_point"), {})["id"]
        except (SourceError, KeyError, TypeError):
            return None
        number = _rijks_number(obj)
        page = f"https://www.rijksmuseum.nl/en/collection/{number}" if number else oid
        return Candidate("rijksmuseum", oid.rsplit("/", 1)[-1], _rijks_name(obj), page,
                         url.replace("/full/max/", "/full/1600,/"), "Public Domain Mark 1.0")

    with ThreadPoolExecutor(4) as pool:
        return [c for c in pool.map(resolve, ids) if c][:limit]


# ── 7. The Met ───────────────────────────────────────

def met(query, limit):
    d = http_get("https://collectionapi.metmuseum.org/public/collection/v1.1/search",
                 {"q": query, "hasImages": "true", "limit": limit * 3})

    def resolve(oid):
        try:
            o = http_get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}", retries=1)
        except SourceError:
            return None
        img = o.get("primaryImageSmall") or o.get("primaryImage")
        if not (o.get("isPublicDomain") and img):
            return None
        return Candidate("met", str(oid), o.get("title", ""), o.get("objectURL", ""), img, "CC0 1.0 (Met Open Access)")

    with ThreadPoolExecutor(4) as pool:
        return [c for c in pool.map(resolve, (d.get("objectIDs") or [])[: limit * 3]) if c][:limit]


# ── 8. New York Public Library ───────────────────────

def nypl(query, limit):
    token = os.environ.get("NYPL_API_TOKEN")
    if not token:
        raise SourceError("NYPL_API_TOKEN が無いので飛ばす")
    d = http_get("https://api.repo.nypl.org/api/v2/items/search",
                 {"q": query, "publicDomainOnly": "true", "per_page": limit * 2},
                 headers={"Authorization": f'Token token="{token}"'})
    res = ((d.get("nyplAPI") or {}).get("response") or {}).get("result") or []
    out = []
    for r in res if isinstance(res, list) else [res]:
        if not r.get("imageID"):
            continue
        title = r.get("title")
        title = title.get("$", "") if isinstance(title, dict) else str(title or "")
        page = r.get("itemLink") or f"https://digitalcollections.nypl.org/items/{r.get('uuid', '')}"
        out.append(Candidate("nypl", str(r["imageID"]), title, page,
                             f"https://images.nypl.org/index.php?id={r['imageID']}&t=w", "Public Domain (NYPL)"))
        if len(out) >= limit:
            break
    return out


# ── 9. NASA Image and Video Library ──────────────────

def nasa(query, limit):
    d = http_get("https://images-api.nasa.gov/search",
                 {"q": query, "media_type": "image", "page_size": max(limit * 2, 10)})
    items = []
    for it in (d.get("collection") or {}).get("items", []):
        meta = _first(it.get("data"), {})
        text = " ".join(str(meta.get(k, "")) for k in ("description", "secondary_creator", "photographer"))
        if it.get("href") and not re.search(r"©|copyright", text, re.I):
            items.append((it["href"], meta))

    def resolve(pair):
        # 検索結果の links には小さい版しか無いことがあるので、素材の一覧から大きい版を選ぶ
        href, meta = pair
        try:
            assets = [u.replace("http://", "https://") for u in http_get(href, retries=1)]
        except SourceError:
            return None
        url = next((u for size in ("~large.", "~medium.", "~orig.", "~small.")
                    for u in assets if size in u and re.search(r"\.(jpe?g|png)$", u, re.I)), None)
        if not url:
            return None
        nid = meta.get("nasa_id", "")
        return Candidate("nasa", nid, meta.get("title", ""),
                         f"https://images.nasa.gov/details/{urllib.parse.quote(nid)}", url,
                         "NASA media (not copyrighted in the US)")

    with ThreadPoolExecutor(4) as pool:
        return [c for c in pool.map(resolve, items[: limit * 2]) if c][:limit]


# ── 10. National Gallery of Art ──────────────────────

NGA_CSV = "https://raw.githubusercontent.com/NationalGalleryOfArt/opendata/main/data/published_images.csv"


@functools.lru_cache(maxsize=1)
def _nga_rows():
    path = CACHE / "nga_published_images.csv"
    if not path.exists() or time.time() - path.stat().st_mtime > 30 * 86400:
        print("  nga: 公開データ（約90MB）を初回だけ取り込みます", file=sys.stderr)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        req = urllib.request.Request(NGA_CSV, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
                while chunk := r.read(1 << 20):
                    f.write(chunk)
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as e:
            tmp.unlink(missing_ok=True)
            raise SourceError(f"NGA の公開データを取れない: {type(e).__name__}") from None
        tmp.replace(path)
    csv.field_size_limit(1 << 24)
    with open(path, newline="", encoding="utf-8") as f:
        return tuple(
            (row["iiifurl"], row["depictstmsobjectid"], row.get("assistivetext") or "")
            for row in csv.DictReader(f)
            if row.get("openaccess") == "1" and row.get("viewtype") == "primary" and row.get("iiifurl")
        )


def nga(query, limit):
    words = [re.escape(w) for w in query.lower().split()]
    pat = re.compile(r"\b" + r"\W+".join(words) + r"(e?s)?\b", re.I)
    out = []
    for iiif, objectid, text in _nga_rows():
        if not pat.search(text):
            continue
        title = re.sub(r"^The image (shows|depicts) ", "", text.split(". ")[0])[:90]
        out.append(Candidate("nga", objectid, title,
                             f"https://www.nga.gov/collection/art-object-page.{objectid}.html",
                             f"{iiif}/full/!1600,1600/0/default.jpg", "CC0 1.0 (NGA Open Access)"))
        if len(out) >= limit:
            break
    return out


SOURCES = {
    "wikimedia": ("Wikimedia Commons", wikimedia),
    "europeana": ("Europeana", europeana),
    "archive": ("Internet Archive", archive),
    "loc": ("Library of Congress", loc),
    "smithsonian": ("Smithsonian Open Access", smithsonian),
    "rijksmuseum": ("Rijksmuseum", rijksmuseum),
    "met": ("The Metropolitan Museum of Art", met),
    "nypl": ("New York Public Library", nypl),
    "nasa": ("NASA Image and Video Library", nasa),
    "nga": ("National Gallery of Art", nga),
}
