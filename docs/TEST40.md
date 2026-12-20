# Test40 · Muse Glimmer 1.5 und Mistral Nano

20. Dezember 2026 · [**Windows-ZIP für gfx1151**](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676/artifacts/17365173963) · [Studio-Anleitung](TEST40_STUDIO.md) · [Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676)

Der neue Windows-Kandidat für Unsloth Studio auf gfx1151 enthält nur die HIP-Engine. Test39 bleibt als [Vergleich und Rückweg](TEST39_STUDIO.md) erhalten. Für weitere Modelle ist keine aktive Entwicklung vorgesehen.

**Windows-Bau, synthetische CPU-Tests und unabhängige ZIP-Prüfung bestanden.** Das Paket ist experimentell. Messungen mit echten Gewichten auf der Radeon 8060S fehlen.

## Download prüfen

Das GitHub-Artefakt `Test40-Studio-gfx1151` aus diesem [Build-Commit](https://github.com/Griggelor/Qwen4-Rulith/commit/46d483c7145bb14ca8613cf7b1de06c3a350d1e3) gehört zu Lauf `50622332676`. Der frühere Integrationslauf enthält weniger Funktionen. GitHub nennt den 19. Januar 2027 als Ablaufdatum des vollständigen Downloads.

| Datei | Byte | SHA-256 |
| --- | ---: | --- |
| GitHub-Artefakt `Test40-Studio-gfx1151.zip` | 150.564.618 | `37e0b8f71315b14bc210cdbff91691f04b4aafbb8a649cc45032ad6f3410703c` |
| Enthaltene `Qwen4-Rulith_Portable_gfx1151_Test40-Studio.zip` | 150.564.410 | `792cc88fd62e781c3ae91cfaf4c1d44bfc496efa2076798077629d0b47de58e3` |

Der Download ist gegenüber Test39 um 42,1 Prozent kleiner. Entpackt belegen die 328 Dateien 419.204.877 Byte. Die 273 Dateien unter `ds41/` und die Modellumschaltung im Starter sind entfallen. Die bereits vorhandenen Lizenzbelege und beide Kernelpakete blieben bytegleich.

## Umsetzung

1. [Muse](TEST40_MUSE.md) hat Vorrang. Zwei benachbarte Projektionen können dieselbe quantisierte Eingabe verwenden. Die Auswahl der Kachelbreite und die [direkte Quantisierung nach SwiGLU](TEST40_DOWN.md) lassen sich getrennt prüfen.
2. [Nano](TEST40_EXPERTS.md) erhält alternative MXFP4-Expertenpfade, [gemeinsame Sortierung](TEST40_ROUTES.md) und einen getrennten Versuch für [drei aufeinanderfolgende Zustandsupdates](TEST40_GDP.md).
3. Für beide Modelle vergleicht der Server Textpräfixe blockweise und prüft auf Tokenebene exakt bis zur ersten Abweichung. Der bisherige Cache bleibt für die Wiederverwendung maßgeblich. Eine [TLAR-Schattenmessung](TEST40_TLAR.md) wertet Vorschläge gegen bestätigte Ausgabetoken aus. Sie verändert weder Sampling noch Verifikation.

## Stand der Versuche

| Bereich | Standard | Was sich damit prüfen lässt |
| --- | --- | --- |
| Muse Gate und Up | Automatisch bei passendem lokalen Muse-Textmodell, GPU-Offload und einem Slot | Gemeinsame Q8_1-Eingabe für zwei gewöhnliche Q4_K-Produkte |
| Muse G5 und direkte Rückprojektion | Aus | Kachelbreite getrennt pro Richtung, Wegfall eines materialisierten SwiGLU-Ergebnisses |
| Nano N5 | Aus | Gleich breite kompakte und rechteckige Kacheln, gruppierte W2-Deskriptoren, gemeinsame Sortierung, durchgängig sortierte Zwischenzeilen |
| Nano N6 | Aus | Drei geordnete Zustandsupdates pro Token, belegte und leere Spalten getrennt behandeln |
| Präfix | Automatisch im Textprofil beider Modelle | Exakter Abgleich bis zum ersten Unterschied. Cache und Rücksetzlogik bleiben erhalten. |
| TLAR | Automatische Beobachtung geeigneter Chat-Anfragen mit aktivem Draft | Zusätzliche Treffer, Fehlvorschläge und Suchkosten ohne Eingriff in die Tokenwahl |

Die [Studio-Anleitung](TEST40_STUDIO.md) führt durch den ersten Lauf und alle Einzelvergleiche. Für neue GPU-Pfade gelten [die bisherigen Mess- und Abnahmekriterien](BENCHMARK_PROTOCOL.md). Ein Schalter belegt keine tatsächliche Ausführung.

## Reproduzierbare Prüfung

Der [Windows-Workflow](../.github/workflows/test40.yml) rekonstruiert den [festgelegten Quellstand](../source-lock.json). Alle 74 erfassten Test39-Dateien stimmen mit dem bisherigen Paket überein. [Das Staging](../research/test40/stage.py) begrenzt die Änderungen auf 14 Pfade und erfasst danach 83 Quelldateien. [Paketaufbau und Prüfverfahren](TEST40_PORTABLE.md).

| Prüfung | Ergebnis |
| --- | --- |
| [Windows x64 HIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676/job/156202558596) | PASS. Alle 19 gemeldeten Schritte erfolgreich, einschließlich des neuen HIP-Backends und des HIP-Starters. |
| CPU-Tests der Server | PASS. Nano mit und ohne eingebauten Draft. Muse mit Produktionsvertrag und inkompatiblem Draft, zusätzlich isoliertes kleines DFlash-2-Paar mit Annahme, Ablehnung, Greedy-Vergleich, festem Seed, Sampling sowie ein- und ausgeschaltetem Präfixvergleich und TLAR. Die gelockerte Testbibliothek fehlt im ZIP. |
| [Unabhängiger Archivvergleich](../verification/analysis40/portable.py) | PASS. 328 Dateien, alle 83 Quellnachweise, 25 binäre Diagnosekennungen, 23 x64-Programme und Bibliotheken. Die Windows-Prüfung erfasste 4.275 lokale Importsymbole und 50 Profilfälle. |
| Host mit C++17 und Python | PASS. 16 Tests zu den Auswahlbedingungen, Speichergrenzen, Abbildungen und Quelländerungen. Weitere C++-Programme prüfen 28.759 Präfixfälle, TLAR einschließlich Ringüberlauf und die Zustandsreferenz bis 2.048 Token. |
| Simulierter Muse-Quantisierer | PASS. Direkte und getrennte Verarbeitung von 39.936 Eingangswerten erzeugten identische 44.928 Byte. [Testumfang und Grenzen](TEST40_DOWN.md). |
| Simulierter Nano-Kernel | PASS. Sechs Spalten und 96 Updates einschließlich nichtleerer oberer Zustandsspalten und versetzter Zustandszeilen. [Testumfang und Grenzen](TEST40_GDP.md). |
| Logauswertung | PASS. 32 Tests über die Auswerter von Test36 bis Test40. [Auswertung für einen einzelnen Prozess](../verification/analysis40/evidence40.py). |
| Radeon 8060S, echte Gewichte und Unsloth Studio | NOT_RUN. Keine Aussage über erreichte Tokenraten, Gerätespeicher oder Modellqualität. |

Zusätzlich zum Windows-Workflow lassen sich die beiden Simulationen auf einem Linux-Host mit C++20, GCC und einem vollständig gestagten Quellbaum ausführen.

```bash
python3 verification/analysis40/muse_warp.py work/rulith/src/llama.cpp
g++ -std=c++20 -O2 -pthread -ffp-contract=off -fsanitize=undefined -fno-sanitize-recover=all verification/analysis40/gdp_warp.cpp -o work/gdp_warp
./work/gdp_warp
python3 -m unittest discover -s verification/analysis40
```
