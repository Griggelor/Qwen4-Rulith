# Test44 für Windows x64 und gfx1151

20. Dezember 2026 · [Stand](STATUS.md) · [Roadmap](ROADMAP.md) · [Versuchsaufbau](BENCHMARK_PROTOCOL.md) · [Rulith-Beiträge](../contrib/rulith/README.md)

## Paket und Nachweise

**In Prüfung.** [Nativer Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50674817053) · [Separate CPU-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50674817017) · [Unveränderte Referenz](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50672603591). Bis zum verifizierten Export bleibt [Test43](TEST43.md) das Vergleichspaket. Interne Build-Artefakte sind unvollständig.

Das Ziel ist eine portable Unsloth-Studio-Engine für Muse Glimmer 1.5 INT4 mit passendem DFlash-2, Mistral Nano MXFP4 mit internem MTP und Flash Next mit passendem MTP-Kopf. Die Modellgewichte bleiben unverändert. Die frühere separate DeepSeek-Engine und ihr Router sind ausgeschlossen.

**Gerätestatus** · Windows für gfx1151 zu übersetzen belegt weder die Auswahl eines Kernels auf der Radeon noch dessen numerische Gleichheit. Für die neuen Varianten fehlen reale Studio-, Speicher-, Leistungs- und Qualitätsergebnisse. Der alte Nano-Absturz bei 8.192 und die Ursache der SSD-Aktivität sind offen.

## Erster Vergleich in Studio

1. Das innere ZIP in einen neuen Ordner entpacken. In Unsloth Studio den Unterordner `hip` wählen. `.kpack` bleibt direkt daneben. Frühere Engines behalten. Es ist keine weitere Installation vorgesehen.
2. Mit einem Slot und identischen Modell-, Kopf- und Template-Versionen beginnen. Kontext 262.144, Batch und physischer Batch zuerst je 2.048. Für Muse und Nano F16-KV, für Flash Next den bisherigen Q8_0-KV verwenden. Die Auswahl der Gewichte und des KV-Typs erfolgt weiter im Client.
3. Zuerst eine Kontrolle ohne Drafter, dann denselben Prompt mit Auto bis 3. Für den Leistungsvergleich auf zugelassenen Profilen den Standard-Seed beibehalten. Greedy-Parität, feste Seeds und Sampling separat testen. Ein fest gesetzter Seed kann die Wörterbuchmessung ausschließen.
4. Bei Muse die expliziten Größen 4.096 und 8.192 einzeln testen. Bei Nano zunächst **ohne MTP** denselben Text mit 7.359 frischen Tokens bei 2.048 und 4.096 verwenden. Erst nach einem stabilen Lauf mit 8.192 fortfahren. Danach MTP und Rücknahme wieder einschalten. Ein Absturz gehört mit den letzten Diagnosemarkern in die Auswertung.
5. Für den Vergleich mit Test43 dieselben Eingaben, Ausgabegrenzen, Abbruchbedingungen und Speicherbudgets verwenden. Kalten Start, warmen Lauf und wiederverwendetes Präfix trennen. Mindestens drei Wiederholungen in wechselnder Reihenfolge. Median und Streuung für den ganzen Auftrag, den ersten Token, Prefill je frischem Token und Decode ab Token zwei melden.

### Tatsächliche Batchgrößen

Die Test43-Grenze von 2.048 für Zielmodell und Drafter ist standardmäßig aus. `Q4R_MEMORY43=1` stellt sie als Kontrolle wieder her. Ein expliziter Wert 8 bis 2.048 begrenzt nur den Zielkontext nach der alten Testlogik. Konfigurationsgrenzen wie Kontextgröße und physischer Batch ≤ logischer Batch bleiben gültig. Ohne explizites `-ub` kann Rulith für passende Modelle 2.048 auswählen. `Q4R_PREFILL33=1` ist ein separater optionaler Speicherplaner für Nano und Qwen.

- `Q4R_TEST44` identifiziert Engine, eigenen Bau, angeforderte Größen und KV-Typen. `Q4R_OPTIONS44` protokolliert je Schalter 1, 0, −1 für nicht gesetzt und −2 für sonstige Werte. Die Werte allein belegen keinen Kernelaufruf.
- `Q4R_MEMORY43` und `Q4R_MEMORY43_SERVER` zeigen Ziel- und Drafterkonfiguration. `Q4R_GRAPH35 rows` zeigt die eingereichten Zeilen. Der letzte Block ist oft kürzer als der physische Batch.
- `Q4R_HOST43` liefert Windows-Stichproben zu Arbeitssatz, privatem Speicher, Seitenfehlern, Prozess-I/O und Checkpoints. Prozesslesevorgänge sind kein Beleg für physische SSD-Zugriffe. Für eine Zuordnung sind zusätzlich Datenträger- und Hard-Fault-Messungen mit Zeitbezug nötig. `Q4R_CACHE43=0` schaltet die geerbte automatische Cachebegrenzung aus.

## Muse

Die 0.10.0-Routen für BLAS, lokale Attention und kombinierte Projektionen bleiben erhalten. Die folgenden Experimente vor dem Serverstart einzeln setzen.

| Versuch | Vergleich und Nachweis |
| --- | --- |
| Standard und MMQ | Mit der Voreinstellung beginnen. `GLIM_BLAS=0` entfernt die BLAS-Markierung. Die tatsächlich gewählte Alternative mit `GLIM_TRACE=1` und den bisherigen Backend-Zählern prüfen. |
| `Q4R_MUSE_WIDE44=1` | Nur passende Q4_K-Gewichte für FFN, Q und Attention-Gate bei exakt 4.096 oder 8.192 Zeilen. Die HIP-Route erweitert das Gewicht pro Produkt einmal temporär nach F16 und zerlegt die Tokenachse in Stücke bis 2.048. K/V und andere Formen behalten ihren normalen Pfad. `GLIM_WIDE44` erscheint bei aktivem `GLIM_TRACE=1`. Andere Restbreiten laufen regulär. |
| `Q4R_MUSE_MASK44=1` | Globale kausale Maske einer einzelnen Textsequenz mit Flash Attention und allen Schichten auf einem Beschleuniger. Statt der dichten Host-Eingabe werden physische KV-Positionen und Abfragepositionen übertragen. Der HIP-Kernel erzeugt eine F16-Matrix. Die lokale SWA-Maske bleibt dicht. |
| `Q4R_MUSE_CROP35=0` | Kontrolliert die späte Zeilenauswahl der letzten Schicht. `Q4R_MUSE_STORE39=1` prüft separat den Cache-only-Pfad für Abschnitte ohne Ausgaben. |

**Speichergrenze der Variante** · Für K Speicherplätze und T Abfragen hat die kompakte Eingabe 4 × (K + T) Bytes. Auf dem Gerät bleiben 2 × K × T Bytes für die expandierte globale Maske erforderlich. Beispiel bei K = 262.144 und T = 4.096 ergeben sich 1,016 MiB Positionsdaten und 2.048 MiB F16-Maske. Die Gesamtersparnis hängt von Reservierung, Rückfallgraphen, weiteren Puffern und Speicherplatzierung ab. `Q4R_MASK44` zählt aktive Operatoren, Bytes und die Platzierung der Attention. `Q4R_MASK44_LAUNCH` belegt den HIP-Aufruf. Bei CPU-Anteilen oder fehlender Aktivierung keine GPU-Ersparnis ableiten.

## Nano

Rulith 0.10.0 liefert die neuen HC-Operationen, MXFP4-Experten, QKV- und GDP-Pfade. Die Graphen bewahren die begrenzten Indexer-Streifen, den kurzen Gather und die Ausgabeauswahl. Jede gespeicherte Rücknahmestufe entspricht jetzt einem Token. Bei drei internen DeltaProduct-Schritten werden die Quellzustände mit Schrittweite drei ausgelesen und zusammenhängend gespeichert. `Q4R_GDP33 planes` ist damit Rücknahmetiefe plus eins.

| Versuch | Einstellung und Grenze |
| --- | --- |
| Residualpfad | Standard, anschließend einzeln `NEMO_STREAMS_GEMM=1` für das ältere Layout oder `NEMO_HC_UNFUSED=1` für elementare Operationen. |
| Experten und GDP | `NEMO_MMQ_COMPACT=0` und `NEMO_GDP_STEPS=0` jeweils einzeln vergleichen. `NEMO_CHECK_PATHS=1` für Routennachweise verwenden. |
| Direkter Gather | `Q4R_NANO_PREFILL_GATHER44=1` bei F16, einem Slot und geeigneten 256er Köpfen. Verwendet die Top-k-IDs und die tatsächliche Sichtbarkeit in Streifen bis 32 Abfragen. `Q4R_TRACE_BACKEND=1` zeigt `fused_gather_tile`. Die vorhandene kurze F16-Route bleibt getrennt. |
| Maskenverdichtung auf HIP | `Q4R_NANO_SPARSE44=1` plus `GGML_CUDA_DISABLE_GRAPHS=1`. Den direkten Prefill-Gather ausschalten. Bei kurzen Abfragen zusätzlich `Q4R_NANO_GATHER34=0` kontrollieren. Für den Vergleich die Graphen auch im Referenzlauf deaktivieren. |
| Fehlersuche | Nur für die Diagnose `Q4R_STEP44=1` plus `GGML_CUDA_DISABLE_GRAPHS=1`. `begin` enthält Operation und Form. `done` folgt nach der Streamsynchronisation und nennt bei Fusionen den letzten Knoten. Ein offener Eintrag ist ein Anhaltspunkt für einen Fehler und kein Beweis für dessen Ursache. |

Die [Idee aus der Sparse-Analyse](TEST44_SPARSE.md) wird mit einem eigenen HIP-Pfad geprüft. Für die Maskenroute müssen unter anderem F16-KV, Kopfbreite 256, mindestens 4.096 KV-Zellen und mindestens die doppelte Top-k-Breite vorliegen. Die Auswahl erhält sichtbare Positionen und additive Maskenwerte in Gruppen bis 16 Abfragen. Eine leere, ungültige oder zu große Auswahl fällt auf die normale Berechnung zurück. Die Statusprüfung synchronisiert derzeit pro Gruppe mit dem Host. `Q4R_NANO_SPARSE44 active=1` belegt einen vollständig durchlaufenen Versuch. Q8_0 bleibt auf der bisherigen Route. Keine Übernahme externer Geschwindigkeitswerte.

## Wörterbuch, Drafter und Flash Next

Die [Test43-Kapazitätsregeln](TEST43_COPY.md) bleiben erhalten. Modell- und Kopiertiefe sind getrennt. Bei Modellgrenze 3 sind mit ausreichendem Restkontext, Rücknahmefenster und Ausgabeplätzen exakte Vorschläge bis 7 bei Flash Next und Muse sowie bis 5 bei Nano möglich. Eine Nullgrenze sperrt. Die Entscheidung über jedes Token bleibt beim Zielmodell. Die Mediengrenzen von Flash und die unabhängigen QSA-Pfade bleiben erhalten.

| Versuch | Vor dem Start setzen |
| --- | --- |
| Wörterbuch ausgeschaltet | `Q4R_LOOKUP32=0` |
| Nur exakte Historie bis 3 | `Q4R_EXACT_ONLY44=1` und `Q4R_COPY43_MAX=3` |
| Historie und Lexikon bis 3 | `Q4R_PHRASE44=0` und `Q4R_COPY43_MAX=3` |
| Alle zulässigen Quellen bis 3 | Nur `Q4R_COPY43_MAX=3` |
| Getrennte Kopiergrenze | Standardeinstellung. `Q4R_COPY43=0` koppelt die Grenzen für den Kontrolllauf. |
| Pausen vergleichen | `Q4R_PAUSE43=0` entfernt die zusätzliche Pausenregel. Bei Muse und Nano lösen höchstens zwei Treffer an erster Stelle in acht Modellrunden eine Pause für 16 Gelegenheiten ohne Kopie aus. Flash ist von dieser Zusatzregel ausgenommen. |

Die Modellgrenze ist eine Obergrenze. Testet 1, 2 und 3 sowie Muse mit 4 getrennt und prüft die tatsächliche Wahl in den Logs. Die gesamte Acceptance ist kein direkter Steuerwert. `Q4R_ROUND36` trennt Quellen. `Q4R_COPY43 stage=limit` zeigt die Kapazität, `Q4R_COPY42 wide` den Gebrauch und `wide_keep` die übernommenen Positionen langer Vorschläge. Für Flash liegen [frühere Langlaufdaten](TEST44_FLASH.md) vor. Sie belegen keine Nutzung der erweiterten Tiefe von Test44.

## Reproduktion und Auswertung

[Entwicklerprüfungen](../verification/test44/README.md) · [Sperrdatei](../research/test44/source-lock.json) · [Quellinventar](../research/test44/expected.json) · [Messprotokoll](BENCHMARK_PROTOCOL.md) · [Herkunft der Änderungen](TEST44_ANALYSE.md)

Für die Langstrecke 2.048 frische Tokens, Originalprompts und 8K, 32K, 100K und 200K **belegte** Plätze trennen. Pro Vergleich dieselben Modell- und Kopf-Hashes, Samplingparameter, Stromprofile und Slotgrenzen dokumentieren. Mit und ohne Bilder, exakte Wiederholung und freie Ausgabe separat bewerten. Bei geänderten Kernen die erste Abweichung, Logits und Qualitätswirkung festhalten. Ein schnellerer Einzelkernel allein rechtfertigt keinen Wechsel der Voreinstellung.
