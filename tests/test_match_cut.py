"""マッチカット動画のスキル（plugins/match-cut）のテストのうち、OpenCV が要らないもの

ネットには出ない。所蔵先ごとの公開ドメインの見分けは、API の応答を差し替えて確かめる。
形の検出と書き出しは test_match_cut_render.py にある。
"""

import json
import sys
import urllib.error
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "match-cut"
SKILL = PLUGIN / "skills" / "match-cut"
sys.path.insert(0, str(SKILL / "scripts"))

import matchcut  # noqa: E402
import sources  # noqa: E402


# ── 配る形が崩れていないか ───────────────────────────

def test_plugin_manifest_and_skill_link():
    manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    entry = next(p for p in market["plugins"] if p["name"] == manifest["name"] == "match-cut")
    assert entry["source"] == "./plugins/match-cut"
    assert entry["version"] == manifest["version"]
    head = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
    assert "name: match-cut" in head and "description:" in head
    link = ROOT / ".claude" / "skills" / "match-cut"
    assert link.is_symlink() and link.resolve() == SKILL.resolve()


def test_nine_sources_are_registered():
    # Rijksmuseum は画像サーバーの robots.txt が Anthropic のエージェントを断っているので入れない
    assert len(sources.SOURCES) == 9
    assert "rijksmuseum" not in sources.SOURCES
    assert all(callable(fn) for _, fn in sources.SOURCES.values())


# ── 公開ドメインでないものを拾わない ─────────────────

@pytest.fixture
def fake_http(monkeypatch):
    routes = {}

    def http_get(url, params=None, headers=None, **kw):
        for key, value in routes.items():
            if key in url:
                return value(url, params) if callable(value) else value
        raise sources.SourceError(f"想定外の URL {url}")

    monkeypatch.setattr(sources, "http_get", http_get)
    return routes


def test_met_keeps_only_public_domain(fake_http):
    fake_http["v1.1/search"] = {"objectIDs": [1, 2]}
    fake_http["objects/1"] = {"isPublicDomain": True, "primaryImageSmall": "https://img/1.jpg", "title": "Coin",
                              "objectURL": "https://met/1"}
    fake_http["objects/2"] = {"isPublicDomain": False, "primaryImageSmall": "https://img/2.jpg", "title": "Clock"}
    got = sources.met("coin", 5)
    assert [c.id for c in got] == ["1"]
    assert got[0].image_url == "https://img/1.jpg"


def test_wikimedia_checks_license_and_asks_for_pd_only(fake_http):
    asked = {}

    def answer(url, params):
        asked.update(params)
        return {"query": {"pages": {
            "1": {"pageid": 1, "index": 1, "title": "File:Moon.jpg",
                  "imageinfo": [{"thumburl": "https://u/moon.jpg", "descriptionurl": "https://c/moon",
                                 "extmetadata": {"LicenseShortName": {"value": "Public domain"}}}]},
            "2": {"pageid": 2, "index": 2, "title": "File:Wheel.jpg",
                  "imageinfo": [{"thumburl": "https://u/wheel.jpg",
                                 "extmetadata": {"LicenseShortName": {"value": "CC BY-SA 4.0"}}}]},
        }}}

    fake_http["commons.wikimedia.org"] = answer
    got = sources.wikimedia("moon", 5)
    assert [c.title for c in got] == ["Moon"]
    assert "haswbstatement:P6216=Q19652" in asked["gsrsearch"]


def test_loc_needs_no_known_restrictions(fake_http):
    fake_http["loc.gov/photos"] = {"results": [
        {"id": "http://www.loc.gov/item/1/", "title": "Wheel",
         "image_url": ["https://tile/a.jpg#h=150&w=100", "https://tile/b.jpg#h=1024&w=800"],
         "item": {"rights_advisory": "No known restrictions on publication."}},
        {"id": "http://www.loc.gov/item/2/", "title": "Clock", "image_url": ["https://tile/c.jpg"],
         "item": {"rights_advisory": "Rights status not evaluated."}},
    ]}
    got = sources.loc("wheel", 5)
    assert len(got) == 1
    assert got[0].image_url == "https://tile/b.jpg"  # いちばん大きい版を、# 以降を落として使う
    assert got[0].page_url.startswith("https://")


def test_europeana_requires_publicdomain_rights(fake_http):
    fake_http["api.europeana.eu"] = {"items": [
        {"id": "/1/a", "title": ["Clock"], "rights": ["http://creativecommons.org/publicdomain/zero/1.0/"],
         "edmIsShownBy": ["http://x/a.jpg"], "edmPreview": ["https://thumb/a"]},
        {"id": "/1/b", "title": ["Bell"], "rights": ["http://creativecommons.org/licenses/by/4.0/"],
         "edmIsShownBy": ["http://x/b.jpg"]},
    ]}
    got = sources.europeana("clock", 5)
    assert [c.title for c in got] == ["Clock"]
    assert got[0].license == "CC0 1.0"
    assert got[0].fallback_url == "https://thumb/a"


def test_nypl_without_token_is_skipped(monkeypatch):
    monkeypatch.delenv("NYPL_API_TOKEN", raising=False)
    with pytest.raises(sources.SourceError):
        sources.nypl("clock", 3)


# ── 鍵を画面に出さない ───────────────────────────────

def test_error_message_hides_key_in_url(monkeypatch):
    def refuse(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, None)

    monkeypatch.setenv("EUROPEANA_API_KEY", "DUMMYKEY9")
    monkeypatch.setattr(sources.urllib.request, "urlopen", refuse)
    with pytest.raises(sources.SourceError) as err:
        sources.europeana("clock", 3)
    assert "DUMMYKEY9" not in str(err.value)
    assert "wskey=***" in str(err.value)


# ── 検索語を偏りなく使う ─────────────────────────────

def test_search_uses_every_query_and_groups_by_query(tmp_path, monkeypatch):
    def fake_source(name):
        def search(query, limit):
            return [sources.Candidate(name, f"{query}-{i}", f"{query} {i}", "https://page", f"https://{name}/{query}/{i}",
                                      "CC0 1.0") for i in range(limit)]
        return search

    monkeypatch.setattr(sources, "SOURCES", {"a": ("A", fake_source("a")), "b": ("B", fake_source("b"))})
    monkeypatch.setattr(matchcut, "download", lambda c, raw, num: {**c.__dict__, "file": f"{num:03d}.jpg"})
    args = SimpleNamespace(out=str(tmp_path), shape="circle", queries="wheel,clock,coin,moon", sources=None,
                           per_query=4, max_images=8)
    manifest = matchcut.cmd_search(args)
    got = [it["query"] for it in manifest["items"]]
    # 上限8枚でも、最初の検索語だけで埋まらず、4つの検索語がそろって入る。並びは検索語の順
    assert got == ["wheel", "wheel", "clock", "clock", "coin", "coin", "moon", "moon"]
    assert {it["source"] for it in manifest["items"]} == {"a", "b"}
