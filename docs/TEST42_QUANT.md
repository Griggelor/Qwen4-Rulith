# Welcher Quant hilft auf der Radeon 8060S?

Stand 20. Dezember 2026 · [Test42](TEST42.md) · [Verifikation](TEST42_MUSE.md) · [Prefill](TEST42_PANEL.md) · [Rechenmodell aus Test41](TEST41_ARCHITEKTUR.md)

## Empfehlung

**Muse beim vorhandenen INT4-Q4_K mit zugehörigem DFlash-2 belassen.** Der interessanteste vermeidbare Aufwand sitzt hier im Umgang mit den Eingabewerten. Test42 hat dafür einen Weg mit unveränderten Gewichten. Bei Nano bleibt das vorhandene MXFP4_MOE mit seinem MTP die Referenz. Eine kleinere Variante ist als Speichertest interessant. Für beide Modelle fehlt ein kontrollierter Gerätevergleich verschiedener Quants mit gleichem Qualitätsmaß.

## Welche Doppelarbeit lässt sich vermeiden?

1. **Quantisieren der gemeinsamen Eingabe.** Gate und Up benötigen verschiedene Gewichte und liefern verschiedene Werte. Bei passender Graphform reicht einmaliges Packen des gemeinsamen Eingangstensors. Test40 tat das bereits bei vollen Prefill-Blöcken. Test42 erweitert es auf Prüfzeilen und passende Prefill-Reste.
2. **Summen für die Minimumkorrektur.** Bei Q4_K entspricht der Wert in einer Gruppe vereinfacht `d × s × q − dmin × m`. Für die Multiplikation mit einer Q8-Gruppe braucht man sowohl `Σ(q × x)` als auch `Σx`. Der zweite Term ist unabhängig von der Ausgabezeile. Im bisherigen [Vektorpfad](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/vecdotq.cuh) wird er über Skalarprodukte mit Einsen gebildet. Test42 kann die Teilsummen einmal pro Eingabe ablegen und über beide Projektionen hinweg wiederverwenden. Dieser Versuch betrifft die Ausgabe. Beim großen MMQ-Prefill sind Korrekturinformationen bereits vorgehalten.
3. **Zwei Vier-Bit-Produkte.** Das ist eine andere Frage. Die in [Test41 geprüfte exakte Zerlegung](../verification/analysis41/compression41.py) stellt ein Q8-Element als `16 × floor(x/16) + (x & 15)` dar. Wer das mit Vier-Bit-Operationen ausführt, braucht zwei Teilprodukte und die Rekombination. Der aktive AMD-MMQ-Pfad expandiert die Vier-Bit-Gewichte für die Acht-Bit-Rechnung. Er läuft ohne diese explizite Zerlegung. Ein GGUF-Wechsel spart dort also keinen zweiten derartigen Durchgang.
4. **Tatsächliches W4A4.** Nur vier Aktivierungsbits zu behalten wäre eine Änderung der Rechnung. Interessant wäre zunächst ein Versuch nur in den Feedforward-Schichten mit kalibrierten Skalen und Ausnahmen für empfindliche Gruppen. Zu prüfen wären Qualitätsverlust, Aufwand der Ausnahmen, reale Instruktionen, Register und Durchsatz. MXFP4 verwendet eine nichtlineare Wertetabelle. Ein direktes Interpretieren seiner vier Bits als ganze Zahl ergäbe andere Werte.

[Der Launcher und die HIP-Änderungen](../research/test42/) lassen den Gewichtsloader, die installierten Modelle, den Cachetyp und die Sampling-Parameter unverändert.

## Kandidaten aus den veröffentlichten Modellkarten

| Variante | Einordnung für diesen Build |
| --- | --- |
| [Meta Muse 1.5 INT4-Q4_K](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/main) | 15,7 GB Ziel und 1,88 GB DFlash-2 laut Liste. Die Dateinamen stimmen mit Test40 überein. Lokale Modellhashes wurden hier nicht ermittelt. [Meta](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B) beschreibt INT4-Gewichte mit dynamischen INT8-Aktivierungen und einen W4A16-Draft. Die tatsächliche ggml-Rechnung hängt von Tensortyp und Dispatcher ab. |
| [ggml-org Muse Q4_K_M](https://huggingface.co/ggml-org/Muse-Glimmer-1.5-30B-GGUF) | Embedding, Ausgabe und Attention bleiben Q8_0. Das dort aufgeführte Q4_0 gehört zum DFlash-2-Assistenten. Unter den geprüften Angeboten ist kein unmittelbar passendes Q4_0-Ziel mit belegtem Tempovorteil. |
| [Unsloth UD-Q4_K_XL und NVFP4](https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF) | Die Karte ordnet die Varianten den jeweiligen QAT-Modellen zu. NVFP4 aktiviert im vorliegenden HIP-MMQ keine native FP4-Aktivierung. Für den Vergleich müssen Tensorinventar und passender Draft separat erfasst werden. |
| [ggml-org Nano MXFP4 und gemischtes Q2_K](https://huggingface.co/ggml-org/NemoChonk-Nano-95B-A7B-Preview-GGUF) | 53,4 gegenüber 44,2 GB für das Hauptmodell, rund 9,2 GB bzw. 17 % weniger in **dieser** Dateifamilie. Q2_K komprimiert die Down-Experten, Up bleibt MXFP4. Die Karte nennt keine Imatrix für Q2_K und einen separaten MXFP4-MTP von 3,53 GB. Test40 verwendet ein anderes MXFP4_MOE-Paket. Die Differenz ist kein Messwert für die installierte Variante. |

## Auswahl im Quellcode

Geprüft an der fixierten [Engine](https://github.com/rulith-dev/llama.cpp/tree/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda) mit den [lokal reproduzierbaren Änderungen](../research/test42/stage.py).

- `mmq.cu` wählt im Matrixpfad für Q4_0, Q4_K und Q2_K Q8-Aktivierungen. Bei MXFP4 und NVFP4 verlangt der Q4-Aktivierungspfad `blackwell_mma_available(cc)`. Das trifft auf gfx1151 nicht zu. Die [Ladelogik](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq-load-tiles.cuh), der [Q4_K-Dot](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq-vec-dot.cuh) und die [Matrixoperationen](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mma.cuh) erklären diesen Aufwand. Ein Gerätedisassemblat steht aus.
- `mmvq.cu` enthält für kleine Matrizen nach Gewichtsformat getrennte Vektorprodukte. `ggml-cuda.cu` berücksichtigt vor der Auswahl unter anderem Form, Tensorlayout, Zahl der Spalten, Graphfusion und verfügbare Ressourcen. Das Gewichtsetikett allein sagt den tatsächlich ausgeführten Kernel nicht voraus.
- Q4_0 hat eine einfachere symmetrische Skala. Laut [Blockdefinition](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-common.h) speichert es 18 Byte je 32 Gewichte. Q4_K speichert 144 Byte je 256 Gewichte. **Beide ergeben 4,5 Bit pro Gewicht** für reine Blöcke. Der Umweg über ein neues Q4_0-Ziel würde die Q4_K-Paarpfade verlieren. Das erneute Quantisieren der INT4-Datei setzt zudem auf bereits gerundeten Werten auf. Ein eigener Versuch sollte bei einem geeigneten hochpräzisen Ausgangsmodell beginnen.
- Bei Nano unterstützt die normale Vektor- und Matrixauswahl Q2_K grundsätzlich. [Die gemeinsame Expertenroute](TEST40_ROUTES.md) in `q4r_routes40` verlangt für beide Projektionen MXFP4. Der gemischte Kandidat verfehlt diese Bedingung. Die Route ist ein gesonderter Versuch. Ein Geschwindigkeitsverlust gegenüber dem bisherigen Standard folgt daraus allein ebenso wenig wie eine Beschleunigung aus der Dateigröße.

## Reihenfolge der Geräteversuche

Die [bisherigen Messungen](TEST40_RESULTS.md) zeigen bei Muse einen großen Abstand in der Ausgabe. Zuerst dasselbe INT4-Paar mit Verify 0, 1, 2 und 3 bei konstanten Prüfbreiten vergleichen. Danach die volle Prefill-Kachel mit und ohne Wiederverwendung testen. Teilblöcke gesondert messen. Für jede Variante zuerst numerische Diagnose, dann Zeitmessung ohne Diagnosen, identische Aufgaben und Cachezustände, mindestens drei wechselnde Wiederholungen und Median mit Streuung. Bei den Profilen GPU-Takt, Belegung, Register, Speicherüberträge und Fallbacks erfassen.

Für einen Formatvergleich zusätzlich Ziel-, Kopf- und Projektorhashes, Tokenizer, Tensormix, verfügbare MTP-Variante und Kontextgrenze dokumentieren. Autoregressiv und spekulativ getrennt testen. Logits, Perplexität, Code-, Rechen- und Kopiertests, Bildaufgaben und lange Kontexte mit denselben Beispielen auswerten. Verluste im Zielmodell können sich auch in anderer Draft-Annahme und anderen Antwortlängen niederschlagen. Eine Datei mit anderer Architektur oder anderem Kopf ist ein eigener Systemvergleich.

**Stand der Evidenz** · Quellcode und Angebotsprüfung abgeschlossen. Keine Modellgewichte heruntergeladen oder verändert. Die Gerätemessung und der Qualitätsvergleich zwischen Quants bleiben offen.
