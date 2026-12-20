# Test42 für Muse, Flash Next und Nano

[**Vollständiges Windows-ZIP für gfx1151**](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50641818983/artifacts/17373624723) · [Windows-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50641818983) · [Build-Commit](https://github.com/Griggelor/Qwen4-Rulith/commit/ac42b28617cc1ddce620f0a044c2c3b700a551ab)

Experiment für Unsloth Studio unter Windows x64. Windows-Bau, synthetische CPU-Tests und unabhängige Downloadprüfung bestanden. Die [ersten Gerätedaten auf der Radeon 8060S](TEST42_RESULTS.md) zeigen das Wörterbuch bei allen drei Modellfamilien. Numerische Parität und kontrollierte Geschwindigkeitsvergleiche sind offen. [Test41](TEST41.md) bleibt zum Vergleich erhalten.

[Quantisierung](TEST42_QUANT.md) · [Gate und Up bei der Ausgabe](TEST42_MUSE.md) · [Große Prefill-Blöcke](TEST42_PANEL.md) · [Draft-Regler und 30 % Annahme](TEST42_DRAFT.md) · [Wörterbuch](TEST42_COPY.md)

## Was automatisch läuft

- **Muse Glimmer 1.5** mit INT4 und passendem DFlash-2 teilt die Eingabequantisierung von Gate und Up bei zwei bis acht passenden Prüfzeilen. Bei passenden Restblöcken im Prefill greift jetzt ebenfalls die bisherige gemeinsame Quantisierung. Der neue Regler bewertet die ausgegebenen Token pro Zeit und untersucht bei starkem Ertragsverlust eine kürzere Tiefe.
- **Muse, Flash Next und Nano** erhalten bei geeigneten Anfragen längere exakte Treffer und fortlaufend überprüfte Kopien. Die maximale Länge bleibt durch Studio, Modell, Batch, verfügbare Rücksetzpositionen und Restbudget begrenzt. Bis zu sieben Positionen bei Muse und Flash Next, bis zu fünf bei Nano. Text um Bilder bleibt bei Flash durch Sperrpositionen getrennt. Das Zielmodell verifiziert die Vorschläge weiterhin selbst.
- **Das vorhandene Modellpaar beibehalten.** Ein Qualitäts- oder Tempovorteil eines anderen Gewichtsformats ist auf dieser Maschine offen. Zum früheren Vergleich dienen die [Test40-Messungen](TEST40_RESULTS.md). Beim ähnlichen ersten Kurzauftrag lagen die aktiven Zeiten bei 37,98 Sekunden für Flash und 76,04 bzw. 88,47 Sekunden für Muse. Die Ausgabelängen unterscheiden sich.

## In Studio ausprobieren

1. Beide ZIP-Ebenen in einen neuen Ordner entpacken. `hip` und `.kpack` bleiben nebeneinander. In Unsloth Studio `hip` als eigene Engine wählen und den Server neu starten. Das Paket enthält eine HIP-Engine ohne separaten DeepSeek-Starter.
2. Zuerst dasselbe INT4-Ziel und DFlash-2 wie bei Test40 verwenden. Ein Slot, Text ohne Projektor, Standard-Seed, K und V F16, Batch und physischer Batch 2.048. Für die Vergleichsmessung Sampling, Kontext, Offload und Aufgabenfolge beibehalten. Danach Nano mit internem MTP und Flash Next mit passendem MTP-Kopf sowie bei Bedarf seinem bisherigen Projektor. [Bestehende Einstellungen](TEST40_STUDIO.md) und [Flash-Prüfung](TEST41.md).
3. Zuerst ohne manuelle Schalter testen. Pro Modell den frischen ersten Prompt und zwei Folgefragen messen, dann einen früheren Abschnitt bearbeiten. Bei Flash auch Text vor und nach Bildern prüfen. Dasselbe mit Test41 in wechselnder Reihenfolge mindestens dreimal durchführen. Ausgabequalität, Prompt- und Antwortlänge, kalten Prefill, Zeit bis zur ersten Ausgabe, Decode und gesamte Aktivzeit getrennt vergleichen.
4. `Q4R_COPY42` zeigt die tatsächliche Obergrenze `cap` und mit `wide` die Zahl verifizierter breiter Kopien. `Q4R_ROUND36` trennt die Quellen und Breiten. In den letzten Gerätesitzungen war die effektive Grenze drei, auch bei geladenem Maximum vier. `Q4R_DRAFT42` belegt die Reglerwahl. `Q4R_MUSE42_VERIFY_LAUNCH` und `Q4R_MUSE42_TAIL_LAUNCH` zeigen die eingereihten HIP-Pfade. Ein Schalter allein belegt keine Ausführung.

## Getrennte Kontrollen

Optionale Umgebungswerte vor dem Start setzen und den Serverprozess vollständig neu starten. Je Vergleich nur eine Variable ändern. Kein Skript für den normalen Studio-Betrieb erforderlich.

| Schalter | Verhalten |
| --- | --- |
| `Q4R_COPY42=0` | Längere exakte Suche und Fortsetzungen ausschalten. Der bisherige Wörterbuchpfad bleibt verfügbar. |
| `Q4R_DRAFT42=0` | Vorheriger Muse-Regler. Ein Vergleich ohne DFlash-2 ist ein gesonderter Lauf. |
| `Q4R_MUSE42_VERIFY=0` | Ursprüngliche Prüfung. Standard im passenden Profil ist 1 mit gemeinsam gepacktem Eingang. |
| `Q4R_MUSE42_TAIL=0` | Bisherige Prefill-Breiten für Gate und Up. |
| `Q4R_MUSE42_VERIFY=2` oder `3` | Optionaler Doppelkernel. Modus 3 bildet die beiden ganzzahligen Q8-Teilsummen pro Lane einmal für alle Ausgabezeilen. Vor Zeitmessungen beide Ergebnisse mit `Q4R_MUSE42_CHECK=1` ohne Graphaufnahme abgleichen. |
| `Q4R_MUSE42_PREFILL=1` | Optionaler Versuch für volle Blöcke mit gemeinsamer Aktivierungskachel. `Q4R_G5_UP` vollständig weglassen. Vor Zeitmessungen ohne Graphaufnahme mit `Q4R_MUSE42_PREFILL_CHECK=1` prüfen. |

Für die optionalen Kernel zuerst numerische Diagnose und Endausgabe vergleichen. Bei ausgelassenem Vergleich oder fehlendem Startmarker ist der jeweilige Versuch offen. Kontrollläufe mit Prüfschaltern enthalten zusätzliche Synchronisation und dürfen nicht als Zeitmessung eingehen. Bei Fehlern zur bisherigen Engine zurückwechseln.

## Evidenz

Der Aufbau beginnt beim geprüften [Test41-Stand](https://github.com/Griggelor/Qwen4-Rulith/commit/ddc44ab962ce7ec043c3e90be7af1a2e6fc7821e). Die 84 Eingabedateien werden einzeln geprüft. Die 12 Änderungen ergeben 88 erfasste Quellen. [Lokale Prüfungen und Auswertung](../verification/analysis42/README.md) mit 29 Parser-Tests, allen sechs historischen Sitzungen, 13.026 zufälligen Textspannen, 17.920 Prüfungen der Verifikation, 29.120 vorberechneten Summen und 14.336 simulierten Threadabläufen des Prefill-Kernels bestanden. Reale Studio-Messungen liegen inzwischen vor. Die numerische GPU-Parität ist weiterhin offen.

## Geprüfter Download

| Datei | Byte | SHA-256 |
| --- | ---: | --- |
| GitHub-Artefakt `Test42-Studio-gfx1151.zip` | 150.637.229 | `d05c9e7561c1c5224107b5c4faa69d235360b9809f1f869ee330fa59f78053ea` |
| Darin `Qwen4-Rulith_Portable_gfx1151_Test42-Studio.zip` | 150.637.021 | `06caf515ddcff0462db50e9590c449df1119a147190b5c7d177718462a2bdb3e` |

GitHub nennt als Ablaufdatum den 19. Januar 2027. Für den Download kann eine GitHub-Anmeldung nötig sein. Maßgeblich ist der oben verlinkte Lauf mit dem finalen Regler. Die früheren Test42-Läufe sind Zwischenstände.

Die [Windows-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50641818983) umfasst 50 Launcherfälle, lokale Abhängigkeiten, HTTP-Tests mit kleinen synthetischen Modellen, Prüfung eines unpassenden Drafts sowie eine Kontrolle mit deaktivierten Erweiterungen. Die kleine DFlash-2-Umgebung verwendet höchstens drei vorgeschlagene Token. Der [separate Downloadabgleich](../verification/analysis42/portable.py) bestätigt 330 Archiveinträge einschließlich Manifest, 23 x64-Programme und Bibliotheken, 37 Funktionsmarker und beide unveränderten Kerneldateien. Der Windows-Bau prüfte 4.275 lokal importierte Symbole. Die 88 erfassten Quelldateien und die Zwischeninventare von Test41 und Test42 wurden mit den Windows-Zeilenenden reproduziert. Das Paket enthält keine separate DeepSeek-Engine.
