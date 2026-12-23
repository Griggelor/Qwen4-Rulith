# Test63 Nano Complete R5 · Wertebereich im Bildencoder

[Einrichtung](START_HERE.md) · [R4-Gerätelog in Zahlen](FIELD63R4.md) · [Prüfprotokoll](../verification/test63/README.md) · [Roadmap](ROADMAP.md)

[Feldlauf mit R5](FIELD63R5.md) erfolgreich. Der CPU-Zweitversuch rettete das dritte Bild. Für genau diese Projektion bleibt der GPU-Fehler offen.

## Warum R4 abbrach

Bild 1 enthielt auf ROCm eine vollständig ungültige Zeile. Die CPU verarbeitete den identischen Eingang korrekt, dann auch das zweite Bild. Bei Bild 3 meldete sie 3.072 NaN in Zeile 449. Das war vor dem ersten generierten Token. Der Server erkannte die Störung und verwarf den Slot. Die für die Wiederholung verwendete CPU-Implementierung behielt eine numerische Schwachstelle des F16-Pfads.

Ein Beispiel aus den neuen Tests erklärt die Größenordnung. Die letzte Aktivierung erreicht rund 147.456. Die nächste Matrix hat kleine Gewichte. Ihr korrektes Ergebnis liegt bei rund 9.216. Auf dem alten CPU-Pfad wird die Aktivierung vor der Multiplikation passend zu den Gewichten auf F16 verkleinert. Dabei wird bereits ein Betrag ab 65.520 bei Rundung zur nächsten darstellbaren Zahl zu Unendlich. Der größte endliche F16-Wert beträgt 65.504. Bei der weiteren Verarbeitung kann dann eine komplette Bildzeile zu NaN werden. Die FP32-Referenz und die R5-Rechnung erhalten das endliche Ergebnis.

### Quellen und Geltungsbereich

- Die [ursprüngliche Pixtral-Implementierung](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/tools/mtmd/models/pixtral.cpp) nutzt die allgemeine Matrixmultiplikation aus [clip.cpp](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/tools/mtmd/clip.cpp). Beim CPU-Kernel bestimmen die Gewichte den Typ der gepackten Aktivierung. Siehe [ggml-cpu.c](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cpu/ggml-cpu.c) und die Windows-Gegenversuche unten.
- [llama.cpp #34436](https://github.com/ggml-org/llama.cpp/pull/34436) beschreibt einen Überlauf im letzten Pixtral-Block bei LightOnOCR auf CUDA. Der [Upstream-Fix](https://github.com/ggml-org/llama.cpp/commit/e1c548b6be9366e4186d13419877fcdf4cf3e9aa) fordert BF16 als Mindestbereich an. Andere Modelle und Backends sind separat zu prüfen.
- [R5-Overlay](../verification/test63/r5/stage_r5.py) legt die drei verwendeten Quellstände fest. Für Pixtral mit Patch-Merger 2, Breite 2.048, Ausgabe 3.072 und 30 Ebenen sowie den expliziten kleinen Testaufbau fordert R5 bei linearen Projektionen den BF16-Bereich an. Bei FFN-Abwärtsprojektionen und der zweiten Projektormatrix werden F16-Gewichte während der Rechnung verlustfrei auf F32 erweitert und F32 angefordert. Das schützt auch den CPU-Pfad, wo ein reiner Akkumulationshinweis das Packen der Eingabe in F16 nicht verhindern würde. Die Dateien auf der Platte bleiben unverändert. Tatsächliche GPU-Kernelwahl, Kosten und Qualität müssen am Gerät geprüft werden.
- Ein zweiter Fehler betrifft das Bildtrennzeichen. Der alte Graph multiplizierte einen uninitialisierten Puffer mit null. Vorhandene NaN können diese Operation überleben. R5 wiederholt direkt die gelernte Trennzeile. Dieser kleine Eingriff gilt für den gemeinsamen Pixtral-Graphen einschließlich LightOnOCR. Der [separate Test](../verification/test63/r5/test_break.py) prüft 832 Bildzeilen und 25 Trennzeilen mit 3.072 Werten je Zeile. Das belegt einen unabhängigen Defekt bei vorbelastetem Speicher. Er erklärt die beiden beobachteten Zeilen bei üblichem Raster nicht.

## Reproduktion mit endlichen Eingaben

Der [Gegenversuch](../verification/test63/r5/overflow_http.py) startet die unveränderte R4-EXE und die R5-Variante als HTTP-Server. Er verwendet künstliche PNGs mit einer hellen Patchgruppe und ansonsten dunkler Fläche. Die Positionen 3 und 449 sind absichtlich vorgegeben. Die 857 Zeilen ergeben sich aus 32 × 26 Gruppen und 25 Trennzeichen. Form und Breite des kleinen Testmodells weichen vom echten Modell ab. Bilder und Gewichte enthalten ausschließlich endliche Werte. Die Varianten unterscheiden sich beim alten Server nur im Speichertyp der Abwärtsmatrix. Ihr Eintrag 2⁻¹⁰ ist in beiden Typen exakt darstellbar.

| Kontrollierter Fall | R4 auf CPU | R5 auf CPU |
|---|---|---|
| Große Aktivierung bei Zeile 3 | F16 ergibt 128 NaN in genau dieser Zeile, F32 gültig | 109.696 Werte mit der F32-Referenz verglichen, maximale absolute Abweichung 0 |
| Große Aktivierung bei Zeile 449 | F16 ergibt 128 NaN in genau dieser Zeile, F32 gültig | 109.696 Werte mit der F32-Referenz verglichen, maximale absolute Abweichung 0 |
| Kleine Aktivierung, F16 | Gültig | 109.696 Werte gegenüber R4, maximale absolute Abweichung 0 |

In beiden großen Fällen misst R5 je 256 Überlaufkandidaten vor der Matrix. Der erste Patch ist 6 beziehungsweise 1.704. Die Ausgabe bleibt endlich. Bei kleinen Aktivierungen gibt es keinen Überlaufkandidaten. Die Rohwerte werden ausschließlich vom synthetischen Test lokal im temporären Verzeichnis verglichen.

## Neun Bilder in einer Anfrage

Der [Kettentest](../verification/test63/r5/chain.py) verwendet auf der CPU zweimal ein dunkles Bild, dann sieben gezielte Aktivierungen. Sieben Bilder mit je 857 und zwei mit je 509 Zeilen ergeben 7.017 Medienplätze. Das ist eine gewählte Testverteilung, die zur Summe im Feld passt. Für die ersten drei Blöcke sind je 857 Zeilen im Feld belegt. Die restliche Verteilung wird nicht vorausgesetzt.

R4 schließt die ersten beiden Decodes ab und weist Bild 3 vor dem Ziel in Zeile 449 ab. R5 schließt alle neun Bild-Decodes und MTP-Übergaben ab. Beide Prozesse beantworten die nachfolgende Textanfrage korrekt im Sinne der synthetischen Kontrolle. 8.192 Plätze im künstlichen Test erlauben keine Aussage über den 115.370-Positionen-Chat oder das Bildverständnis.

[Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51389879153) · [R4-Reproduktion](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51390260396) · [CPU-Prüfungen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51391290001) · [Windows und Scans](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51391739180)

## Gerätetest

Der unveränderte R4-Host meldet weiterhin den Build `c3d33f94`. Die neue Bildbibliothek erkennt man an `Q4R_PIXTRAL63R5 stage=graph`. Die Zeile nennt das tatsächliche Backend, das zusammengefasste Raster und die Operanden der letzten Abwärtsmatrix. Bei F16-Gewichten erwartet der Test `weight=1 lhs=0 rhs=0`. Die beiden Nullen stehen für F32 im Graphen.

- `down_in` und `down_out` prüfen Eingang und Ausgang der letzten FFN-Abwärtsprojektion. `overflow_f16` zählt endliche Werte, die eine Umwandlung in F16 nicht überstehen würden. `nonfinite` zählt tatsächlich ungültige Werte. `checked=0` oder eine fehlende Messung bleibt offen.
- `Q4R_VISION63R4 stage=predecode` prüft das fertige Bild. `Q4R_IMAGE57` und `Q4R_CARRY63R3` belegen Decode und Zustandsübergabe. Der automatische CPU-Zweitversuch und die Fehlerbereinigung bleiben aktiv. Es wird keine Bildzeile ersetzt oder ausgelassen.
- Bei ungültigem `down_in` muss die Suche in frühere Blöcke zurückgehen. Bei gültigen FFN-Werten und gestörter Projektion sind Normierung, Patch-Merger, Projektionskopf und Übergabe einzeln zu prüfen. Erfolgreicher Decode und inhaltlich korrekte Bildantwort getrennt bestätigen.

Die Bereichsmessung hält zwei Zwischenergebnisse bis zum Ende des Bildgraphen verfügbar und liest sie blockweise zurück. Sie kostet Laufzeit und Speicher. Ein Vergleich mit früheren Geschwindigkeiten muss Diagnosekosten und die deutlich langsamere CPU-Wiederholung separat ausweisen. Reale Gewichte, Nutzerbilder und gfx1151 wurden in der Windows-CI nicht ausgeführt.
