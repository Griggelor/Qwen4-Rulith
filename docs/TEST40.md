# Test40 · Muse Glimmer 1.5 und Mistral Nano

Der neue Windows-Kandidat für Unsloth Studio auf gfx1151 enthält nur die HIP-Engine. Test39 bleibt als [Vergleich und Rückweg](TEST39_STUDIO.md) erhalten. Für weitere Modelle ist keine aktive Entwicklung vorgesehen.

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
