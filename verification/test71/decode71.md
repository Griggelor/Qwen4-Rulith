# Test71 · Nano-Decode mit zwei Ausgabezeilen pro Wave32

[Ausgangslauf](../../docs/FIELD69.md) · [Roadmap](../../docs/ROADMAP.md) · [Quellgenerator](decode71.py) · [CPU-Test](decode71_test.py)

Der Kandidat bearbeitet die Expertenprojektionen W1 und W2 bei zwei bis vier Tokens. Die Angabe `rows` im Log zählt Tokens. Das neue `pair=2` zählt benachbarte Ausgabezeilen derselben Expertenmatrix, die eine Wave32 gemeinsam berechnet.

## Was die Wave32 spart

Bisher las jede Wave32 die Q8_1-Aktivierung für eine Ausgabezeile. Jetzt hält sie die beiden Q8-Wörter und die zugehörige Skala für beide Ausgabezeilen bereit. Jede Zeile behält ihre MXFP4-Gewichte, ihre ganzzahligen Teilsummen und ihre eigene FP32-Akkumulation. W2 lädt weiterhin zwei K-Abschnitte im Voraus und überspringt ein Wortpaar nur dann, wenn es bei allen Treffern leer ist. Die Skalenmultiplikation bleibt auch für eine leere Summe erhalten. K-Reihenfolge, Wave32-Reduktion und schreibende Lane je Zeile bleiben gleich.

| Route | K | Ausgabezeilen | Eingangskanäle | Bisherige X-Gruppen | Neue X-Gruppen |
| --- | ---: | ---: | ---: | ---: | ---: |
| W1 | 768 | 4096 | 1 | 1024 | 512 |
| W2 | 4096 | 768 | 10 | 192 | 96 |

Ein Block umfasst weiter vier Waves mit insgesamt 128 Threads. Die Y-Dimension umfasst zehn Slots pro Token. Der vorhandene Planer gruppiert Treffer desselben Experten, teilt lange Trefferlisten und lässt leere Aufträge sofort zurückkehren. Die Obergrenze beträgt zwei Treffer bei zwei Tokens und vier bei drei oder vier Tokens.

Die Anzahl der Kernelstarts und die Gewichtsdaten pro Ausgabe bleiben gleich. Die halbierte Zahl expliziter Q8-Skalenabfragen beschreibt die Schleife im Quellcode. Caches, Registerbedarf und die Zahl gleichzeitig aktiver Waves entscheiden mit über Speicherverkehr und Laufzeit auf der Radeon. Ein Geschwindigkeitsgewinn ist noch offen.

## Auswahl und Rückweg

`Q4R_DECODE71=1` aktiviert die Variante innerhalb der bestehenden E67-Auswahl. Erforderlich sind gfx1151 mit Wave32, 512 MXFP4-Experten, zehn Picks, ID-Zeilenabstand 10 bis 512 und die bisherigen Form-, Speicherlayout- und Fusionsprüfungen. W1 setzt `Q4R_NANO_E1_67=1` voraus, W2 `Q4R_NANO_E2_67=1` und `Q4R_STRIPE69=1`.

Die Schalter `Q4R_TEST67` bis `Q4R_TEST71`, `Q4R_PROFILE` und `Q4R_NANO_EXPERT63` müssen jeweils fehlen oder auf `1` stehen. `Q4R_COMPAT45=1` sperrt die Variante. Schon das Setzen von `STRIX_MMVQ_SK`, `STRIX_MMVQ_MOE_R4` oder `STRIX_MMVQ_I8_CHECK` sperrt sie ebenfalls. Für einen isolierten Rückvergleich den Prozess mit `Q4R_DECODE71=0` neu starten. Alle bisherigen Pfade bleiben erreichbar.

## Auswertung

- **Fast** nutzt den bisherigen Planpuffer. Der neue Rechenpfad braucht weder zusätzlichen temporären GPU-Speicher noch eine Synchronisation mit dem Host. `Q4R_DECODE71` meldet die erste Einreihung und dann Zweierpotenzen je Route und Tokenzahl. `capture=1` kennzeichnet die Graphaufzeichnung. `calls` zählt Einreihungen durch den Host. Ein Graph kann mehrfach ausgeführt werden, ohne den Zähler zu erhöhen.
- **Check** führt für jede zugelassene Ausführung zusätzlich den direkten Vorgänger mit demselben Plan aus, für W1 den bisherigen E67-Kernel, für W2 den Stripe69-Kernel. `Q4R_COMPARE71` meldet beim ersten Vergleich und bei Fehlern das bitweise Ergebnis. Danach prüft `Q4R_CHECK67` wie bisher gegen den nativen MMVQ-Pfad. Für beide Vergleiche gilt `equal=1`. Eine Abweichung stoppt den Lauf. Check verlangt deaktivierte Graphen und sperrt aktive Aufzeichnungen.
- **Logabdeckung** je beobachteter Tokenzahl für W1 und W2 separat prüfen. `Q4R_E67` markiert die gemeinsame Auswahl. `Q4R_STRIPE69` erscheint beim alten eigenständigen W2-Pfad. Der neue W2-Pfad ist über `Q4R_DECODE71 route=w2` erkennbar. Die Stichproben `Q4R_SAMPLE71` verwenden `pair_up` und `pair_down`. Für Tempovergleiche Fast und die bisherige Variante mit gleichen Eingaben und vergleichbaren Graphen messen. Check enthält Kontrollarbeit.

## Reproduzierbarer Test ohne GPU

Im Repository mit Python 3, G++ und UBSan ausführen.

```sh
python3 verification/test71/decode71_test.py
```

Optional nimmt das Skript als erstes Argument die bereits erzeugte Test70-Datei `ggml/src/ggml-cuda/mmvq.cu` entgegen. Dann prüft es zusätzlich die alten Schleifen im Ausgangstext und die SHA-256-Werte vor und nach der Transformation.

Der Test führt beide originalen Schleifenkörper mit einem skalaren C++17-Ersatz für die Gerätefunktionen aus. Er prüft alle Ausgabezeilen, Trefferzahlen bis zur jeweiligen Obergrenze, leere Aufträge, Rand-Slots, Auffüllung zwischen Kanälen, Nullmuster, Schreibpositionen, 16 Schalterkombinationen sowie Architektur- und Formgrenzen. Im lokalen Lauf waren bei 24 320 Paaren alle 3 579 904 Eingaben der Reduktion bitgleich. Die gezählten Q8-Skalenabfragen sanken von 9 043 968 auf 4 521 984. Die Zahl der Integer-Skalarprodukte blieb gleich.

Der Ersatz verwendet synthetische Skalen und prüft die Eingaben der unveränderten Wave-Reduktion sowie die schreibenden Lanes. Die tatsächliche HIP-Codeerzeugung, die Graphwiedergabe und die vollständige Ausgabegleichheit auf der GPU benötigen den Radeon-Lauf.
