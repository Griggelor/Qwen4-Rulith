# Test67 · Experten und Text-Prefill

[Arbeitsvorrat E0–E2 und P1–P2](../../docs/NANO_BACKLOG63.md) · [Quellvergleich](../../docs/NANO_TRACE63.md) · [Einbau](experts67.py)

Der Einbau ergänzt zwei bestehende Übersetzungseinheiten. Er behält das Gewichtsformat, die Quantisierung und die Fallbacks bei. Die fünf Versuchsflags sind standardmäßig aus. `Q4R_TEST67=0` sperrt sie. Bei eingeschaltetem Versuch gelten weiterhin die jeweiligen Typ-, Layout- und Formprüfungen.

| Schalter mit Wert 1 | Tatsächlicher Pfad auf RDNA 3.5 mit Wave32 | Nachweis des Starts |
| --- | --- | --- |
| `Q4R_NANO_E1_67` | MXFP4 W1, 768 → 4096, 512 Experten, 10 Routen, T=2–4 | `Q4R_E67 route=w1` |
| `Q4R_NANO_E2_67` | MXFP4 W2, 4096 → 768, gleiche Routen, 10 Eingabekanäle | `Q4R_E67 route=w2` |
| `Q4R_NANO_P1_67` | Q8_0 QKV, K=3072, M=3072+9216+4608, T=512/1024/2048 | `Q4R_P1_67` |
| `Q4R_NANO_P2_67` | bestehender gekoppelter W1/W2-Pfad mit J=64, T=17–2048 | `Q4R_P2_67` |
| `Q4R_NANO_CHECK67` | Bitvergleich jedes aktivierten Ergebnisses mit der Referenz, nur mit `GGML_CUDA_DISABLE_GRAPHS=1` | `Q4R_CHECK67` mit Anzahl der Werte und `equal` |

## E0 und kurze Zielprüfungen

Mit `Q4R_GPU62=2` und ohne `STRIX_GPU_TIMELINE` liefert die bestehende R6-Diagnose Stichproben. Wenn `Q4R_TEST62` gesetzt ist, muss der Wert 1 sein. Die Diagnose für Zeitintervalle und der synchrone Bitvergleich gehören in getrennte Läufe. Pro Prozess eine eigene Protokolldatei auswerten.

```sh
python3 verification/test67/report_experts67.py lauf.log
```

Der [Auswerter](report_experts67.py) prüft beide Summen des Häufigkeitshistogramms je Zeilenzahl und beobachteter Position im Graphen. Die Positionsnummer kann sich zwischen Graphen verschieben. Sie ist keine Modellschicht-ID. `u_30` zählt Stichproben mit 30 verschiedenen Experten. `m3` zählt alle Experten mit drei Treffern. Bei T=4, U=30 und höchstens vier Treffern je Experte entfallen rechnerisch 10 Lesedurchgänge von je 1.671.168 Gewichtsbytes für W1. Der Cache und die Speichertransaktionen bestimmen den realen Effekt. Das Feld `w1_logical_reuse_bytes` berücksichtigt die Gruppengrenze. `product_intervals` ordnet GPU-Zeitintervalle nur über übereinstimmende Graph- und Stichprobennummern zu. Die Zeilenzahl des ersten Graphknotens kann von T abweichen. Fusionen werden beim ersten Produkt mitgezählt. Bei der dichten Form können weitere Produkte der gleichen Geometrie enthalten sein.

Im [MMVQ-Kernel](experts67.cuh) gruppiert der vorhandene Planer auf dem Gerät die zehn Routen pro Zeile. Für T=2 liegt die Obergrenze bei zwei Treffern, sonst bei vier. Doppelte IDs bleiben auf ihren ursprünglichen Ausgabeplätzen. Der Planer reserviert höchstens 40 Einträge einschließlich inaktiver Plätze, also 1.600 Byte Nutzdaten. Jede Wave verarbeitet eine Ausgabezeile für alle Treffer einer Gruppe. Ein Einzeltreffer verwendet dieselbe Integer-Dot-Reihenfolge. Der eigentliche Vorteil der gemeinsamen Dekodierung entsteht ab zwei Treffern.

W2 prüft vier gepackte Paare je Gewichtswort. Nur wenn alle acht zugehörigen Q8_1-Einträge bei sämtlichen Treffern null sind, entfallen Dekodierung und Integer-Dot dieses Worts. Die Gleitkommaskala und die Reduktionsreihenfolge bleiben erhalten. Die CPU-Funktion `q8_masks` bildet Vereinigungen über j und j+16 sowie 8er-, 16er- und 32er-Gruppen ab. Echte Maskenhistogramme fehlen im vorhandenen R6-Protokoll. Ein anderer Gewichtsaufbau, ein Ballot-Experiment und Aussagen über eingesparte Speichertransaktionen bleiben offen.

## P1 und P2

Der [Prefill-Kernel](experts67_pp.cuh) verarbeitet die drei QKV-Scheiben in einem Raster von 132 × T/128 Blöcken. Die Grenzen liegen bei 24 und 96 Kacheln. Schon der Ausgangspfad quantisiert die Eingabe einmal. P1 spart zwei Kernelstarts und verwendet dieselbe WMMA-Kachel mit 256 Threads, 128 × 128 Ergebnissen und vollständiger K-Dimension. Ein zusätzlicher Wave-Austausch war ohne Nachweis doppelter Arbeit nicht begründet. Der vorhandene Graphschutz für QKV und `NEMO_QKV_PACK` bleiben wirksam.

P2 lässt W2 dieselben zwei Listen wie W1 durchlaufen. Die kurze Liste deckt 1–32 belegte Spalten ab. Beide behalten die ursprüngliche Schrittweite von 64 und die Zuordnung zur Ausgabe. Ohne `Q4R_NANO_PAIR54=1` entsteht J=64 im zugelassenen Bereich regulär erst bei 1639 Zeilen. Für T=512 und T=1024 beim Vergleich in beiden Läufen `Q4R_NANO_PAIR54=1` und `Q4R_NANO_W1_60=1` wählen. `Q4R_TEST60=0`, deaktivierte kurze Kacheln sowie explizite Vorgaben für `FORK_COMPACT_J`, `Q4R_N5_MXFP4` oder `Q4R_N5_LAYOUT` sperren P2. Oberhalb von 2048 Zeilen bleibt der frühere Pfad erhalten. Die Lastverteilung und Speicherreserve bei 3072/3276/3277/4096 müssen separat ermittelt werden.

## Abnahme

```sh
python3 verification/test67/test_experts67.py
python3 verification/test67/test_experts67.py work/rulith/src/llama.cpp
python3 verification/test67/report_experts67.py --self-test
```

Der [C++17-Test](test_experts67.py) kompiliert die tatsächlichen Kernelkörper mit CPU-Ersatzfunktionen und UBSan. Er vergleicht jeden Lane-Beitrag mit einem skalaren Dot, prüft die Adressen der QKV-Kacheln und die vollständige einmalige Abdeckung aller W2-Routen. Der optionale Quellbaum ergänzt Prüfungen des vorhandenen Planers mit mehrfachen IDs und verschiedenen Zeilenabständen. Diese Tests erfassen keine HIP-Barrieren, Wave-Reduktion oder WMMA-Arithmetik.

Für jeden Kandidaten zuerst auf gfx1151 getrennt mit [Bitprüfung](experts67_check.cuh) testen, danach gemeinsam. Fehlender Startmarker, fehlender Vergleich, abweichende Werte oder verworfene Einträge lassen die jeweilige Abnahme offen. Ein ungleicher Wert bricht den Prüflauf ab. Die Startmarker erscheinen nur einmal pro Fallgruppe. Weder ihre Anzahl noch die Zeit im Prüflauf sind ein Durchsatzmaß. Dann mit eingeschalteten Graphen und ohne Vergleich drei alternierende Paare ausführen. E1/E2 nach Trefferzahl, W1/W2 getrennt, P1 nach echten Zeilen und P2 einschließlich der Planung und letzten Blöcke auswerten. Registerbedarf, LDS, WMMA/VALU-Anteil und Transaktionen am Zielgerät prüfen. Die Geräteabnahme und Leistungswerte stehen aus.
