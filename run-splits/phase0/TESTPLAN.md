# Phase 0: Machbarkeitstest

Dauer: etwa 15 Minuten. Ziel: vier Engine-Annahmen prüfen, auf denen der ganze Mod aufbaut.

## Installieren

1. Den Ordner `run_splits_test` **und** die Datei `run_splits_test.mod` kopieren nach
   `Dokumente\Paradox Interactive\Europa Universalis IV\mod\`
2. Launcher starten, eine neue Playset-Liste nur mit „Run-Splits Phase-0-Test“ anlegen.
3. Neues Spiel **ohne Ironman** starten, beliebiges Land.

## Test

Die Entscheidungen findest du im Reiter „Entscheidungen“ (Missionen und Entscheidungen).

| Nr. | Was du tust | Was passieren soll | Ergebnis |
| --- | --- | --- | --- |
| 1 | „RS-Test: Start“ anklicken, Spiel 3 Monate laufen lassen | – | |
| 2 | „RS-Test: Zähler zeigen“ anklicken | Event zeigt „Monate seit Start: 3“ (eine Zahl, kein Platzhaltertext) | |
| 3 | Speichern, Spiel komplett beenden, neu laden, 2 Monate laufen lassen, wieder „Zähler zeigen“ | Zähler steht bei 5, ist also nach dem Laden weitergelaufen | |
| 4 | Maus über „RS-Test: Checkliste“ halten | Jede der 3 Bedingungen (Städte, Stabilität, Verwaltungstechnik) ist einzeln grün oder rot | |
| 5 | „RS-Test: Stop“ anklicken | – | |
| 6 | `Dokumente\Paradox Interactive\Europa Universalis IV\logs\game.log` öffnen, nach `[RS]` suchen | Zeilen wie „[RS] Monat 3 für Frankreich“, also mit eingesetzter Zahl und Landesname | |

## Zurückschicken

- Die Ergebnis-Spalte (ok / nicht ok, bei „nicht ok“ was stattdessen kam)
- `logs\game.log` und `logs\error.log`
- Die Datei `common\achievements.txt` aus dem Spielordner (Steam: Rechtsklick auf EU4 → Verwalten → Lokale Dateien durchsuchen). Falls es sie dort nicht gibt, bitte kurz Bescheid geben.
- Deine EU4-Version (unten links im Hauptmenü)
