"""Tests für Profil-Modell, Generator und Validator.

Aufruf im Ordner run-splits:  python -m pytest
"""

from __future__ import annotations

import filecmp
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import generate  # noqa: E402
import validate  # noqa: E402
from profile_model import ProfileError, load_profile, load_profiles  # noqa: E402

VALID = """
id: test
name_de: "Test"
name_en: "Test"
milestones:
  - id: m1
    name_de: "Eins"
    name_en: "One"
    trigger: |
      adm_tech = 5
  - id: m2
    name_de: "Zwei"
    name_en: "Two"
    trigger: |
      num_of_cities = 3
    target_month: 12
checklist: |
  stability = 1
"""


def write(folder: Path, name: str, text: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / name
    p.write_text(text, encoding="utf-8")
    return p


@pytest.fixture
def built(tmp_path: Path) -> Path:
    profiles = tmp_path / "profiles"
    write(profiles, "test.yaml", VALID)
    return generate.build(profiles, tmp_path / "build")


# ---------- Profil-Modell ----------

def test_valid_profile_loads(tmp_path):
    p = load_profile(write(tmp_path, "t.yaml", VALID))
    assert p.id == "test" and len(p.milestones) == 2
    assert p.milestones[1].target_month == 12


@pytest.mark.parametrize(
    "old,new,expected",
    [
        ("id: test", "id: Test-1", "Profil-ID"),
        ("id: m2", "id: m1", "doppelt"),
        ("adm_tech = 5", "adm_tech = { 5", "Klammern"),
        ("target_month: 12", "target_month: -1", "target_month"),
        ('name_en: "Two"', 'name_en: ""', "name_en"),
    ],
)
def test_invalid_profiles_are_rejected(tmp_path, old, new, expected):
    path = write(tmp_path, "t.yaml", VALID.replace(old, new, 1))
    with pytest.raises(ProfileError) as exc:
        load_profile(path)
    assert expected in str(exc.value)


def test_duplicate_profile_ids_across_files(tmp_path):
    write(tmp_path, "a.yaml", VALID)
    write(tmp_path, "b.yaml", VALID)
    with pytest.raises(ProfileError, match="mehreren Dateien"):
        load_profiles(tmp_path)


def test_no_profiles(tmp_path):
    with pytest.raises(ProfileError, match="Keine Profile"):
        load_profiles(tmp_path)


# ---------- Generator ----------

def test_build_creates_all_files(built):
    for rel in (
        "descriptor.mod",
        "decisions/rs_decisions.txt",
        "events/rs_events.txt",
        "localisation/rs_l_english.yml",
        "localisation/rs_l_german.yml",
    ):
        assert (built / rel).is_file(), rel
    assert (built.parent / "run_splits.mod").read_text().endswith('path="mod/run_splits"\n')


def test_build_passes_validator(built):
    assert validate.validate(built).errors == []


def test_event_ids():
    profiles = load_profiles(ROOT / "profiles")
    overview, notify = generate.event_ids(profiles)
    ids = list(overview.values()) + list(notify.values())
    assert len(ids) == len(set(ids)) and 1 not in ids


def test_trigger_inserted_with_tabs(built):
    text = (built / "events" / "rs_events.txt").read_text(encoding="utf-8")
    assert "\t\t\t\t\tnum_of_cities = 3\n" in text
    assert "    " not in text  # keine Leerzeichen-Einrückung


def test_target_month_in_message(built):
    de = (built / "localisation" / "rs_l_german.yml").read_text(encoding="utf-8-sig")
    assert "Ziel: Monat 12." in de


def test_committed_build_is_up_to_date(tmp_path):
    """build/ liegt im Repo zum direkten Kopieren; er muss zu den Profilen passen."""
    fresh = generate.build(ROOT / "profiles", tmp_path)
    committed = ROOT / "build" / "run_splits"
    cmp = filecmp.dircmp(fresh, committed)
    stack, diffs = [cmp], []
    while stack:
        c = stack.pop()
        diffs += c.left_only + c.right_only + c.diff_files
        stack += c.subdirs.values()
    assert not diffs, f"build/ veraltet, bitte tools/generate.py ausführen: {diffs}"


# ---------- Validator ----------

def test_validator_finds_unbalanced_braces(built):
    f = built / "events" / "rs_events.txt"
    f.write_text(f.read_text(encoding="utf-8") + "\n}\n", encoding="utf-8")
    assert any("ohne passende" in e for e in validate.validate(built).errors)


def test_validator_finds_missing_bom(built):
    f = built / "localisation" / "rs_l_german.yml"
    f.write_text(f.read_text(encoding="utf-8-sig"), encoding="utf-8")
    assert any("BOM" in e for e in validate.validate(built).errors)


def test_validator_finds_missing_loc_key(built):
    f = built / "localisation" / "rs_l_english.yml"
    lines = [ln for ln in f.read_text(encoding="utf-8-sig").splitlines() if "rs_start_desc" not in ln]
    f.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
    errors = validate.validate(built).errors
    assert any("rs_start_desc fehlt" in e for e in errors)
    assert any("nur in einer Sprache" in e for e in errors)


def test_validator_finds_undefined_event(built):
    f = built / "decisions" / "rs_decisions.txt"
    f.write_text(f.read_text(encoding="utf-8").replace("id = rs.100 }", "id = rs.999 }", 1), encoding="utf-8")
    errors = validate.validate(built).errors
    assert any("rs.999" in e and "nirgends definiert" in e for e in errors)


def test_validator_finds_unset_variable(built):
    f = built / "localisation" / "rs_l_german.yml"
    f.write_text(f.read_text(encoding="utf-8-sig") + ' rs_extra:0 "[Root.gibts_nicht.GetValue]"\n', encoding="utf-8-sig")
    assert any("gibts_nicht" in e for e in validate.validate(built).errors)


def test_validator_finds_decision_without_ai_no(built):
    f = built / "decisions" / "rs_decisions.txt"
    text = f.read_text(encoding="utf-8")
    start = text.index("rs_notify_toggle = {")
    f.write_text(text[:start] + text[start:].replace("ai = no", "always = yes", 1), encoding="utf-8")
    assert any("rs_notify_toggle" in e and "ai = no" in e for e in validate.validate(built).errors)


def test_phase0_mod_is_valid():
    assert validate.validate(ROOT / "phase0" / "run_splits_test").errors == []
