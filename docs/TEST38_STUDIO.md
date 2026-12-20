# Test38 in Unsloth Studio

20. Dezember 2026 · [Windows-ZIP für die Radeon 8060S](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50553874275/artifacts/17336557282) · [Prüfprotokoll und Hashes](TEST38.md) · [Ergebnisse und Lastkorrektur aus Test38](TEST38_RESULTS.md) · [Messwerte aus Test37](TEST37_RESULTS.md)

**Zuerst G2 und N3 mit Folgefragen ausprobieren.** Damit sieht man am schnellsten, welche neuen Pfade auf dem Gerät tatsächlich laufen. Für eine erste Funktionsprüfung reicht der normale Studio-Start. Alle regulären Verbesserungen werden automatisch ausgewählt. Die zusätzliche Phasenmessung bleibt bei Geschwindigkeitsvergleichen aus. Falls der Download fehlt, bei GitHub anmelden und im [Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50553874275) das Artefakt `Test38-Studio-gfx1151` auswählen.

## Start

1. Beide ZIP-Ebenen entpacken. Das innere Archiv heißt `Qwen4-Rulith_Portable_gfx1151_Test38-Studio.zip`. Die Verzeichnisse `hip`, `.kpack` und `ds41` in einem frischen Ordner zusammenlassen. In Studio dessen **hip** auswählen. Das [Test37-Verzeichnis](TEST37_STUDIO.md) für Vergleiche behalten.
2. Einen Slot, Standard-Seed, Text ohne Projektor, K und V auf F16 sowie Batch und physischer Batch des Zielmodells jeweils 2.048. Pro Modell identische Vorlage, Kontextbelegung, Sampling und Antwortlänge verwenden. Nach Änderung der Ladeoptionen neu laden.
3. Pro Prozess Startmeldungen und die abschließenden Zeilen jeder Anfrage sichern. Private Inhalte und lokale Pfade vor einer Weitergabe entfernen.

## Läufe

| Lauf | Einstellung | Kontrolle |
| --- | --- | --- |
| G0 | Original `Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` ohne Draft | Ausgabe und Folgefrage plausibel. `drafted=0`, `verifies=0`. |
| **G2** | Dasselbe Modell mit `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`. Nur DFlash-2, Maximum vier Vorschläge. | `Q4R_MUSE36 ... active=1`, `Q4R_MUSE38_LIMIT`, `Q4R_MUSE35 block_rows`, `Q4R_ROUND36 source=dflash2`. |
| N0 | Nano MXFP4 MoE wie in Test37, beide Teile im selben Ordner, MTP aus | `n_batch=2048` und `n_ubatch=2048` prüfen. |
| **N3** | Dasselbe Nano, nur eingebautes MTP, Minimum 0 und Maximum 3 | `Q4R_AUTO35 ... eligible=1`, `Q4R_GATE32 ... lookup=1`, `Q4R_NANO38 enabled=1`. |
| N4 | Nano wie N3, Maximum 4 einmal setzen | Vor der langen Messung muss `requested=4 initialized=4` sichtbar sein. `effective=3 wide=0` ist beim kurzen Regler zulässig. |

In der ersten Serie waren bei Muse trotz Maximum vier oder sechs beide wirksamen Grenzen auf drei gesetzt. Für einen echten Vierervergleich bei gleichem Fünferblock müssen auch `runtime` und `table` mindestens vier erlauben. Die ausgeführte Breite an den Rundenzählern prüfen. Für Messungen unter paralleler Last die Zeitabschnitte des zweiten Modells getrennt erfassen.

Bei Muse zählt eine Angabe in **Vorschlägen** den Anker nicht mit. Vier Vorschläge ergeben einen Block mit fünf Zeilen. Eine Angabe in **Blockzeilen** schließt den Anker ein. Test38 kann bei niedrigerer Prüfgrenze den ungenutzten Teil der Ausgabeprojektion weglassen. Es ändert keine vom Nutzer gesetzte Obergrenze.

| Beobachtung | Bedeutung |
| --- | --- |
| `chosen=4` und `source=dflash2 width=4` | Vier Vorschläge erreichen tatsächlich die Prüfung. |
| `chosen=3`, `Q4R_MUSE38_PREFIX rows=5 projected=3 omitted=1` | Der Decoder behält fünf Zeilen. Drei Ausgaben werden projiziert, eine zusätzliche Projektion entfällt neben dem Anker. |
| `runtime=3` oder `table=3` | Eine Laufzeitgrenze oder die Slot-Tabelle begrenzt die Verifikation. `2147483647` steht für ein nicht gesetztes Limit. |
| `Q4R_MAX38 count=2 first=4 last=3 conflict=1 ... parsed=3` | Der Parser hat zwei verschiedene Werte erhalten. Der letzte gilt regulär. Doppelte Zusatzoptionen entfernen, falls in Studio sichtbar. Bei unverändertem `initialized=3` als weiteren N3-Lauf protokollieren. |
| `Q4R_NANO38 reset=1 prior=1 widths=2` | Zwei frühere Laufzeitwerte wurden als schwach gewichtete Startwerte zugelassen. Bei `widths=0` wurde keiner übernommen. |
| `Q4R_LEX38` und `Q4R_CHAT37` | Größe und erste Suchzeit, anschließend Treffer, Prüfrunden und angenommene Token. Die tatsächlichen Übernahmen stehen in `lex_keep` und `phrase_keep`. |

## Gezielt das Chat-Lexikon testen

Für N3 einen zusammenhängenden Text von etwa 12–16K Token mit wiederholten Fachbegriffen und variierenden Zahlen oder Namen verwenden. Einige wiederkehrende Formulierungen weit vorne platzieren. Zwei Folgefragen mit unverändertem Chat stellen. Anschließend eine Aufgabe mit wenig Wiederholung in einem neuen Chat testen. Ein reiner Kopiertest bevorzugt die bestehende exakte Suche. Eine veränderte Chat-Vorlage oder entfernte frühere Ausgaben können die Übernahme der Zeitwerte verhindern.

Für den Vergleich des Lexikons N3 aus Test37 und N3 aus Test38 bei gleicher Eingabe abwechseln. Das misst das gesamte Update einschließlich des Reglers. Für eine saubere Einzelmessung der Quellen siehe [Entwicklerschalter](TEST38.md). N0 gegen N3 misst das gesamte MTP-Verfahren.

## Zeitmessung und Rückweg

Kalten Prefill nur bei `cached=0` vergleichen. 2K, 8K und etwa 25K getrennt messen. Wiederverwendete Präfixe und Folgeantworten getrennt auswerten. Vor einer belastbaren Aussage einen Warmlauf und mindestens drei abwechselnde Paare messen. Median und Streuung für Prefill, Zeit bis zur ersten sichtbaren Ausgabe, Decode und gesamte Antwortzeit festhalten. Zusätzlich auf Qualität, Ende der Ausgabe, Wiederholungen und Fortsetzung nach Abbruch achten.

Bei Fehlern den ersten Fehler mit der betroffenen Konfiguration sichern und in Studio wieder `hip` aus Test37 auswählen. Die Stock-Engine bleibt verfügbar. Für die normalen Läufe sind keine Installation, Skripte oder Umgebungsvariablen erforderlich.
