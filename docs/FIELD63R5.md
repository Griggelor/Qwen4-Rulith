# Test63 Nano Complete R5 · erster erfolgreicher langer Bildchat auf gfx1151

23.12.2026 · [Paket](PORTABLE.md) · [Bereichsschutz](TEST63R5.md) · [R4 zum Vergleich](FIELD63R4.md) · [Zahlen](../verification/analysis63/field63r5.json) · [Roadmap](ROADMAP.md)

**PASS für den gesamten Ablauf.** Studio auf der Radeon 8060S beendete einen Kurzchat und sechs Antworten im langen Verlauf. Alle zehn Bildblöcke mit insgesamt 7.108 Positionen erreichten das Zielmodell. Alle zehn MTP-Übergaben stimmten. Der Nutzer bestätigte die inhaltlich richtige Erkennung des zusätzlich eingefügten Bildes. Das ist ein einzelner erfolgreicher Sichttest.

**FAIL für die reine GPU-Berechnung des dritten Bildes.** R5 hat die ungültige Projektion vor dem Zielmodell abgefangen und das Bild auf der CPU neu gerechnet. Auch die sechs weiteren Bilder derselben Anfrage liefen über den CPU-Projektor. Diese Sicherung hat den Chat gerettet. Die nächste Anfrage mit Bild nutzte wieder die GPU.

## Wo die 1.000 Tokens/s verloren gingen

Der lange Prompt bestand aus 108.353 Text- und 7.017 Bildpositionen. Von 115.370 Positionen waren 2.048 bereits im Cache. Die 113.322 neuen Positionen brauchten 243,699 s, im Mittel **465,01 Positionen/s**. Die beiden Anzeigen von rund 1.094 und 600 sind Zwischenstände dieses Laufs.

| Abschnitt der langen Anfrage | Sekunden |
|---|---:|
| GPU-Projektor für die ersten drei Bilder einschließlich Fehlversuch | 5,970 |
| CPU-Wiederholung von Bild 3 einschließlich 2,410 s Ladezeit | 24,441 |
| CPU-Projektor für Bild 4 bis 9 | 110,143 |
| Übernahme der neun Bilder durch das Ziel einschließlich Übergabe | 8,423 |
| Verbleibende Zeit für 106.305 neue Textpositionen und sonstige Arbeit | 94,723 |

Bei 57.390 neuen Positionen begann Bild 3. Der Server meldete zu diesem Zeitpunkt 1.103,93 Positionen/s, bei 94.266 noch 605,04. Bis zur Anzeige bei 94.266 kamen 103,81 s hinzu, davon allein 67,820 s für die CPU-Berechnungen von Bild 3 bis 5. Die CPU-Projektionen belegen insgesamt **134,584 s oder 55,23 %** des Prefills. Alle gemessenen Bildabschnitte zusammen belegen 148,977 s oder 61,13 %. Die Ladezeit steckt bereits in der Wiederholung, die MTP-Zeit bereits im Bild-Decode.

Die Restrechnung ergibt rund 1.122 Textpositionen/s einschließlich sonstiger Arbeit. Ein isolierter Texttest steht aus. Selbst bei rechnerischem Wegfall aller CPU-Projektionszeiten und sonst unveränderten Zeiten läge dieser Lauf erst bei rund 1.039 Positionen/s. Auf der GPU kostet die Bildverarbeitung weiterhin Zeit. Das Forschungsziel von 2.500–3.000 erfordert auch schnelleren Text-Prefill.

## Bild 3 im Detail

Der R4-Host `c3d33f94` mit der R5-Bildbibliothek meldet `Q4R_PIXTRAL63R5`. Für das dritte Bild hat die letzte FFN-Abwärtsprojektion 3.328 Patches mit 6.144 Eingangs- und 2.048 Ausgangswerten je Patch. Der Graph meldet F32 für beide Operanden.

| Messpunkt | ROCm | CPU-Wiederholung |
|---|---:|---:|
| Größter Betrag vor der Matrix | 66.650 | 65.903,63 |
| Nicht endliche Eingänge | 0 | 0 |
| Endliche Beträge ab 65.520 | 2 | 1 |
| Erster Patch ab dieser Grenze | 1.634 | 1.769 |
| Nicht endliche Ausgänge | 4.096 | 0 |
| Fertige Projektion | Zeile 413 mit 3.072 NaN | alle 857 Zeilen gültig |

Für 64 × 52 ursprüngliche Patches, 2 × 2 Zusammenfassung und einen Trenner zwischen Bildzeilen ist der nullbasierte Ausgabeindex `(p // 128) * 33 + (p % 64) // 2`. Patch 1.634 ergibt genau 413. Patch 1.769 ergibt 449, die fehlerhafte CPU-Zeile aus R4. Die 4.096 ungültigen Werte entsprechen der Größe zweier Patchvektoren. Ihre genaue Verteilung zeichnet R5 nicht auf. Ein endlicher Wert über der F16-Grenze ist in F32 zulässig.

**Offene Ursache im Backend.** Der [Dispatch](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/ggml-cuda.cu#L2725-L2772) prüft MMB vor dem BLAS-Pfad. Der optionale [F32-Split](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/mmb.cu#L1127-L1133) bildet einen F16-Anteil und einen Rest. Bei 66.650 könnte der erste Anteil überlaufen. Die [Zulassung](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/mmb.cu#L1784-L1810) erfordert aktivierte Schalter, die im Quellstand standardmäßig aus sind. Nachprüfung für R6 ergibt zwei `MMB_F16W`-Meldungen für Indexergewichte. Deren Vorbereitung setzt im fixierten Quellstand `LLAMA_MMB_F32SPLIT >= 2` voraus. Sie wird unabhängig von `mmb_enabled()` geprüft. Damit bleiben `LLAMA_MMB` und die tatsächliche Wahl für diese Bildmatrix offen. Der BLAS-Pfad berücksichtigt auch eine [Vorgabe des Rechentyps](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/ggml-cuda.cu#L1914-L1935). Das Raster 32 × 26 bezeichnet das zusammengefasste Bild. Es belegt keine Kernelwahl.

## Generation und Zusatzbild

- Sechs lange Antworten mit insgesamt 3.252 erzeugten Tokens. Nach Abzug je eines ersten Tokens bleiben 3.246 in 104,415 s, gewichtet **31,09 Tokens/s**. 1.736 von 4.530 Vorschlägen angenommen, also 38,32 %. 1.510 Dreier-Runden mit 2,150 Folgetokens und 69,15 ms je Runde. In 537, 450, 283 und 240 Runden wurden jeweils null, eins, zwei und drei Vorschläge akzeptiert.
- Zusatzbild mit 91 Positionen auf ROCm in 0,327 s projiziert und in 0,240 s übernommen. 127.820 Cachepositionen und 860 neue Positionen ergeben 128.680 vor der Antwort. 762 Tokens mit **33,01 Tokens/s**, 421 von 1.020 Vorschlägen angenommen. Der letzte Serverzähler steht bei 129.441 belegten Positionen.
- Alle sieben Antworten endeten regulär mit vollständigem Stream, ohne Abbruch, Replay oder Restore. Der separate MTP-Kopf arbeitete. Die adaptive Breitenwahl blieb mit `other_guard` inaktiv. PP62, INDEX63 und GATHER63 meldeten im Prozess jeweils mindestens einen Dispatch. Daraus folgt keine lückenlose Zuordnung zu jeder Anfrage.
- 24 GPU-Stichproben mit vier Zeilen und 1.481 Knoten dauerten im Mittel 44,84 ms, davon 19,11 ms für dichte Matrizen und 13,46 ms für Experten. Bei 69 Stichproben mit einer Zeile und 55 Knoten entfallen 3,80 von 5,21 ms auf den Kopf. Die Gruppen sind keine synchronisierte Rundenmessung. Für A1/R0 zuerst die Zuordnung zu Ziel und Draft nachweisen.

**Grenzen.** Ein Diagnoseprozess mit Prefix-Cache. Kein kalter 131.072-Test, kein gepaarter Gufo-Vergleich, keine umfassende Qualitätsfreigabe. Der frühere Gufo-Lauf mit 49,1 Tokens/s betraf eine andere Antwort. Die UI-Zwischenstände und die externe Bestätigung des Bildinhalts sind separat vom Serverlog zu bewerten.

## Nachprüfung

[Lokales Prüfprogramm](../verification/analysis63/field63r5.py) mit einem privaten Serverlog als einzigem Argument ausführen. Es prüft das beobachtete Ereignismuster mit dem [allgemeinen Auswerter](../verification/test63/metrics/analyze.py) und der [Bildprüfung](../verification/test63/metrics/vision_r4.py) und gibt nur aggregierte Zahlen aus. Fünf lokal veränderte Gegenproben mit falschem Übergabestatus, fehlendem NaN-Befund, unbekannter Option, fehlendem Abschluss oder abweichender Bildgröße wurden verworfen. [61 CI-Tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51397227405) einschließlich 24 Metriktests bestanden. Die CI erhält keine privaten Eingaben.
