"""Prüft einen erzeugten Mod, bevor er ins Spiel geht.

Aufruf (im Ordner run-splits):
    python tools/validate.py            # prüft build/run_splits
    python tools/validate.py PFAD       # prüft einen anderen Mod-Ordner
Rückgabewert 0 = alles in Ordnung, 1 = Fehler gefunden.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOM = b"\xef\xbb\xbf"
LANGS = ("english", "german")
LOC_LINE = re.compile(r'^ (?P<key>[A-Za-z0-9_.\-]+):\d* "(?P<value>.*)"\s*$')
LOC_VAR = re.compile(r"\[Root\.([A-Za-z0-9_]+)\.GetValue\]")


@dataclass
class Token:
    text: str
    line: int


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)

    def add(self, msg: str) -> None:
        self.errors.append(msg)


def tokenize(text: str) -> list[Token]:
    """Zerlegt EU4-Skript in Wörter, '=', '{', '}' und Strings; Kommentare fallen weg."""
    tokens: list[Token] = []
    i, line, n = 0, 1, len(text)
    while i < n:
        c = text[i]
        if c == "\n":
            line += 1
            i += 1
        elif c.isspace():
            i += 1
        elif c == "#":
            while i < n and text[i] != "\n":
                i += 1
        elif c in "{}=":
            tokens.append(Token(c, line))
            i += 1
        elif c == '"':
            j = text.find('"', i + 1)
            if j == -1:
                tokens.append(Token(text[i:], line))
                break
            tokens.append(Token(text[i : j + 1], line))
            line += text.count("\n", i, j)
            i = j + 1
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in '{}="#':
                j += 1
            tokens.append(Token(text[i:j], line))
            i = j
    return tokens


def check_braces(name: str, tokens: list[Token], rep: Report) -> bool:
    depth = 0
    for t in tokens:
        if t.text == "{":
            depth += 1
        elif t.text == "}":
            depth -= 1
            if depth < 0:
                rep.add(f"{name}:{t.line}: '}}' ohne passende '{{'")
                return False
        elif t.text.startswith('"') and (len(t.text) < 2 or not t.text.endswith('"')):
            rep.add(f"{name}:{t.line}: Anführungszeichen nicht geschlossen")
            return False
    if depth:
        rep.add(f"{name}: {depth} '{{' nicht geschlossen")
        return False
    return True


def top_level_blocks(tokens: list[Token]) -> list[tuple[str, list[Token], int]]:
    """Liefert (Name, Inhalt, Zeile) aller Blöcke 'name = { ... }' auf oberster Ebene."""
    blocks = []
    i = 0
    while i < len(tokens):
        if i + 2 < len(tokens) and tokens[i + 1].text == "=" and tokens[i + 2].text == "{":
            start, depth, j = i + 3, 1, i + 3
            while j < len(tokens) and depth:
                depth += {"{": 1, "}": -1}.get(tokens[j].text, 0)
                j += 1
            blocks.append((tokens[i].text, tokens[start : j - 1], tokens[i].line))
            i = j
        else:
            i += 1
    return blocks


def values_of(tokens: list[Token], key: str, depth_only: int | None = None) -> list[Token]:
    """Alle Werte von 'key = WERT' (nicht Blöcke); optional nur in einer bestimmten Tiefe."""
    out, depth = [], 0
    for k in range(len(tokens) - 2):
        t = tokens[k]
        if t.text == "{":
            depth += 1
        elif t.text == "}":
            depth -= 1
        if t.text == key and tokens[k + 1].text == "=" and tokens[k + 2].text != "{":
            if depth_only is None or depth == depth_only:
                out.append(tokens[k + 2])
    return out


def load_loc(mod: Path, rep: Report) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    folder = mod / "localisation"
    for lang in LANGS:
        files = sorted(folder.glob(f"*_l_{lang}.yml")) if folder.exists() else []
        if not files:
            rep.add(f"localisation: keine Datei für {lang} gefunden")
            continue
        keys: dict[str, str] = {}
        for f in files:
            raw = f.read_bytes()
            if not raw.startswith(BOM):
                rep.add(f"{f.name}: UTF-8-BOM fehlt (EU4 ignoriert die Datei sonst)")
            lines = raw.decode("utf-8-sig").splitlines()
            if not lines or lines[0].strip() != f"l_{lang}:":
                rep.add(f"{f.name}: erste Zeile muss 'l_{lang}:' sein")
            for no, ln in enumerate(lines[1:], start=2):
                if not ln.strip() or ln.lstrip().startswith("#"):
                    continue
                m = LOC_LINE.match(ln)
                if not m:
                    rep.add(f"{f.name}:{no}: Zeile hat nicht das Format ' key:0 \"Text\"'")
                    continue
                if '"' in m.group("value"):
                    rep.add(f"{f.name}:{no}: Anführungszeichen im Text von {m.group('key')}")
                if m.group("key") in keys:
                    rep.add(f"{f.name}:{no}: Schlüssel {m.group('key')} doppelt")
                keys[m.group("key")] = m.group("value")
        result[lang] = keys
    return result


def validate(mod: Path) -> Report:
    rep = Report()
    if not (mod / "descriptor.mod").exists():
        rep.add("descriptor.mod fehlt")

    scripts: dict[str, list[Token]] = {}
    for f in sorted(list(mod.glob("decisions/*.txt")) + list(mod.glob("events/*.txt"))):
        toks = tokenize(f.read_text(encoding="utf-8"))
        if check_braces(f"{f.parent.name}/{f.name}", toks, rep):
            scripts[f"{f.parent.name}/{f.name}"] = toks
    if not scripts:
        rep.add("keine Skriptdateien gefunden")
        return rep

    needed_loc: set[str] = set()
    defined_events: dict[str, str] = {}
    used_events: set[str] = set()
    set_vars: set[str] = set()

    for name, toks in scripts.items():
        if name.startswith("events/"):
            for bname, body, line in top_level_blocks(toks):
                if bname == "namespace":
                    continue
                if bname != "country_event":
                    rep.add(f"{name}:{line}: unerwarteter Block '{bname}' auf oberster Ebene")
                    continue
                ids = values_of(body, "id", depth_only=0)
                if len(ids) != 1:
                    rep.add(f"{name}:{line}: Event braucht genau eine id")
                    continue
                eid = ids[0].text
                if eid in defined_events:
                    rep.add(f"{name}:{line}: Event-ID {eid} doppelt")
                defined_events[eid] = name
                for key in ("title", "desc"):
                    for v in values_of(body, key, depth_only=0):
                        needed_loc.add(v.text)
                for v in values_of(body, "name", depth_only=1):
                    needed_loc.add(v.text)
                # Aufrufe innerhalb des Events (z. B. Selbstplanung) zählen als Verwendung.
                for k in range(len(body) - 4):
                    if body[k].text == "country_event" and body[k + 2].text == "{":
                        if body[k + 3].text == "id":
                            used_events.add(body[k + 5].text)
        else:
            for bname, body, _ in top_level_blocks(toks):
                if bname != "country_decisions":
                    continue
                for dname, dbody, dline in top_level_blocks(body):
                    needed_loc.add(f"{dname}_title")
                    needed_loc.add(f"{dname}_desc")
                    if not values_of(dbody, "ai", depth_only=1):
                        rep.add(f"{name}:{dline}: {dname} hat kein 'ai = no' im potential")
                for k in range(len(body) - 5):
                    if body[k].text == "country_event" and body[k + 2].text == "{" and body[k + 3].text == "id":
                        used_events.add(body[k + 5].text)
        for k in range(len(toks) - 6):
            if toks[k].text == "set_variable" and toks[k + 3].text == "which":
                set_vars.add(toks[k + 5].text)

    for eid in sorted(used_events - set(defined_events)):
        rep.add(f"Event {eid} wird aufgerufen, ist aber nirgends definiert")
    for eid in sorted(set(defined_events) - used_events):
        rep.add(f"Event {eid} ist definiert, wird aber nie aufgerufen")

    loc = load_loc(mod, rep)
    for lang, keys in loc.items():
        for key in sorted(needed_loc - set(keys)):
            rep.add(f"localisation {lang}: Schlüssel {key} fehlt")
        for key, value in keys.items():
            for var in LOC_VAR.findall(value):
                if var not in set_vars:
                    rep.add(f"localisation {lang}: {key} zeigt Variable {var}, die nie gesetzt wird")
    if len(loc) == 2:
        a, b = (set(loc[x]) for x in LANGS)
        for key in sorted(a ^ b):
            rep.add(f"localisation: Schlüssel {key} gibt es nur in einer Sprache")
    for name, toks in scripts.items():
        for k in range(len(toks) - 2):
            if toks[k].text == "log" and toks[k + 1].text == "=":
                for var in LOC_VAR.findall(toks[k + 2].text):
                    if var not in set_vars:
                        rep.add(f"{name}:{toks[k].line}: log zeigt Variable {var}, die nie gesetzt wird")
    return rep


def main(argv: list[str]) -> int:
    mod = Path(argv[1]) if len(argv) > 1 else ROOT / "build" / "run_splits"
    if not mod.is_dir():
        print(f"FEHLER: Ordner {mod} nicht gefunden. Erst tools/generate.py ausführen.", file=sys.stderr)
        return 1
    rep = validate(mod)
    if rep.errors:
        print(f"{len(rep.errors)} Fehler in {mod}:")
        for e in rep.errors:
            print(f"  - {e}")
        return 1
    print(f"OK: {mod} ohne Fehler")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
