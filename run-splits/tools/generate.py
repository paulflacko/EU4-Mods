"""Erzeugt den Mod Run-Splits aus den Profilen in profiles/.

Aufruf (im Ordner run-splits):
    python tools/generate.py
Ergebnis: build/run_splits/ und build/run_splits.mod
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

sys.path.insert(0, str(Path(__file__).resolve().parent))
from profile_model import Profile, ProfileError, load_profiles  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MOD_NAME = "run_splits"
MOD_TITLE = "Run-Splits"
MOD_VERSION = "0.1.0"
SUPPORTED_VERSION = "v1.37.*"

# Feste Texte je Sprache. {p} = Profilname, {m} = Meilensteinname.
TEXT = {
    "english": {
        "select_title": "Run-Splits: choose profile {p}",
        "select_desc": "Track the milestones of this achievement run. {d}",
        "start_title": "Run-Splits: start run",
        "start_desc": "Sets the month counter to 0 and clears old splits. Works in any save, so you can also practise a single segment.",
        "overview_title": "Run-Splits: overview {p}",
        "overview_desc": "Shows all splits of the current run.",
        "checklist_title": "Run-Splits: checklist {p}",
        "checklist_desc": "Hover over this decision: every achievement condition is shown in green or red.",
        "toggle_title": "Run-Splits: milestone messages on/off",
        "toggle_desc": "Switches the pop-up for reached milestones on or off. Splits are recorded either way.",
        "stop_title": "Run-Splits: end run",
        "stop_desc": "Stops the counter, writes all splits to game.log and shows the overview.",
        "change_title": "Run-Splits: change profile",
        "change_desc": "Clears the chosen profile so you can pick another one.",
        "tick_title": "Run-Splits tick",
        "tick_desc": "Hidden monthly tick.",
        "ok": "OK",
        "overview_head": "Months since start: [Root.rs_months.GetValue]\\n0 = not reached yet.\\n",
        "overview_line": "\\n{m}: month [Root.{var}.GetValue]",
        "notify_title": "Split: {m}",
        "notify_desc": "Reached in month [Root.rs_months.GetValue] of the run.",
        "notify_target": " Target: month {t}.",
    },
    "german": {
        "select_title": "Run-Splits: Profil {p} wählen",
        "select_desc": "Misst die Meilensteine dieses Achievement-Runs. {d}",
        "start_title": "Run-Splits: Lauf starten",
        "start_desc": "Setzt den Monatszähler auf 0 und löscht alte Splits. Geht in jedem Spielstand, also auch zum Üben eines einzelnen Abschnitts.",
        "overview_title": "Run-Splits: Übersicht {p}",
        "overview_desc": "Zeigt alle Splits des aktuellen Laufs.",
        "checklist_title": "Run-Splits: Checkliste {p}",
        "checklist_desc": "Mit der Maus über diese Entscheidung fahren: jede Achievement-Bedingung erscheint grün oder rot.",
        "toggle_title": "Run-Splits: Meilenstein-Meldungen an/aus",
        "toggle_desc": "Schaltet das Fenster bei erreichten Meilensteinen an oder aus. Die Splits werden trotzdem gespeichert.",
        "stop_title": "Run-Splits: Lauf beenden",
        "stop_desc": "Stoppt den Zähler, schreibt alle Splits ins game.log und zeigt die Übersicht.",
        "change_title": "Run-Splits: Profil wechseln",
        "change_desc": "Hebt die Profilwahl auf, damit du ein anderes wählen kannst.",
        "tick_title": "Run-Splits Tick",
        "tick_desc": "Versteckter Monats-Tick.",
        "ok": "OK",
        "overview_head": "Monate seit Start: [Root.rs_months.GetValue]\\n0 = noch nicht erreicht.\\n",
        "overview_line": "\\n{m}: Monat [Root.{var}.GetValue]",
        "notify_title": "Split: {m}",
        "notify_desc": "Erreicht in Monat [Root.rs_months.GetValue] des Laufs.",
        "notify_target": " Ziel: Monat {t}.",
    },
}


def event_ids(profiles: list[Profile]) -> tuple[dict[str, int], dict[str, int]]:
    """rs.1 = Tick. Profil k (ab 1) bekommt rs.(100*k) als Übersicht, rs.(100*k + j) als Meldungen."""
    overview: dict[str, int] = {}
    notify: dict[str, int] = {}
    for k, p in enumerate(profiles, start=1):
        base = 100 * k
        overview[p.id] = base
        for j, m in enumerate(p.milestones, start=1):
            notify[f"{p.id}.{m.id}"] = base + j
    return overview, notify


def _clean(text: str) -> str:
    """Anführungszeichen würden den Lokalisierungseintrag beenden."""
    return text.replace('"', "'").replace("\n", " ").strip()


def localisation(profiles: list[Profile], lang: str, overview: dict, notify: dict) -> str:
    t = TEXT[lang]
    suffix = "de" if lang == "german" else "en"
    entries: list[tuple[str, str]] = [
        ("rs_start_title", t["start_title"]),
        ("rs_start_desc", t["start_desc"]),
        ("rs_notify_toggle_title", t["toggle_title"]),
        ("rs_notify_toggle_desc", t["toggle_desc"]),
        ("rs_stop_title", t["stop_title"]),
        ("rs_stop_desc", t["stop_desc"]),
        ("rs_change_profile_title", t["change_title"]),
        ("rs_change_profile_desc", t["change_desc"]),
        ("rs.1.t", t["tick_title"]),
        ("rs.1.d", t["tick_desc"]),
        ("rs.1.a", t["ok"]),
    ]
    for p in profiles:
        name = _clean(getattr(p, f"name_{suffix}"))
        desc = _clean(getattr(p, f"description_{suffix}"))
        entries += [
            (f"rs_select_{p.id}_title", t["select_title"].format(p=name)),
            (f"rs_select_{p.id}_desc", t["select_desc"].format(d=desc).strip()),
            (f"rs_overview_{p.id}_title", t["overview_title"].format(p=name)),
            (f"rs_overview_{p.id}_desc", t["overview_desc"]),
        ]
        if p.checklist:
            entries += [
                (f"rs_checklist_{p.id}_title", t["checklist_title"].format(p=name)),
                (f"rs_checklist_{p.id}_desc", t["checklist_desc"]),
            ]
        ov = overview[p.id]
        body = t["overview_head"] + "".join(
            t["overview_line"].format(
                m=_clean(getattr(m, f"name_{suffix}")), var=f"rs_split_{p.id}_{m.id}"
            )
            for m in p.milestones
        )
        entries += [(f"rs.{ov}.t", name), (f"rs.{ov}.d", body), (f"rs.{ov}.a", t["ok"])]
        for m in p.milestones:
            nid = notify[f"{p.id}.{m.id}"]
            mname = _clean(getattr(m, f"name_{suffix}"))
            d = t["notify_desc"]
            if m.target_month is not None:
                d += t["notify_target"].format(t=m.target_month)
            entries += [
                (f"rs.{nid}.t", t["notify_title"].format(m=mname)),
                (f"rs.{nid}.d", d),
                (f"rs.{nid}.a", t["ok"]),
            ]
    lines = [f"l_{lang}:"] + [f' {key}:0 "{value}"' for key, value in entries]
    return "\n".join(lines) + "\n"


def descriptor(with_path: bool) -> str:
    lines = [
        f'version="{MOD_VERSION}"',
        "tags={",
        '\t"Utilities"',
        "}",
        f'name="{MOD_TITLE}"',
        f'supported_version="{SUPPORTED_VERSION}"',
    ]
    if with_path:
        lines.append(f'path="mod/{MOD_NAME}"')
    return "\n".join(lines) + "\n"


def tabindent(text: str, tabs: int) -> str:
    """Rückt ab der zweiten Zeile mit Tabs ein (die erste Zeile steht schon an der richtigen Stelle)."""
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    return ("\n" + "\t" * tabs).join(lines)


def build(profiles_dir: Path, out_dir: Path) -> Path:
    profiles = load_profiles(profiles_dir)
    overview, notify = event_ids(profiles)
    env = Environment(
        loader=FileSystemLoader(ROOT / "templates"),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    env.filters["tabindent"] = tabindent
    ctx = {"profiles": profiles, "overview_id": overview, "notify_id": notify}

    mod = out_dir / MOD_NAME
    if mod.exists():
        shutil.rmtree(mod)
    (mod / "decisions").mkdir(parents=True)
    (mod / "events").mkdir()
    (mod / "localisation").mkdir()

    (mod / "decisions" / "rs_decisions.txt").write_text(
        env.get_template("decisions.txt.j2").render(ctx), encoding="utf-8"
    )
    (mod / "events" / "rs_events.txt").write_text(
        env.get_template("events.txt.j2").render(ctx), encoding="utf-8"
    )
    for lang in TEXT:
        (mod / "localisation" / f"rs_l_{lang}.yml").write_text(
            localisation(profiles, lang, overview, notify), encoding="utf-8-sig"
        )
    (mod / "descriptor.mod").write_text(descriptor(False), encoding="utf-8")
    (out_dir / f"{MOD_NAME}.mod").write_text(descriptor(True), encoding="utf-8")
    return mod


def main() -> int:
    ap = argparse.ArgumentParser(description="Run-Splits aus den Profilen erzeugen")
    ap.add_argument("--profiles", type=Path, default=ROOT / "profiles")
    ap.add_argument("--out", type=Path, default=ROOT / "build")
    args = ap.parse_args()
    try:
        mod = build(args.profiles, args.out)
    except ProfileError as exc:
        print(f"FEHLER: {exc}", file=sys.stderr)
        return 1
    print(f"Erzeugt: {mod}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
