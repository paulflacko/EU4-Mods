# Run-Splits (EU4-Mod)

Run-Splits misst Achievement-Übungsruns in Europa Universalis IV wie Speedruns: Für jeden Meilenstein eines Runs speichert der Mod, in welchem Spielmonat seit dem Start du ihn erreicht hast, und zeigt das als Split-Tabelle an.

> Mit aktivem Mod gibt es keine Steam-Achievements, auch nicht im Ironman. Run-Splits ist nur für Übungsläufe gedacht.

Der vollständige Projektplan steht in [PLAN.md](PLAN.md).

## Stand

| Phase | Inhalt | Status |
| --- | --- | --- |
| 0 | Machbarkeitstest (`phase0/`) | bereit zum Testen im Spiel |
| 1 | Grundgerüst: Profilformat, Generator, Validator, Tests | fertig, 21 Tests grün |
| 2 | Kern-Features | als Vorlagen geschrieben, wartet auf Phase-0-Ergebnis und Test im Spiel |
| 3 | Checkliste und Profile | offen, braucht drei Achievements und `achievements.txt` |
| 4 | Release v1.0 | offen |
| 5 | Tempo und Bestzeit (v1.1) | offen |

## Ordner

| Ordner | Inhalt |
| --- | --- |
| `phase0/` | Kleiner Test-Mod für die vier unsicheren Engine-Annahmen. Anleitung: [phase0/TESTPLAN.md](phase0/TESTPLAN.md) |
| `profiles/` | Run-Profile als YAML, eins je Achievement. Format: siehe `profiles/beispiel.yaml` |
| `templates/` | Vorlagen für Entscheidungen und Events |
| `tools/` | `generate.py` (Profile → Mod), `validate.py` (prüft den Mod), `profile_model.py` (Profilformat) |
| `tests/` | pytest für Generator und Validator |
| `build/` | Fertig erzeugter Mod zum Kopieren. Nicht von Hand bearbeiten |

## Mod erzeugen

```
cd run-splits
pip install -r requirements.txt
python tools/generate.py
python tools/validate.py
python -m pytest
```

`build/` liegt mit im Repo, damit du den Mod auch ohne Python ausprobieren kannst. Ein Test schlägt fehl, wenn `build/` nicht mehr zu den Profilen passt.

## Im Spiel installieren

1. `build/run_splits` **und** `build/run_splits.mod` kopieren nach `Dokumente\Paradox Interactive\Europa Universalis IV\mod\`
2. Im Launcher eine eigene Playset-Liste nur für Übungsläufe anlegen und Run-Splits aktivieren.
3. Spiel ohne Ironman starten. Alles läuft über den Reiter „Entscheidungen“:
   - **Profil wählen**, dann **Lauf starten** (geht in jedem Spielstand, auch mitten im Run als Segment-Start)
   - **Übersicht** zeigt die Splits, **Checkliste** zeigt die Bedingungen grün/rot
   - **Lauf beenden** schreibt alle Splits als `[RS]`-Zeilen in `logs\game.log`

## So funktioniert die Zeitmessung

- Ein verstecktes Event läuft alle 30 Tage und zählt `rs_months` hoch, solange ein Lauf aktiv ist.
- Jeder Meilenstein wird einmal pro Monat geprüft. Beim ersten Erfüllen wird der aktuelle Monat als Split gespeichert.
- Das Flag `rs_tick` verhindert, dass nach Beenden und schnellem Neustart zwei Zählketten parallel laufen. Folge: Beim Neustart kann der erste Monat kürzer als 30 Tage sein.
