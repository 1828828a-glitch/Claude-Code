"""画家名で公開ドメインの絵を保存するスキル（plugins/pd-paintings）のテスト

ネットには出ない。所蔵先の API の応答は差し替え、画像は先頭の数バイトだけの偽物を使う。
"""

import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "pd-paintings"
SKILL = PLUGIN / "skills" / "pd-paintings"
sys.path.insert(0, str(SKILL / "scripts"))

import artsave  # noqa: E402
import museums  # noqa: E402

JPEG = b"\xff\xd8\xff\xe0" + b"0" * 64


# ── 配る形が崩れていないか ───────────────────────────

def test_plugin_manifest_and_skill_link():
    manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    entry = next(p for p in market["plugins"] if p["name"] == manifest["name"] == "pd-paintings")
    assert entry["source"] == "./plugins/pd-paintings"
    assert entry["version"] == manifest["version"]
    head = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
    assert "name: pd-paintings" in head and "description:" in head
    link = ROOT / ".claude" / "skills" / "pd-paintings"
    assert link.is_symlink() and link.resolve() == SKILL.resolve()


def test_sources_leave_out_museums_that_refuse_claude():
    # Rijksmuseum の画像サーバーとシカゴ美術館の画像サーバーは Claude からの取得を断っている。
    # 断り方が変わったと確かめるまでは入れない
    assert set(museums.SOURCES) == {"met", "cleveland", "smk", "nga"}
    assert not any("artvee" in name for name in museums.SOURCES)


# ── 作者の突き合わせ ─────────────────────────────────

@pytest.mark.parametrize("query, creator, expected", [
    ("Vincent van Gogh", "Vincent van Gogh", True),
    ("Gogh", "Vincent van Gogh", True),
    ("Vincent van Gogh", "Gogh, Vincent van", True),
    ("Vincent van Gogh", "Theo van Gogh", False),
    ("Rembrandt van Rijn", "Rembrandt (Rembrandt van Rijn)", True),
    ("Rembrandt van Rijn", "Rembrandt", True),
    ("Rembrandt van Rijn", "Rembrandt van Rijn (Dutch, 1606–1669)", True),
    ("Rembrandt van Rijn", "Attributed to Rembrandt van Rijn", True),
    ("Rembrandt van Rijn", "Style of Rembrandt (Rembrandt van Rijn)", False),
    ("Rembrandt van Rijn", "studio of Rembrandt van Rijn (Dutch, 1606–1669)", False),
    ("Rembrandt van Rijn", "follower of Rembrandt van Rijn (Dutch, 1606–1669)", False),
    ("Rembrandt van Rijn", "Rembrandt van Rijn (værksted)", False),
    ("Rembrandt van Rijn", "Rembrandts skole", False),
    ("Rembrandt van Rijn", "copy after Rembrandt van Rijn", False),
    ("Vilhelm Hammershøi", "Hammershøi, Vilhelm", True),
    ("Vilhelm Hammershoi", "Hammershøi, Vilhelm", True),
    ("Vilhelm Hammershøi", "Hammershøi, Svend", False),
    ("Hokusai", "Katsushika Hokusai", True),
    ("Katsushika Hokusai", "Katsushika Hokusai 葛飾 北斎", True),
    # 親子と代替わり
    ("Pieter Brueghel the Younger", "Pieter Brueghel the Elder", False),
    ("Pieter Brueghel the Younger", "Pieter Brueghel the Younger", True),
    ("Pieter Brueghel the Younger", "Pieter Brueghel II", True),
    ("Pieter Bruegel the Elder", "Pieter Bruegel the Elder", True),
    ("Lucas Cranach the Elder", "Lucas Cranach the Younger", False),
    ("Hans Holbein the Younger", "Hans Holbein the Elder", False),
    ("Hans Holbein", "Hans Holbein the Younger", True),
    ("Utagawa Hiroshige", "Utagawa Hiroshige II", False),
    ("Utagawa Hiroshige", "Utagawa Hiroshige", True),
    ("Utagawa Hiroshige II", "Utagawa Hiroshige II", True),
    ("Utagawa Hiroshige II", "Utagawa Hiroshige", False),
    ("Rembrandt van Rijn", "Rembrandt van Rijn and Workshop", False),
    ("Rembrandt van Rijn", "Rembrandt van Rijn and Assistants", False),
    ("Utagawa Kunisada", "Utagawa Kunisada (Toyokuni III)", True),
    ("Utagawa Kunisada", "Utagawa Kunisada II", False),
])
def test_is_by(query, creator, expected):
    assert museums.is_by(query, creator) is expected


def test_include_workshop_keeps_qualified_names():
    assert museums.name_matches("Rembrandt van Rijn", "Workshop of Rembrandt van Rijn")
    assert not museums.name_matches("Rembrandt van Rijn", "Rembrandts skole")


def test_kind_matches():
    assert museums.kind_matches("painting", "Paintings")
    assert museums.kind_matches("print", "Woodblock print; ink and color on paper")
    assert not museums.kind_matches("painting", "Drawing")
    assert museums.kind_matches("any", "")


# ── 公開ドメインでないものを拾わない ─────────────────

@pytest.fixture
def fake_http(monkeypatch):
    routes, calls = {}, []

    def http_get(url, params=None, headers=None, raw=False, **kw):
        calls.append(url)
        for key, value in routes.items():
            if key in url:
                value = value(url, params) if callable(value) else value
                if isinstance(value, Exception):
                    raise value
                return (value, "image/jpeg") if raw else value
        raise museums.SourceError(f"想定外の URL {url}")

    monkeypatch.setattr(museums, "http_get", http_get)
    return routes, calls


def met_object(oid, pd=True, prefix="", name="Vincent van Gogh", cls="Paintings"):
    return {
        "objectID": oid, "title": f"Work {oid}", "isPublicDomain": pd,
        "artistPrefix": prefix, "artistDisplayName": name, "objectDate": "1889",
        "classification": cls, "objectURL": f"https://www.metmuseum.org/art/collection/search/{oid}",
        "primaryImage": f"https://images.example/original/{oid}.jpg",
        "primaryImageSmall": f"https://images.example/web/{oid}.jpg", "creditLine": "Gift",
    }


def test_met_keeps_public_domain_works_by_the_artist(fake_http):
    routes, _ = fake_http
    routes["v1.1/search"] = {"objectIDs": [1, 2, 3, 4]}
    routes["/objects/1"] = met_object(1)
    routes["/objects/2"] = met_object(2, pd=False)
    routes["/objects/3"] = met_object(3, prefix="Workshop of")
    routes["/objects/4"] = met_object(4, name="Paul Gauguin")
    results, errors = museums.find("Vincent van Gogh", sources=["met"])
    assert errors == {}
    assert [a.id for a in results["met"]] == ["1"]
    art = results["met"][0]
    assert art.license == "CC0 1.0" and art.page_url.endswith("/1")
    assert art.image_urls("large") == ["https://images.example/original/1.jpg",
                                       "https://images.example/web/1.jpg"]


def test_met_reports_when_no_record_could_be_fetched(fake_http):
    # 取りこぼしを「公開ドメインの作品が無い」の0件と取り違えないように、理由を返す
    routes, _ = fake_http
    routes["v1.1/search"] = {"objectIDs": [1, 2]}
    routes["/objects/"] = museums.SourceError("HTTP 403 https://collectionapi.metmuseum.org/x")
    results, errors = museums.find("Vincent van Gogh", sources=["met"])
    assert results["met"] == [] and "403" in errors["met"]


def test_cleveland_uses_print_jpeg_not_full_tiff(fake_http):
    routes, _ = fake_http
    images = {"web": {"url": "https://cdn.example/a_web.jpg"},
              "print": {"url": "https://cdn.example/a_print.jpg"},
              "full": {"url": "https://cdn.example/a_full.tif"}}
    routes["clevelandart.org"] = {"data": [
        {"id": 1, "title": "A", "share_license_status": "CC0", "type": "Painting", "images": images,
         "creators": [{"description": "Rembrandt van Rijn (Dutch, 1606–1669)"},
                      {"description": "Studio", "qualifier": "and"}]},
        {"id": 2, "title": "B", "share_license_status": "Copyrighted", "type": "Painting", "images": images,
         "creators": [{"description": "Rembrandt van Rijn (Dutch, 1606–1669)"}]},
        {"id": 3, "title": "C", "share_license_status": "CC0", "type": "Painting", "images": images,
         "creators": [{"description": "Rembrandt van Rijn (Dutch, 1606–1669)", "qualifier": "follower of"}]},
    ]}
    # 本人と工房の共作は、ほかの所蔵先の「and Workshop」と同じく既定では外れる
    results, _ = museums.find("Rembrandt van Rijn", sources=["cleveland"])
    assert results["cleveland"] == []
    results, _ = museums.find("Rembrandt van Rijn", sources=["cleveland"], include_workshop=True)
    arts = results["cleveland"]
    assert [a.id for a in arts] == ["1", "3"]
    assert arts[0].artist == "Rembrandt van Rijn and Studio"
    assert not any(u.endswith(".tif") for u in arts[0].images.values())
    assert arts[0].images["original"] == "https://cdn.example/a_print.jpg"


def test_smk_ignores_copy_after_and_former_attributions(fake_http):
    routes, _ = fake_http

    def item(number, production, pd=True):
        return {"object_number": number, "public_domain": pd, "titles": [{"title": number}],
                "image_iiif_id": f"https://iip.example/{number}", "object_names": [{"name": "Painting"}],
                "production": production, "rights": "https://creativecommons.org/publicdomain/zero/1.0/",
                "production_date": [{"period": "1650"}]}

    routes["api.smk.dk"] = {"items": [
        item("KMS1", [{"creator": "Rembrandts skole"},
                      {"creator": "Rembrandt van Rijn", "creator_role": "copy after",
                       "creator_qualifier": "copy after"}]),
        item("KMS2", [{"creator": "Drost, Willem"},
                      {"creator": "Rembrandt van Rijn", "creator_role": "attributed to"}]),
        item("KMS3", [{"creator": "Rembrandt van Rijn"}]),
        item("KMS4", [{"creator": "Rembrandt van Rijn"}], pd=False),
    ]}
    results, _ = museums.find("Rembrandt van Rijn", sources=["smk"])
    arts = results["smk"]
    assert [a.id for a in arts] == ["KMS3"]
    assert arts[0].license == "CC0 1.0"
    assert arts[0].images["large"] == "https://iip.example/KMS3/full/!2500,2500/0/default.jpg"


def test_one_malformed_record_does_not_stop_the_source(fake_http):
    routes, _ = fake_http
    routes["clevelandart.org"] = {"data": [
        {"id": 1, "share_license_status": "CC0", "images": "壊れた値", "creators": None},
        {"id": 2, "title": "B", "share_license_status": "CC0", "type": "Painting",
         "images": {"web": {"url": "https://cdn.example/b.jpg"}},
         "creators": [{"description": "Claude Monet (French, 1840–1926)"}]},
    ]}
    results, errors = museums.find("Claude Monet", sources=["cleveland"])
    assert errors == {} and [a.id for a in results["cleveland"]] == ["2"]


def test_source_error_is_reported_not_raised(fake_http):
    routes, _ = fake_http
    routes["clevelandart.org"] = museums.SourceError("HTTP 503 https://openaccess-api.clevelandart.org")
    results, errors = museums.find("Claude Monet", sources=["cleveland"])
    assert results["cleveland"] == [] and "503" in errors["cleveland"]


# ── ワシントン・ナショナル・ギャラリー ───────────────

def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


@pytest.fixture
def nga_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(museums, "CACHE", tmp_path)
    monkeypatch.setattr(museums, "NGA_SHARED", {})
    return tmp_path


def test_nga_is_default_only_after_the_data_is_cached(nga_cache):
    assert "nga" not in museums.default_sources()
    write_csv(nga_cache / "nga_objects.csv", [{"objectid": "1"}])
    write_csv(nga_cache / "nga_published_images.csv", [{"uuid": "u"}])
    assert "nga" in museums.default_sources()


def test_nga_reads_open_access_primary_images(nga_cache):
    write_csv(nga_cache / "nga_objects.csv", [
        {"objectid": "1", "title": "Morning Haze", "displaydate": "1888", "attribution": "Claude Monet",
         "classification": "Painting", "creditline": "Chester Dale Collection"},
        {"objectid": "2", "title": "Closed", "displaydate": "1890", "attribution": "Claude Monet",
         "classification": "Painting", "creditline": ""},
        {"objectid": "3", "title": "Other", "displaydate": "1890", "attribution": "Camille Pissarro",
         "classification": "Painting", "creditline": ""},
    ])
    write_csv(nga_cache / "nga_published_images.csv", [
        {"iiifurl": "https://api.nga.gov/iiif/a", "viewtype": "primary", "openaccess": "1", "depictstmsobjectid": "1"},
        {"iiifurl": "https://api.nga.gov/iiif/b", "viewtype": "primary", "openaccess": "0", "depictstmsobjectid": "2"},
        {"iiifurl": "https://api.nga.gov/iiif/c", "viewtype": "primary", "openaccess": "1", "depictstmsobjectid": "3"},
    ])
    results, errors = museums.find("Claude Monet", sources=["nga"])
    assert errors == {}
    assert [(a.id, a.title) for a in results["nga"]] == [("1", "Morning Haze")]
    assert results["nga"][0].images["large"] == "https://api.nga.gov/iiif/a/full/!2500,2500/0/default.jpg"


def test_polite_wait_spaces_out_nga_downloads(monkeypatch):
    slept = []
    monkeypatch.setattr(museums.time, "sleep", slept.append)
    now = [1000.0]
    monkeypatch.setattr(museums.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(museums, "_host_last", {})
    url = "https://api.nga.gov/iiif/a/full/!2500,2500/0/default.jpg"
    museums.polite_done(url, museums.polite_wait(url))
    now[0] += 3
    museums.polite_done(url, museums.polite_wait(url))
    assert slept == [pytest.approx(7.0)]
    assert museums.polite_wait("https://images.metmuseum.org/x.jpg") is None


# ── find と save ─────────────────────────────────────

def test_parse_pick():
    assert artsave.parse_pick("1,3-5,3", 6) == [1, 3, 4, 5]
    assert artsave.parse_pick(None, 3) == [1, 2, 3]
    with pytest.raises(SystemExit):
        artsave.parse_pick("7", 6)


def test_japanese_name_is_sent_back_for_romanization(tmp_path):
    with pytest.raises(SystemExit, match="ローマ字"):
        artsave.main(["find", "葛飾北斎", "--out", str(tmp_path)])


def test_find_and_save_write_images_and_credits(fake_http, tmp_path, capsys):
    routes, calls = fake_http
    routes["v1.1/search"] = {"objectIDs": [1, 2]}
    routes["/objects/1"] = met_object(1)
    routes["/objects/2"] = met_object(2)
    # 1 は大きい画像が落とせず、小さい方で保存される。2 は画像ではない応答しか返らない
    routes["original/1.jpg"] = museums.SourceError("HTTP 404 original/1.jpg")
    routes["web/1.jpg"] = JPEG
    routes["original/2.jpg"] = b"<html>not an image</html>"
    routes["web/2.jpg"] = b"<html>not an image</html>"
    out = tmp_path / "gogh"

    assert artsave.main(["find", "Vincent van Gogh", "--sources", "met", "--out", str(out)]) == 0
    found = json.loads((out / "found.json").read_text(encoding="utf-8"))
    assert [it["n"] for it in found["items"]] == [1, 2]

    assert artsave.main(["save", "--out", str(out)]) == 0
    saved = sorted(p.name for p in out.glob("met-*"))
    assert saved == ["met-1-work-1.jpg"]
    records = json.loads((out / "credits.json").read_text(encoding="utf-8"))
    assert len(records) == 1
    assert records[0]["image_url"] == "https://images.example/web/1.jpg"
    assert records[0]["museum"] == "The Metropolitan Museum of Art"
    text = (out / "credits.txt").read_text(encoding="utf-8")
    assert "Work 1" in text and "CC0 1.0" in text and "metmuseum.org" in text
    with open(out / "credits.csv", encoding="utf-8-sig", newline="") as f:
        assert next(csv.DictReader(f))["file"] == "met-1-work-1.jpg"
    assert "飛ばした" in capsys.readouterr().out

    # 2回目は落とし直さず、credits も重ならない
    n_calls = len(calls)
    assert artsave.main(["save", "--out", str(out), "--pick", "1"]) == 0
    assert len(calls) == n_calls
    assert len(json.loads((out / "credits.json").read_text(encoding="utf-8"))) == 1


def test_partial_download_is_not_taken_for_a_saved_image(fake_http, tmp_path):
    routes, _ = fake_http
    routes["web/1.jpg"] = JPEG
    art = museums.Artwork("met", "1", "Work 1", "Vincent van Gogh", "1889", "Paintings", "", "CC0 1.0",
                          {"web": "https://images.example/web/1.jpg"})
    (tmp_path / "met-1-work-1.part").write_bytes(b"\xff\xd8")
    path, how = artsave.download(art, "web", tmp_path)
    assert path.name == "met-1-work-1.jpg" and how.startswith("https://")


def test_get_finds_and_saves_in_one_go(fake_http, tmp_path):
    routes, _ = fake_http
    routes["v1.1/search"] = {"objectIDs": [1]}
    routes["/objects/1"] = met_object(1)
    routes["original/1.jpg"] = JPEG
    out = tmp_path / "gogh"
    assert artsave.main(["get", "Vincent van Gogh", "--sources", "met", "--out", str(out)]) == 0
    assert (out / "met-1-work-1.jpg").exists() and (out / "credits.txt").exists()


def test_contact_sheet_handles_dashes_and_broken_images(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    Image.new("RGB", (40, 30), (200, 100, 50)).save(tmp_path / "a.jpg")
    (tmp_path / "b.jpg").write_bytes(JPEG)
    records = [{"file": "a.jpg", "source": "met", "date": "1900–1906"},
               {"file": "b.jpg", "source": "smk", "date": "c. 1890 — 葛飾"}]
    path = artsave.contact_sheet(tmp_path, records, tmp_path / "sheet.jpg")
    with Image.open(path) as im:
        assert im.size == (5 * 240, 240 + 22)


def test_save_without_find_explains(tmp_path):
    with pytest.raises(SystemExit, match="find"):
        artsave.main(["save", "--out", str(tmp_path)])
