# Test71 · Gepackte Nano-Experten im Prefill

[Roadmap](../../docs/ROADMAP.md) · [Test70](../test70/GPU70.md) · [Generator](experts71.py) · [Prüfung](experts71_test.py)

Der P2-Versuch auf gfx1151 verkleinert die Startgitter für W1 und W2, spart je eine Gruppenbarriere pro Kachel und berechnet die W1-Aktivierung nur noch für belegte Routen. Die beiden Listen für kurze und lange Kacheln, ihre Sortierung und die 16-Bit-Startposition bleiben erhalten. Es gibt weiterhin zwei W1- und zwei W2-Kernelstarts pro Paar. Die CPU liest keine Listengrößen zurück.

## Arbeitsverteilung

Bei `N` Tokens gibt es `10 N` Routen. Mit `B = ceil(10 N / 64)` starten je Liste bei W1 jetzt `32 × min(B, 48)` Gruppen und bei W2 `6 × min(B, 96)`. Die unterschiedlichen Schrittweiten berücksichtigen die sechs gegenüber 32 Ausgabekacheln. Sie sind Startwerte für den Versuch. Das Optimum auf der Radeon bleibt offen.

| Tokens | B | Schritt W1 | Schritt W2 | Gruppen bisher | Gruppen Test71 |
|---:|---:|---:|---:|---:|---:|
| 512 | 80 | 48 | 80 | 6.080 | 4.032 |
| 1.024 | 160 | 48 | 96 | 12.160 | 4.224 |
| 2.048 | 320 | 48 | 96 | 24.320 | 4.224 |
| 4.096 | 640 | 48 | 96 | 48.640 | 4.224 |

Die Gruppenzahlen summieren beide Listen und beide Projektionen. Für jede Ausgabekachel verarbeitet Gruppe `y` alle Einträge mit Index `y + k × Schritt`, solange der Index kleiner als die Listengröße ist. Division mit Rest ordnet jeden gültigen Eintrag genau einer Gruppe und Iteration zu. Kurze und lange Listen dürfen leer sein. Die Kapazität des Puffers bleibt unverändert. Weniger gestartete Gruppen können Leerlauf verringern, längere Schleifen und ungleich verteilte Kachelgrößen können Zeit kosten. Die Tabelle belegt keine Beschleunigung.

## Speicher und Reihenfolge

Der Generator prüft den vollständigen SHA-256-Wert des Test70-Quelltexts und des Headers `ggml/src/ggml-cuda/mmq.cuh`. Ein geänderter Header verlangt eine neue Prüfung der folgenden Eigenschaften.

1. `mxfp4_tile_64` wählt für 1–16, 17–32, 33–48 und 49–64 gültige Zeilen jeweils `J = 16, 32, 48, 64`. Die Gruppe hat 256 Threads. W1 schreibt lokale Zeilennummern, W2 liest die Zielnummern aus `output_ids[first + tid]`. Beide schreiben nur die ersten `live` Einträge des gemeinsamen Speichers. Die Operanden in `mul_mat_q_process_tile` beginnen bei `J >= live` und dahinter. Die bisherigen gepolsterten Lesezugriffe der Operanden bleiben erhalten.
2. Die K-Schleife läuft mit Grenzen 0 bis 24 bzw. 128 immer mindestens einmal. Nach dem Laden und vor dem ersten Skalarprodukt synchronisiert sie alle Threads. Erst nach allen K-Iterationen greift `ggml_cuda_mmq_write_back_mma` über `ids_dst[j]` auf die Nummern zu. `j > live - 1` wird vorher verworfen. Die zusätzliche Barriere unmittelbar nach dem Schreiben der Nummern kann damit entfallen. Alle vier Barrieren je K-Iteration bleiben erhalten.
3. Die letzte K-Barriere trennt die Operandennutzung vom Schreiben der W1-Summen ab Wort 64. Die Barriere nach dem Schreiben der Summen bleibt erhalten. Erst danach liest je eine Wave32 128 FP32-Werte einer gültigen Zeile. W2 schreibt die gültigen Zeilen direkt in die endgültige Reihenfolge.
4. Vor der Wiederverwendung des gemeinsamen Speichers synchronisieren sich alle Threads erneut. Die Bedingung `Index + Schritt < Anzahl` ist für die ganze Gruppe gleich. Das gilt auch beim Wechsel der Kachelbreite und für Waves, die in der letzten W1-Zeile keine Arbeit hatten. Nur nach dem letzten Eintrag entfällt diese Barriere.

Der W1-Akkumulator und sein Zwischenspeicher bleiben FP32. Das bisherige `tanhf(x × (1/16)) × 16`, das Maximum mit null und das Quadrat werden unmittelbar vor dem D4-Maximum ausgeführt. `__fmul_rn` rundet das Quadrat als eigene FP32-Operation vor der Skalierung. Zwischen diesen Multiplikationen steht keine Addition für eine FMA. Die Reihenfolge der Skalarprodukte, die XOR-Schritte 4, 2, 1, die Vierergruppen, `roundf` und die Nullskala bleiben gleich. Bei genau 40 Routen je Experte entfallen zum Beispiel acht der bisher 48 Aktivierungen pro Ausgabekanal. Das ist eine Beispielverteilung. Bei vollen Kacheln entfällt keine Aktivierung.

## Auswahl und Log

Fast und Check setzen `Q4R_P271=1`. Zusätzlich gelten die bisherigen Bedingungen für die gepackten W1/W2-Listen, das gepaarte Layout, Wave32, 512 Experten, 768 → 4.096 → 768, zehn Routen pro Token und mindestens 17 Tokens. Oberhalb von 2.048 bis 4.096 Tokens ist die Freigabe aus Test70 nötig. Das Profil Base lässt den Schalter standardmäßig frei. `Q4R_P271=0` isoliert den alten P2-Pfad im selben Paket.

- `Q4R_P271 enqueue=1` meldet die tatsächlich gewählten Schritte `up_grid` und `down_grid` sowie `base_grid`. Es gibt pro Prozess höchstens eine Meldung je 512, 1.024, 2.048, 4.096 Tokens und eine für alle übrigen Größen zusammen. `Q4R_PACK69` und `Q4R_PACK70` nennen weiterhin das alte Basisgitter.
- `Q4R_SAMPLE71 path=queue` verwendet Intervall 12. Der Kontrollpfad behält Intervall 3. Die Stichproben können weitere Arbeit enthalten. Ein Startmarker allein belegt weder Ausführung noch Parität.
- Check lässt W1 und W2 zusätzlich über die bisherigen Referenzpfade auf demselben quantisierten Eingang laufen. `Q4R_CHECK67 route=paired ... equal=1` bestätigt den bitweisen Vergleich am W2-Ausgang. Der Verbraucher erhält das Referenzergebnis. Abweichungen brechen den Lauf ab. Für Check bleiben Graphen aus.

## Reproduzierbare lokale Prüfung

`python verification/test71/experts71_test.py` baut mit g++ im C++20-Modus und UBSan. Der Test prüft 18 Schalterkombinationen, beide Intervallnummern, die Logbegrenzung und die Gitter für alle 4.080 Größen von 17 bis 4.096. Er vergleicht 1.048.576 synthetische FP32-Aktivierungen und quantisierte Bytes sowie 32.768 D4-Skalen. Sonderwerte werden separat an der Aktivierung geprüft.

`python verification/test71/experts71_test.py --engine ENGINE --test70 TEST70` liest zusätzlich den festgelegten Header aus dem Engine-Verzeichnis und den erzeugten Test70-Quelltext aus dem zweiten Verzeichnis. Die [CPU-Simulation](experts71_replay.inc) führt die erzeugten alten und neuen Kernelhüllen samt K-Schleife, Kachelwahl, Ausgabe und Barrieren mit 256 Host-Threads aus. Die Skalarprodukte sind synthetisch, Registerzuordnung und Wave-Austausch nachgebildet. Der Test vergleicht 390 Routen über 48 Kachelbesuche mit 40 Übergängen, alle vier Breiten, D4-Daten, die Rücksortierung, Schutzwerte und Barrierenzahlen. Beide lokalen Prüfungen bestanden. Numerische Parität mit Modellwerten und die Laufzeit erfordern die Radeon.
