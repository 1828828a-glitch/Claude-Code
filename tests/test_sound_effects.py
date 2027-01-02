"""プラグイン sound-effects の仕分けスクリプトのテスト"""

import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import wave

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "sound-effects"
SKILL = PLUGIN / "skills" / "sound-effects"

spec = importlib.util.spec_from_file_location("sort_sounds", SKILL / "scripts" / "sort_sounds.py")
ss = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ss)


def make_wav(path, seconds=0.5, level=0):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(level.to_bytes(2, "little") * int(8000 * seconds))


@pytest.fixture
def box(tmp_path):
    """落とした音2つと、仕分け先、仕分け案の置き場"""
    src = tmp_path / "落とした音"
    make_wav(src / "効果音ラボ" / "決定ボタンを押す1.wav", 0.5, 1)
    make_wav(src / "se_0132.wav", 2, 2)
    (src / "readme.txt").write_text("音ではない", encoding="utf-8")
    return src, tmp_path / "効果音", tmp_path / "仕分け案.csv"


def read(path):
    return [row for _, row in ss.read_csv(path, [])[1]]


def fill(plan, **by_file):
    rows = read(plan)
    for row in rows:
        row.update(by_file.get(Path(row["元ファイル"]).stem, {}))
    ss.write_csv(plan, ss.PLAN_COLUMNS, rows)


DECIDE = {"場面": "決定・ボタン", "入手元": "効果音ラボ"}
SHOCK = {"場面": "ツッコミ", "感情": "驚き", "新しい名前": "ガーン"}


def test_scan_lists_only_sounds_with_length(box):
    src, library, plan = box
    rows, skipped = ss.scan(src, library, plan)
    assert skipped == 0
    assert {r["元ファイル"]: r["長さ秒"] for r in read(plan)} == {
        "効果音ラボ/決定ボタンを押す1.wav": "0.5", "se_0132.wav": "2.0"}


def test_scan_does_not_overwrite_a_filled_plan(box):
    src, library, plan = box
    plan.write_text("書き込み済み", encoding="utf-8")
    with pytest.raises(ss.PlanError):
        ss.scan(src, library, plan)
    assert plan.read_text(encoding="utf-8") == "書き込み済み"


def test_apply_copies_into_folders_and_keeps_originals(box):
    src, library, plan = box
    ss.scan(src, library, plan)
    fill(plan, 決定ボタンを押す1=DECIDE, se_0132=SHOCK)
    ss.apply(src, library, plan)
    assert (library / "決定・ボタン" / "決定ボタンを押す1.wav").is_file()
    assert (library / "ツッコミ" / "驚き" / "ガーン.wav").is_file()
    assert (src / "se_0132.wav").is_file()
    ledger = {r["保存先"]: r for r in read(library / ss.LEDGER)}
    assert ledger["ツッコミ/驚き/ガーン.wav"]["元ファイル"] == "se_0132.wav"
    assert ledger["決定・ボタン/決定ボタンを押す1.wav"]["入手元"] == "効果音ラボ"


def test_second_round_adds_only_new_sounds(box, tmp_path):
    src, library, plan = box
    ss.scan(src, library, plan)
    fill(plan, 決定ボタンを押す1=DECIDE, se_0132=SHOCK)
    ss.apply(src, library, plan)
    jobs, skipped = ss.apply(src, library, plan)
    assert (jobs, skipped) == ([], 2)

    make_wav(src / "拍手.wav", 1, 3)
    plan2 = tmp_path / "仕分け案2.csv"
    rows, skipped = ss.scan(src, library, plan2)
    assert [r["元ファイル"] for r in rows] == ["拍手.wav"] and skipped == 2
    fill(plan2, 拍手={"場面": "ジングル"})
    ss.apply(src, library, plan2)
    assert len(read(library / ss.LEDGER)) == 3


@pytest.mark.parametrize("bad", [
    {"場面": ""},
    {"場面": ".."},
    {"場面": "a/b"},
    {"場面": "ツッコミ", "感情": "../外"},
    {"場面": "ツッコミ", "新しい名前": "../../外"},
    {"場面": "ツッコミ", "元ファイル": "../外.wav"},
    {"場面": "決定・ボタン", "新しい名前": "決定ボタンを押す1"},
    {"場面": "決定・ボタン", "感情": "決定ボタンを押す1.wav"},
    {"場面": "台帳.csv"},
])
def test_bad_plan_copies_nothing(box, bad):
    src, library, plan = box
    make_wav(src.parent / "外.wav", 1, 9)
    ss.scan(src, library, plan)
    fill(plan, 決定ボタンを押す1=DECIDE, se_0132=bad)
    with pytest.raises(ss.PlanError):
        ss.apply(src, library, plan)
    assert not library.exists()


def test_apply_never_overwrites_a_sound_outside_the_ledger(box):
    src, library, plan = box
    ss.scan(src, library, plan)
    fill(plan, 決定ボタンを押す1=DECIDE, se_0132=SHOCK)
    mine = library / "ツッコミ" / "驚き" / "ガーン.wav"
    make_wav(mine, 3, 5)
    before = mine.read_bytes()
    with pytest.raises(ss.PlanError):
        ss.apply(src, library, plan)
    assert mine.read_bytes() == before


@pytest.fixture
def sorted_box(box, tmp_path):
    """1回目の仕分けが済み、2回目の案まで埋めた状態"""
    src, library, plan = box
    ss.scan(src, library, plan)
    fill(plan, 決定ボタンを押す1=DECIDE, se_0132=SHOCK)
    ss.apply(src, library, plan)
    make_wav(src / "拍手.wav", 1, 3)
    plan2 = tmp_path / "仕分け案2.csv"
    ss.scan(src, library, plan2)
    fill(plan2, 拍手={"場面": "ジングル"})
    return src, library, plan2


def files_in(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_failed_ledger_write_keeps_the_old_ledger(sorted_box, monkeypatch):
    src, library, plan = sorted_box
    before = files_in(library)

    class FullDisk(ss.csv.DictWriter):
        def writerows(self, rows):
            raise OSError(28, "No space left on device")

    monkeypatch.setattr(ss.csv, "DictWriter", FullDisk)
    assert ss.main(["apply", str(src), "--library", str(library), "--plan", str(plan)]) == 1
    assert files_in(library) == before


def test_columns_added_by_hand_survive(sorted_box):
    src, library, plan = sorted_box
    ledger = library / ss.LEDGER
    rows = [{**row, "使った動画": "第1回"} for row in read(ledger)]
    ss.write_csv(ledger, ss.LEDGER_COLUMNS + ["使った動画"], rows)
    ss.apply(src, library, plan)
    assert [row["使った動画"] for row in read(ledger)] == ["第1回", "第1回", ""]


@pytest.mark.parametrize("change", [
    lambda text: text.replace(",", ";").encode("utf-8-sig"),
    lambda text: text.encode("cp932"),
])
@pytest.mark.parametrize("which", ["台帳", "案"])
def test_resaved_csv_stops_without_touching_anything(sorted_box, change, which, capsys):
    src, library, plan = sorted_box
    path = plan if which == "案" else library / ss.LEDGER
    path.write_bytes(change(path.read_text(encoding="utf-8-sig")))
    before = files_in(library)
    assert ss.main(["apply", str(src), "--library", str(library), "--plan", str(plan)]) == 1
    assert "保存し直せば進める" in capsys.readouterr().err
    assert files_in(library) == before


@pytest.mark.parametrize("extra", ["メモ", ""])
def test_ledger_with_twin_columns_stops_untouched(sorted_box, extra):
    src, library, plan = sorted_box
    ledger = library / ss.LEDGER
    lines = ledger.read_text(encoding="utf-8-sig").splitlines()
    wide = [lines[0] + f",{extra},{extra}"] + [line + ",左,右" for line in lines[1:]]
    ledger.write_text("\n".join(wide), encoding="utf-8-sig")
    before = files_in(library)
    with pytest.raises(ss.PlanError, match="同じ名前か空欄"):
        ss.apply(src, library, plan)
    assert files_in(library) == before


def test_file_in_the_way_of_a_folder_stops_before_copying(sorted_box):
    src, library, plan = sorted_box
    (library / "ジングル").write_text("本人のファイル", encoding="utf-8")
    before = files_in(library)
    with pytest.raises(ss.PlanError, match="ぶつかる"):
        ss.apply(src, library, plan)
    assert files_in(library) == before


def test_line_number_counts_blank_lines(box):
    src, library, plan = box
    plan.write_text("元ファイル,場面\n\n\nse_0132.wav,\n", encoding="utf-8")
    with pytest.raises(ss.PlanError, match="^4行目"):
        ss.apply(src, library, plan)


def test_confusing_places_are_refused(box):
    src, library, plan = box
    with pytest.raises(ss.PlanError, match="仕分け先の中"):
        ss.scan(src, src.parent, plan)
    with pytest.raises(ss.PlanError, match="同じファイル"):
        ss.scan(src, library, library / ss.LEDGER)


def test_library_inside_source_is_not_scanned_again(box, tmp_path):
    src, _, plan = box
    library = src / "効果音"
    make_wav(library / "ツッコミ" / "手で置いた音.wav", 1, 7)
    rows, _ = ss.scan(src, library, plan)
    assert len(rows) == 2


def test_broken_sound_has_blank_length(tmp_path):
    for name in ("壊れ.wav", "壊れ.mp3"):
        (tmp_path / name).write_bytes(b"not audio")
        assert ss.seconds_of(tmp_path / name) is None


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg が無い")
@pytest.mark.parametrize("options", [["-b:a", "128k"], ["-q:a", "4"], ["-ar", "22050", "-b:a", "64k"]])
def test_mp3_length_matches(tmp_path, options):
    mp3 = tmp_path / "音.mp3"
    made = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=3", *options, str(mp3)],
        capture_output=True)
    if made.returncode:
        pytest.skip("この ffmpeg は MP3 を書けない")
    assert ss.mp3_seconds(mp3) == pytest.approx(3, abs=0.15)


def test_manifests_and_link():
    manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    entry = next(p for p in market["plugins"] if p["name"] == manifest["name"])
    assert entry["source"] == "./plugins/sound-effects"
    assert entry["version"] == manifest["version"]
    assert (ROOT / ".claude" / "skills" / "sound-effects").resolve() == SKILL.resolve()
    assert "name: sound-effects" in (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
