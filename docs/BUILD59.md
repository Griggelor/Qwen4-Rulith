# Test59 für Unsloth Studio

[Download und Prüfsummen](PORTABLE.md) · [Speicherrechnung](VRAM59.md) · [Prüfstatus](STATUS.md) · [Gerätetest](BENCHMARK_PROTOCOL.md) · [Quellstand des Baus](https://github.com/Griggelor/Qwen4-Rulith/tree/87ce97c88191b11e1ff9f9b36cdf7aab7af29d23)

## Start

Für Windows x64, Radeon 8060S und gfx1151. Das GitHub-Artefakt und anschließend das darin enthaltene Studio-ZIP in ein neues Verzeichnis entpacken. In Unsloth Studio `hip` wählen. `.kpack` bleibt direkt daneben. Keine Dateien aus früheren Paketen beimischen. Das vorige Verzeichnis für eine Rückkehr aufbewahren. Modelle, Projektor und Drafter bleiben separat. Es sind keine zusätzlichen Startskripte erforderlich.

Nach einem eventuellen Neustart im letzten Serverprozess `Q4R_TEST59 build=87ce97c88191b11e1ff9f9b36cdf7aab7af29d23` kontrollieren. `vram=1` zeigt die Freigabe über die beiden Test59-Schalter. Ob der konkrete Ladevorgang den neuen Pfad verwendet, zeigt erst `Q4R_ADMISSION59 gpu=1`.

## Was sich für Flash Next ändert

Bei der automatischen Auswahl werden MTP und DFlash2 gemeinsam vor dem Laden geprüft. Ist die vollständige Auslagerung auf eine einzige ROCm-GPU vorgesehen und sind beide Header bestätigt, muss das Paar in den verfügbaren VRAM passen. HIP und das lokale Windows-Prozessbudget begrenzen die Freigabe. Freier Host-RAM dient als getrennte Notreserve zuzüglich einer gegebenenfalls eigenen Eingabetabelle. Die Schätzung und die tatsächliche Belegung stehen getrennt im Log.

Bei 17 GiB freiem VRAM und rund 11,10 GiB geschätztem Zusatzbedarf bleiben im Rechenbeispiel nach 2 GiB Reserve etwa 3,90 GiB übrig. Voraussetzung sind eine gültige LOCAL-Abfrage mit sichtbarer Nutzung, ausreichender HIP-Spielraum und genügend Host-Speicher. Ohne belastbare LOCAL-Rückmeldung gilt bei der Vorprüfung die höhere HIP-Reserve. 79 von 96 GiB im Task-Manager allein sagen die Entscheidung nicht voraus. Maßgeblich ist die Messung nach dem Laden des Ziels und vor dem Laden der beiden Drafter.

## Erster Studio-Lauf

1. **Reiner Text.** Flash Next mit einem Slot, Temperatur 0,6 und offenem Seed wie bisher starten. Genau einen passenden MTP-Kopf und eine der beiden zugelassenen DFlash2-Dateien verfügbar halten. Automatisch wählen lassen. Projektor und normale Einstellungen beibehalten. Die [Voraussetzungen der Paarwahl](BUILD56.md#voraussetzungen-und-rückfall) gelten weiter.
2. **Bildwechsel.** Eine echte Bildanfrage senden und eine Rückfrage mit Bildhistorie stellen. Dann zu einem Verlauf ohne Bildanteile zurückkehren. Bei Bildern wird MTP verwendet. Ein reiner Textsatz am Ende eines Bildverlaufs kann weiterhin die Medienroute auslösen. Ein Wechsel des Modus verwirft den bisherigen Präfixzustand.
3. **Langer Verlauf.** Den bekannten zurückgespulten Verlauf mit rund 130.000 Tokens und Bildern separat prüfen. Bild-Decodes, ersten Token, Prefill, Decode, Speichermaximum, Antwortqualität und Folgeanfrage festhalten. Bei einem Abbruch die Erholung im selben Slot prüfen. Für einen Zeitvergleich mindestens drei gleichartige, abwechselnde Läufe verwenden.

## So liest man das Ergebnis

| Beobachtung | Bedeutung |
| --- | --- |
| `Q4R_ADMISSION59 requested=1 gpu=1 legacy58=1` | Test59 verwendet die GPU-Regel. Auch die Test58-Prüfung hätte das Paar zugelassen. So lief die [erste Studio-Serie](FIELD59.md). |
| `Q4R_ADMISSION59 gpu=1 legacy58=0` und `Q4R_VRAM59 phase=pre ok=1` | Test58 hätte abgelehnt. Die neue Vorprüfung lässt den Ladeversuch zu. Die Reihenfolge der beiden Zeilen ist unerheblich. |
| `Q4R_PLACEMENT59` für `mtp` und `dflash2` mit jeweils `weights=1`, `ok=1` und `other_kv=0` | Schichten, Ausgang, eigene Gewichte außer der Eingabe und der Kontext beider Drafter wurden auf dem gewählten Gerät bestätigt. Die Größen stehen in Bytes. |
| `Q4R_VRAM59 phase=pair ok=1` und `Q4R_LOAD56 mode=dual` | Das Paar wurde nach der zweiten Budgetprüfung übernommen. |
| `Q4R_DUAL_CYCLE owner=1` und `owner=2` mit jeweils positivem `proposed` | MTP und DFlash2 haben tatsächlich Vorschläge gemacht. Die begrenzten Beispiele erlauben keine Aussage über den prozentualen Anteil. |
| `Q4R_MODE56` | Gewählter Modus für die aktuelle Anfrage. Bei Bildanteilen MTP, bei geeigneten reinen Textanfragen wieder Dualbetrieb. |
| `Q4R_LOAD56 mode=mtp fallback=…` | Der Server ist auf den einzelnen MTP-Kopf zurückgegangen. Gründe können Budget, Metadaten, Platzierung oder Initialisierung sein. |
| `Q4R_PRESSURE59 active=1` | DFlash2-Vorschläge sind ausgesetzt. Die Gewichte bleiben geladen. Zur Rückkehr müssen mindestens 4 GiB auf beiden Seiten und die GPU-Reserve frei sein. |

`Q4R_MEMORY56` und `Q4R_MEMORY58` bleiben zum Vergleich sichtbar. Bei `gpu=0` im Test59-Zulassungsmarker gilt die Test58-Entscheidung. Ist bereits die ältere Budgetsteuerung abgeschaltet, kommt die frühere Rechnung zum Einsatz. Bei fehlendem Zulassungsmarker zuerst die Drafter-Erkennung, die tatsächlich gewählten Startparameter und den letzten gestarteten Prozess prüfen. [Details zu allen Messwerten](VRAM59.md).

## Rückkehr und Vergleich

- `Q4R_DUAL56=0` verhindert die automatische Paarwahl. Für den Vergleich mit Einzel-MTP keine manuelle Auswahl erzwingen und im neuen Prozess `Q4R_ENGINE55 owner=mtp` bestätigen. Alle anderen Parameter gleich lassen.
- `Q4R_VRAM59=0` schaltet bei sonst unveränderten Standardeinstellungen auf die Test58-Speicherprüfung zurück. `Q4R_TEST59=0` deaktiviert die Test59-Steuerung ebenfalls. Das sind getrennte Versuche mit jeweils einem neuen Prozess. Diagnosezeilen dürfen weiterhin erscheinen.
- `Q4R_BUDGET58=0` schaltet bereits die Test58-Budgetsteuerung und damit auch den neuen Pfad ab. `Q4R_TEST58=0` betrifft zusätzlich weitere Regler. Der manuelle Versuch `Q4R_DMTP_EXPERIMENT` ist kein Vergleich der automatischen Speicherentscheidung.
- Für den exakten früheren Binärstand das getrennte [Test58-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218745/artifacts/17461365759) verwenden. [Nano-Schutz, Muse und Flash-Breiten aus Test58](BUILD58.md) bleiben erhalten. Bei Nano eine begrenzte Wiederholung separat von einer vollständig beantworteten Aufgabe werten.

Die Änderungen enthalten keine Gufo-Optimierung aus #2273, #2274 oder #2277. Die [erste Studio-Serie](FIELD59.md) zeigt beide Drafter in Aktion. Kontrollierte Leistungs- und Qualitätstests sind offen. Die [lokale Auswertung](../verification/analysis59/EXPERIMENTS.md) ist optional. Rohlogs, Pfade, Gewichte und Gesprächsinhalte bleiben privat.
