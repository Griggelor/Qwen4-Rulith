# Test43 auf der Radeon 8060S

[Messungen in Test42](TEST42_RESULTS.md) · [Windows-Rezept](../.github/workflows/test43.yml) · [Aktueller Stand](STATUS.md)

Windows x64, HIP gfx1151, ein Slot in Unsloth Studio. Der native Bau und der unabhängige Archivtest stehen aus. Die [Test42-Version](TEST42.md) bleibt als Rückweg verfügbar.

## Änderungen

- [Muse und Nano](TEST43_MEMORY.md) verarbeiten große Textprompts in Teilbatches bis 2.048. Bei 8.192 wurde in Test40 dreimal derselbe rocBLAS-Fehler beobachtet. Das Aufteilen umgeht die beobachtete Form. Die Ursache im Treiber und die Messung am echten Gerät bleiben offen.
- [Muse-Prefill](TEST43_PREFILL.md) ordnet die fünf Zwischenergebnisse zeilenweise an. Im Diagnosemodus werden Zielgraph, Übertragung und Drafter-Schleife durch Synchronisationspunkte getrennt.
- [Exakte Wörterbuchtreffer](TEST43_COPY.md) haben auch bei Flash Next eine eigene Obergrenze. Die Modellvorschläge bleiben innerhalb ihrer bisherigen Grenzen. Null bleibt eine Sperre.
- [Pausen bei geringer Annahme](TEST43_PAUSE.md) betreffen die Vorschlagserzeugung bei Muse und Nano. Wörterbuch und Zustandsfortführung bleiben aktiv.

## Speicher und I/O

Bei Muse und Nano im GPU-Textprofil mit einem Slot wird das implizite RAM-Limit des Prompt-Caches auf höchstens 2.048 MiB gesetzt. Ein explizites `--cache-ram` bleibt maßgeblich. Checkpoints verwenden weiter die vorhandene Auswahl und die bisherigen Anker. Bei einer neuen Speicherung bestimmt der größte residente Checkpoint des Slots eine weiche Obergrenze von 4 bis 24 Einträgen mit einem Richtwert von 768 MiB. Bei den in Test42 beobachteten Größen entspricht das sechs Muse- oder 14 Nano-Zuständen. Unter Umständen muss nach einem weit zurückliegenden Edit mehr Text neu ausgewertet werden. `STRIX_CKPT_BUDGET` hat Vorrang. `Q4R_CACHE43=0` schaltet beide neuen Cache-Vorgaben ab. Weder der Kontext noch das Speicherformat von Studio wird verkürzt.

`Q4R_HOST43` zeigt beim Start, vor der Eingabe, nach Checkpoints, beim ersten Token und am Antwortende die verfügbaren physischen Bytes im System, den Windows-Arbeitssatz des Serverprozesses, private zugesicherte Bytes, Seitenfehler, kumulierte Lese- und Schreibbytes sowie die Größe der residenten Slot-Checkpoints. `valid` ist eine Bitmaske mit 1 für System-RAM, 2 für Prozessspeicher, 4 für Prozess-I/O. Für die Prefill-Differenz gelten `prompt` und `first` derselben Anfrage. Die Zähler umfassen auch andere Prozess-I/O, etwa Protokollierung. Sie können weder Pfade und physische SSD-Zugriffe zuordnen noch harte und weiche Seitenfehler trennen. `Q4R_HOST43=0` schaltet die Messpunkte ab.

## Vergleich in Studio

1. Beide ZIP-Ebenen in einen neuen Ordner entpacken. `hip` in Unsloth Studio als eigene Engine wählen und `.kpack` daneben belassen. Treiber und Modelle bleiben lokal. Kein zusätzliches Skript erforderlich.
2. Mit Muse Glimmer 1.5 INT4 und passendem DFlash-2 beginnen. Auto bis 3, F16-KV, Standard-Seed, Batch und physischer Batch 2.048. Dieselbe erste Eingabe, eine freie Antwort und eine mit langer Textwiederholung vergleichen. `Q4R_COPY43 stage=limit` und `Q4R_COPY42 wide` trennen Kapazität und tatsächliche lange Vorschläge.
3. Nano mit internem MTP und F16-KV zuerst bei 2.048 prüfen. Bei größeren Studio-Werten den wirksamen Wert im Log prüfen. Flash Next mit passendem MTP-Kopf, bisherigen Batches und Q8_0-KV testen. Die Bildgrenzen bleiben erhalten.
4. Normale Messungen ohne zusätzliche Synchronisation ausführen. `Q4R_PREFILL43_SYNC=1` nur für den separaten Diagnoselauf vor dem Start setzen. Vergleiche je Schalter einzeln durchführen. Das [Messprotokoll](BENCHMARK_PROTOCOL.md) trennt kalten Prefill, Wiederaufnahme und Ausgabe.
