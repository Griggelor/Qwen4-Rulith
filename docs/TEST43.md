# Test43 auf der Radeon 8060S

[**Vollständiges Windows-ZIP für gfx1151**](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50655402941/artifacts/17378391117) · [Windows-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50655402941) · [Build-Commit](https://github.com/Griggelor/Qwen4-Rulith/commit/c3216560bf3a21323cda680be94fe744de83b0b8)

[Messungen in Test42](TEST42_RESULTS.md) · [Windows-Rezept](../.github/workflows/test43.yml) · [Aktueller Stand](STATUS.md)

Windows x64, HIP gfx1151, ein Slot in Unsloth Studio. Windows-Bau, synthetische CPU-Tests und unabhängige Archivprüfung bestanden. Der Test mit echten Gewichten auf der 8060S steht noch aus. Die [Test42-Version](TEST42.md) bleibt als Rückweg verfügbar.

## Änderungen

- [Muse und Nano](TEST43_MEMORY.md) verarbeiten große Textprompts in Teilbatches bis 2.048. Bei 8.192 wurde in Test40 dreimal derselbe rocBLAS-Fehler beobachtet. Das Aufteilen umgeht die beobachtete Form. Die genaue Ursache im HIP-Pfad und das Verhalten auf der Radeon bleiben offen.
- [Muse-Prefill](TEST43_PREFILL.md) ordnet die fünf Zwischenergebnisse zeilenweise an. Im Diagnosemodus werden Zielgraph, Übertragung und Drafter-Schleife durch Synchronisationspunkte getrennt.
- [Exakte Wörterbuchtreffer](TEST43_COPY.md) haben auch bei Flash Next eine eigene Obergrenze. Die Modellvorschläge bleiben innerhalb ihrer bisherigen Grenzen. Null bleibt eine Sperre.
- [Pausen bei geringer Annahme](TEST43_PAUSE.md) betreffen die Vorschlagserzeugung bei Muse und Nano. Wörterbuch und Zustandsfortführung bleiben aktiv.

## Speicher und I/O

Bei Muse und Nano im GPU-Textprofil mit einem Slot wird das implizite RAM-Limit des Prompt-Caches auf höchstens 2.048 MiB gesetzt. Ein explizites `--cache-ram` bleibt maßgeblich. Checkpoints verwenden weiter die vorhandene Auswahl und die bisherigen Anker. Bei einer neuen Speicherung bestimmt der größte residente Checkpoint des Slots eine weiche Obergrenze von 4 bis 24 Einträgen mit einem Richtwert von 768 MiB. Bei den in Test42 beobachteten Größen entspricht das sechs Muse- oder 14 Nano-Zuständen. Unter Umständen muss nach einem weit zurückliegenden Edit mehr Text neu ausgewertet werden. `STRIX_CKPT_BUDGET` hat Vorrang. `Q4R_CACHE43=0` schaltet beide neuen Cache-Vorgaben ab. Kontextlänge und Speicherformat von Studio bleiben erhalten.

`Q4R_CACHE43` meldet angeforderten und wirksamen Wert sowie explizite Vorgaben. `Q4R_HOST43` zeigt beim Start, vor der Eingabe, nach Checkpoints, beim ersten Token und am Antwortende die verfügbaren physischen Bytes im System, den Windows-Arbeitssatz des Serverprozesses, private zugesicherte Bytes, Seitenfehler, kumulierte Lese- und Schreibbytes sowie die Größe der residenten Slot-Checkpoints. `valid` ist eine Bitmaske mit 1 für System-RAM, 2 für Prozessspeicher, 4 für Prozess-I/O. Für die Prefill-Differenz gelten `prompt` und `first` derselben Anfrage. Die Zähler umfassen auch andere Prozess-I/O, etwa Protokollierung. Sie können weder Pfade und physische SSD-Zugriffe zuordnen noch harte und weiche Seitenfehler trennen. `Q4R_HOST43=0` schaltet die Messpunkte ab.

## Vergleich in Studio

1. Beide ZIP-Ebenen in einen neuen Ordner entpacken. `hip` in Unsloth Studio als eigene Engine wählen und `.kpack` daneben belassen. Treiber und Modelle bleiben lokal. Kein zusätzliches Skript erforderlich.
2. Mit Muse Glimmer 1.5 INT4 und passendem DFlash-2 beginnen. Auto bis 3, F16-KV, Standard-Seed, Batch und physischer Batch 2.048. Dieselbe erste Eingabe, eine freie Antwort und eine mit langer Textwiederholung vergleichen. `Q4R_COPY43 stage=limit` und `Q4R_COPY42 wide` trennen Kapazität und tatsächliche lange Vorschläge.
3. Nano mit internem MTP und F16-KV zuerst bei 2.048 prüfen. Bei größeren Studio-Werten den wirksamen Wert im Log prüfen. Flash Next mit passendem MTP-Kopf, bisherigen Batches und Q8_0-KV testen. Die Bildgrenzen bleiben erhalten.
4. Normale Messungen ohne zusätzliche Synchronisation ausführen. `Q4R_PREFILL43_SYNC=1` nur für den separaten Diagnoselauf vor dem Start setzen. Vergleiche je Schalter einzeln durchführen. Das [Messprotokoll](BENCHMARK_PROTOCOL.md) trennt kalten Prefill, Wiederaufnahme und Ausgabe.

## Einzelne Änderungen kontrollieren

Die Voreinstellungen genügen für den ersten Test. Für gezielte Vergleiche jeweils einen Wert vor dem Serverstart setzen und den Server vollständig neu starten.

| Schalter | Wirkung |
| --- | --- |
| `Q4R_MEMORY43=0` | Hebt die neue Batchgrenze auf. Wegen des früheren Nano-Fehlers nur bei bereits erprobten Größen vergleichen. |
| `Q4R_CACHE43=0` | Stellt die bisherigen automatischen Grenzen für Prompt-Cache und Checkpoints wieder her. |
| `Q4R_HOST43=0` | Unterdrückt die Windows-Stichproben. |
| `Q4R_PREFILL43_GATHER=0` | Stellt bei Muse die bisherige Kopierreihenfolge wieder her. |
| `Q4R_PAUSE43=0` | Entfernt die zusätzlichen Pausen nach schwachen Modellvorschlägen. |
| `Q4R_COPY43=0` | Koppelt die exakte Wörterbuchbreite wieder an das Modell wie in Test42. |
| `Q4R_COPY43_MAX=1…7` | Begrenzt die Kopie zusätzlich. Die Modellgrenzen und die Fähigkeit zur Rücknahme bleiben maßgeblich. |

Eine Modellgrenze von drei erlaubt jetzt längere geprüfte Wörterbuchtreffer bis zu sieben bei Muse und Flash Next und bis zu fünf bei Nano. An der ersten Stelle angenommene Modellvorschläge zählen für die Pausenregel. Höchstens zwei Erfolge in acht verifizierten Modellrunden lösen eine Pause für 16 Gelegenheiten ohne Wörterbuchtreffer aus. Bei Flash Next bleiben Modellvorschläge von dieser Regel ausgenommen.

Die [Auswertung](../verification/analysis43/README.md) prüft Speicher-, Zeit- und Tokenzähler. Längere Kopien können bei Flash Next und Nano den Speicher für rücksetzbare Zustände vergrößern. Für den realen Vergleich sind daher auch die Speicherwerte nach dem Laden wichtig.

## Paket und Prüfnachweis

Das [Windows-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50655402941/artifacts/17378391117) enthält eine einzelne HIP-Engine mit den beiden Kernelpaketen für gfx1151. Der Bau verwendet die geprüften GGML-Bibliotheken aus Test42. Die Modell-, Server- und Common-Bibliotheken wurden neu gebaut. Die ursprünglichen Lizenzen und Laufzeitkomponenten bleiben erhalten. Die isolierte Test-Engine und der frühere DeepSeek-Starter sind im Download ausgeschlossen.

| Datei | Bytes | SHA-256 |
| --- | ---: | --- |
| GitHub-Archiv `Test43-Studio-gfx1151.zip` | 150668984 | `a9e7e9953ef30db68b8cad51b49fb4c1b10f31908732d1b1c223e61da0ac6cbf` |
| `Qwen4-Rulith_Portable_gfx1151_Test43-Studio.zip` | 150668776 | `948dbc9c6e8f5009603c3c4ef543fe2bf7962efa937385986b50a2d2a94ab336` |

Archiv-ID `17378391117` · GitHub-Aufbewahrung laut Metadaten bis 2027-01-19 · Quellstand [`c3216560bf3a`](https://github.com/Griggelor/Qwen4-Rulith/commit/c3216560bf3a21323cda680be94fe744de83b0b8).

- **PASS** für den [Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50655402941), 50 Startprofile und synthetische CPU-Tests. Beim isolierten Muse-Paar mit DFlash-2 lief die erste Eingabe mit 81 Tokens über eine Testgrenze von 64. Beide Kopierreihenfolgen lieferten bei Erstaufruf und Fortsetzung dieselben jeweils 32 Ausgabetokens wie das Zielmodell allein. Die Windows-Zähler lieferten alle drei Gruppen.
- **PASS** für die [unabhängige Prüfung](../verification/analysis43/portable.py) des heruntergeladenen Pakets. Beide ZIP-Ebenen, 332 Einträge, 23 x64-Programme und Bibliotheken, 4276 lokale Symbolimporte sowie 91 Quellnachweise stimmen. Sieben Dateien im gestuften Quellbaum unterscheiden sich von der Test42-Basis.
- **PASS** für die lokalen Controller- und Samplertests mit 17.920 Vergleichen sowie die 42 Auswertungstests von Test39 bis Test43.
- **NOT_RUN** für Studio und echte Gewichte auf der Radeon. Durchsatz, Ausgabeparität, maximale RAM- und VRAM-Belegung und der Nano-Wiederholungstest bleiben offen. Die Prozesszähler erlauben keine direkte Zuordnung der SSD-Zugriffe.
