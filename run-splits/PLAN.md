# Projektplan Run-Splits

Ausführliche Fassung mit Diagramm: https://claude.ai/artifact/4L7mm5ruCQH4Fzhi5Hdkgc

## Idee

Run-Splits misst Achievement-Übungsruns wie Speedruns. Du wählst ein Run-Profil, startest den Run (auch mitten im Spielstand als Segment-Start), der Mod prüft jeden Monat die Meilensteine und speichert für jeden den Monat seit Start. Eine Übersicht zeigt die Split-Tabelle und eine Checkliste der Achievement-Bedingungen, die die Engine selbst grün oder rot färbt.

Bestehende EU4-Mods sind Cheat-Menüs (Catus Cheats, K. Cheats) oder schalten Achievements ohne Ironman frei (veraltet, Version 1.21). Zwischenzeiten im Spiel bietet keiner.

## Umfang

| Feature | Version |
| --- | --- |
| Profil wählen, Run-Start, Segment-Start, Lauf beenden | 1.0 |
| Monatlicher Zähler, Meilenstein-Prüfung, Splits speichern | 1.0 |
| Meilenstein-Meldung (abschaltbar), Übersicht, Abschluss-Event | 1.0 |
| Bedingungs-Checkliste aus achievements.txt | 1.0 |
| Texte Deutsch und Englisch | 1.0 |
| Zielzeiten mit Vorsprung/Rückstand | 1.1 |
| Bestzeit-Import aus game.log | 1.1 |

Bewusst nicht enthalten: eigene Fenster/Grafiken, Achievements freischalten, Eingriffe ins Spiel, tagesgenaue Zeiten, Änderungen an Original-Dateien.

## Architektur

- Profile als YAML in `profiles/`, ein Python-Generator (`tools/generate.py`, Jinja2) erzeugt daraus den Mod in `build/run_splits/`. Mod-Dateien werden nie von Hand bearbeitet.
- `tools/validate.py` prüft Klammern, Event-IDs, Textschlüssel in beiden Sprachen, UTF-8 mit BOM, eindeutige IDs.
- Zeit: verstecktes Event plant sich alle 30 Tage neu ein und erhöht die Variable `rs_months`.
- Meilenstein: Flag `rs_done_<profil>_<m>`, Split per `set_variable = { which = rs_split_<m> which = rs_months }`.
- Anzeige über `[Root.rs_split_<m>.GetValue]`, Checkliste im `allow`-Block einer Entscheidung.
- Alles nur für den Spieler (`ai = no`), Präfix `rs_`, keine Original-Dateien überschrieben.
- Achtung: `on_actions` werden in EU4 nicht zusammengeführt, eine eigene `on_startup`-Datei könnte andere Mods überschreiben. Deshalb verlässt sich der Mod darauf, dass geplante Events im Spielstand gespeichert werden (Phase-0-Test 3).

## Phasen

| Phase | Inhalt | Abnahme |
| --- | --- | --- |
| 0 | Machbarkeitstest: Zähler, Variablen-Anzeige, log, Checkliste, achievements.txt | P bestätigt alle Punkte im Spiel |
| 1 | Grundgerüst: Profilformat, Generator, Validator, pytest | Build lädt, error.log ohne `rs_`-Zeilen |
| 2 | Kern-Features | Testlauf: Splits stimmen, Neuladen verliert nichts |
| 3 | Checkliste und drei Profile | Checkliste färbt sich richtig |
| 4 | Release v1.0: README, Workshop, GitHub-Release | Mod über Workshop lädt fehlerfrei |
| 5 | Tempo und Bestzeit (v1.1) | Import übernimmt bessere Zeiten |

## Risiken

| Risiko | Ersatzlösung |
| --- | --- |
| `GetValue` in Texten geht nicht | Zeiten über Flags je Monatsbereich anzeigen |
| `log` setzt keine Variablen ein | Zielzeiten von Hand ins Profil |
| achievements.txt anders als gedacht | Bedingungen von Hand ins Profil |
| Zähler läuft nach Laden nicht weiter | Neustart-Entscheidung „Zähler fortsetzen“ |
| Spiel-Update ändert Trigger | Validator warnt bei unbekannten Triggern |
| Beenden + Neustart startet zweite Zählkette | Flag `rs_tick` mit Zeitstempel blockt den zweiten Tick (in Phase 2 im Spiel prüfen) |

## Was P beisteuert

- EU4-Version
- `common/achievements.txt`
- Drei Achievements für die ersten Profile
- Tests im Spiel mit game.log und error.log
