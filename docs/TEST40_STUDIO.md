# Test40 in Unsloth Studio

**Zuerst Muse Glimmer 1.5 mit DFlash-2, danach Mistral Nano mit internem MTP.** Für den ersten Lauf genügen die normalen Studio-Einstellungen. Das Paket enthält die gemeinsame Windows-HIP-Engine für die Radeon 8060S auf gfx1151. Der separate DeepSeek-Starter und seine Engine entfallen.

[**Vollständiges Windows-ZIP**](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676/artifacts/17365173963) · [Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676) · [Prüfstand und Prüfsummen](TEST40.md) · [Test39 als Rückweg](TEST39_STUDIO.md)

## Einrichten

1. Das GitHub-Artefakt und die enthaltene Datei `Qwen4-Rulith_Portable_gfx1151_Test40-Studio.zip` vollständig in einen **neuen Ordner** entpacken. Keine alten DLLs dazumischen.
2. Die Geschwisterordner `hip` und `.kpack` beisammen lassen. In Unsloth Studio **hip** als eigene Engine wählen und den Server neu starten. Die vorhandenen Modelle bleiben an ihrem Ort.
3. Für Vergleiche einen Slot, Text ohne Projektor, Standard-Seed, K und V auf F16, Batch und physischer Batch des Zielmodells jeweils 2.048. Den bisherigen Kontext von 262.144 Positionen nur bei ausreichend freiem Speicher übernehmen. Die bisherigen Stichproben verwenden Temperatur 0,6, Top-k 20 und Top-p 0,95.
4. Zum Zurückwechseln den Server stoppen, wieder den bisherigen Engine-Ordner auswählen und neu starten. Eine Änderung am installierten Modell oder Treiber ist für den Wechsel nicht erforderlich.

## Kurze Testrunde

| Reihenfolge | Einstellung | Beobachtung |
| --- | --- | --- |
| 1 · G2 | `Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` und `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`. Nur DFlash-2, höchstens vier Vorschläge. | `Q4R_MUSE36` mit `active=1`, `Q4R_MUSE_CHAT39`, tatsächlich geprüfte Breiten in `Q4R_ROUND36` |
| 2 · G0 | Dasselbe Muse-Ziel ohne Draft | `drafted=0` und `verifies=0`. Bei passenden Promptblöcken auf `Q4R_MUSE40_PAIR_LAUNCH` achten. |
| 3 · N3 | Beide Teile von Nano MXFP4 MoE im selben Modellordner. Nur internes MTP, Minimum 0, Maximum 3. | `Q4R_AUTO35` mit `eligible=1`, `Q4R_GATE32`, `Q4R_NANO39` und `Q4R_NANO38` |
| 4 · N0 | Dasselbe Nano-Ziel ohne MTP | Neue Prompt-Token pro Sekunde und Zeit bis zum ersten Token |
| 5 · N4 | Nano wie N3 mit Maximum 4 | `requested=4 initialized=4`. Der Kurzregler kann weiterhin drei auswählen. |

Vergleiche zuerst ohne parallele GPU-Last. Pro Modell einmal einen langen, neuen Text mit wiederholten Fachbegriffen und wechselnden Zahlen eingeben. Im gleichen Chat zwei Folgefragen stellen. Danach einen deutlich früheren Abschnitt ändern und die erste Antwort nach der Änderung kontrollieren. Für den Rückvergleich Test39 mit denselben Eingaben, tatsächlichen Tokenzahlen und gleicher Reihenfolge verwenden.

## Was automatisch arbeitet

- **Muse** kann die Quantisierung einer gemeinsamen Eingabe für Gate und Up einmal ausführen. `Q4R_PREFILL40` mit `pair=1` zeigt die Einstellung. Erst `Q4R_MUSE40_PAIR_LAUNCH` belegt, dass die beiden Produkte auf diesem Weg eingereiht wurden. Fehlt der Marker, können etwa andere Blockgrößen, ein abweichender Graph oder die Gewichtsform die Ursache sein.
- **Muse und Nano** vergleichen Textpräfixe blockweise. `common` in `Q4R_PREFIX40` ist die Länge des identischen Anfangs, `reused` die tatsächlich für die Wiederverwendung ausgewählte Länge. Bei `common=-1` wurde kein direkter Vergleich durchgeführt. Die bisherige Cachelogik bleibt zuständig.
- **Bei geeigneten Draft-Anfragen** bewertet TLAR zusätzliche Vorschläge im Hintergrund. Die Daten stammen nur aus der laufenden Antwort. Der Vergleich ändert die erzeugten Token nicht. `first` zählt richtige erste Token, `prefix` die Summe richtiger Anfangstoken und `incomplete` vorzeitig beendete Vergleiche. Eine feste Seed-Vorgabe schaltet diese Messung aus.

## Gezielte Einzelversuche

Diese Schalter sind optional. Einstellungen pro Prozess setzen und danach einen neuen Server starten. Zuerst jeden Versuch einzeln gegen seine Kontrolle prüfen. Eine alte globale Einstellung kann die automatische Wahl übersteuern.

| Ziel | Kandidat | Kontrolle |
| --- | --- | --- |
| Muse Gate/Up | Automatik oder `Q4R_MUSE40_PAIR=1` | `Q4R_MUSE40_PAIR=0` |
| Muse Rückprojektion | `Q4R_MUSE40_DOWN=1` | Standard aus |
| Muse Kachelwahl | Nur `Q4R_G5_UP` oder nur `Q4R_G5_DOWN`, je 64, 96 und 128 | Beide entfernen, Paarpfad in allen Durchläufen gleich lassen |
| Muse KV-Aufbau | `Q4R_MUSE_STORE39=1` | Standard aus |
| Nano dichte Produkte | `Q4R_NANO_MMB39=gfx1151` | Standard aus |
| Nano W1 oder W2 | `Q4R_N5_MXFP4=1` oder `2`, dazu `Q4R_MOE_DESCRIPTOR_SCAN=0` und `Q4R_N5_LAYOUT=compact` | Gleiche Richtung mit `Q4R_N5_LAYOUT=rect` und zusätzlich unveränderter Standard |
| Nano W2-Deskriptoren | Bei W2 und `compact` zusätzlich `Q4R_N5B_GROUPED=1` | Gleicher W2-Versuch ohne Zusatz |
| Nano gemeinsame Sortierung | `Q4R_N5_ROUTE_REUSE=1`, danach zusätzlich `Q4R_N5_ROUTE_PACKED=1` | Zuerst beide aus, danach nur gemeinsame Sortierung |
| Nano drei Zustandsupdates | `Q4R_NANO_GDP40=gfx1151` | Standard aus |
| Präfix und TLAR | Jeweilige Automatik | Einzeln `Q4R_PREFIX40=0` oder `Q4R_TLAR40=0` |

**Diagnose getrennt messen.** `Q4R_N5_TRACE=1`, `Q4R_N5_ROUTE_TRACE=1`, `Q4R_GDP40_TRACE=1` und `Q4R_GPU_TRACE39=1` sind für gesonderte Läufe gedacht. Bei Graphaufzeichnung entspricht die Zahl der Host-Aufrufe nicht der Zahl der GPU-Wiederholungen. Ein Gerätedruck des GDP-Kernels belegt die Ausführung, aber keine Ergebnisgleichheit. Der normale Vergleich benötigt keine dieser Einstellungen.

## Was als Ergebnis zählt

Zuerst die Greedy-Ausgabe bei Temperatur 0 sowie Abbruch und Wiederaufnahme prüfen. Jede Abweichung zum Zielmodell vor einem Geschwindigkeitsvergleich untersuchen. Für eine Freigabe der HIP-Varianten sind außerdem direkte Tensorvergleiche einschließlich Randgrößen, Prüfen auf GPU-Fehler, Graph-Wiederholung und Speicherbedarf erforderlich.

Dann je mindestens drei abwechselnde Läufe pro Einstellung. Modellladen, kalte Verarbeitung neuer Token, Cache-Treffer, Zeit bis zum ersten Token und Generierung getrennt ausweisen. Bei der Generierung zählt das erste Token zur Promptphase. Erst nach den Einzelmessungen parallele Last prüfen. [Messprotokoll](BENCHMARK_PROTOCOL.md)

Für die Entwicklung liest [evidence40.py](../verification/analysis40/evidence40.py) eine einzelne Prozessdatei. `exclude_timing40` markiert unvollständige, widersprüchliche oder diagnostische Läufe. Der Auswerter übernimmt nur bekannte Messfelder und feste Kategorien. Keine privaten Rohprotokolle, Eingaben oder lokalen Pfade in Git ablegen.
