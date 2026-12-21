# Test57 · Entwicklung und Nachweise

[Studio-ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826604971/artifacts/17450841573) · [Prüfsummen](PORTABLE.md) · [Status](STATUS.md) · [Reproduktionsprotokoll](BENCHMARK_PROTOCOL.md) · [Roadmap](ROADMAP.md) · [Test57 im Feld](FIELD57.md) · [Test55 im Feld](FIELD55.md)

## In Studio prüfen

1. Beide ZIP-Ebenen in einen neuen Ordner entpacken und in Unsloth Studio dessen `hip` wählen. `.kpack` liegt direkt neben `hip`. Die bisherigen Modelle und den alten Engine-Ordner unverändert behalten. Den letzten Start am Eintrag `Q4R_TEST57 build=41730bff88220a8923eda80484b6f950a3af3fc6` erkennen.
2. **Nano** zuerst mit dem bekannten kleinen Chat laden. Danach denselben zurückgespulten großen Verlauf mit Bildern aufrufen und genau auf den ersten Slot, die ersten Prefill-Zeilen und eine mögliche Meldung der Eingabeaufbereitung achten. Die Größenangabe für Flash ist kein verlässlicher Nano-Tokenzähler. Im ersten Test57-Feldlauf zählte der Server den großen Verlauf ohne Projektor als Text. Der getrennte kurze Bildtest mit Projektor gelang. Die Engine konvertiert keine Bilder stillschweigend in Text. Bei einer Bildablehnung den bildfreien Verlauf als separate Kontrolle behandeln.
3. **Flash Next** mit einem Slot, dem Vision-Projektor und Temperatur 0,6 laden. Für die automatische Suche im Profil keinen einzelnen Drafter erzwingen. Genau einen geeigneten MTP und eine zugelassene DFlash2-Datei im Modellordner belassen. Die [Test56-Ladebedingungen und Speichergrenzen](BUILD56.md#voraussetzungen-und-rückfall) gelten weiter. Explizite Wahl und eindeutige Paarangaben werden respektiert. Bei doppelten Lade- oder Draft-Grenzwerten im Studio-Profil nur die beabsichtigte Angabe behalten. Das Paket ändert keine gespeicherten Studio-Profile.
4. **Muse** mit demselben Modell, DFlash2 und dem bisherigen Kontext testen. Ein kalter Start über 8.659 Eingabezeilen und eine lange Kopieraufgabe sind die Vergleichsfälle. Zusätzliche Synchronisation nur für eine getrennte Messung aktivieren.

| Flash-Anfrage | Nachweis bei zugelassenem Paar |
| --- | --- |
| Text mit geladenem Projektor | `Q4R_LOAD56 mode=dual` und `Q4R_MODE56 mode=dual`. Erst `Q4R_DUAL_CYCLE` mit angebotenen Tokens belegt Arbeit der Köpfe. |
| Erstes Bild | `mode=mtp image=1` in den jeweiligen Feldern. Bei geeigneter Anfrage meldet `Q4R_VISION57` die Werte `route=1`, `skip_copy=1` und `parked=1`. |
| Folgefrage mit gleicher Bildhistorie | Wiederverwendetes Medienpräfix und endgültigen Cachezähler prüfen. Ein erneuter Bild-Decode ist bei vollständiger Übernahme überflüssig. |
| Weiteres Bild | Die Zahl der neuen Bild-Decodes und den Positionsfortschritt mit `Q4R_IMAGE57` erfassen. |
| Neuer bildfreier Text | `Q4R_MODE56 mode=dual changed=1`, solange Budget und Anfrage die Paarwahl erlauben. |

Ein tatsächlicher Moduswechsel verwirft den bisherigen Präfixzustand. Aufeinanderfolgende Bildanfragen dürfen ihn weiterverwenden. Bei festem Seed und positiver Temperatur bleibt der neue Realtime-Bildpfad aus. Für den normalen automatischen Versuch den Seed offenlassen. Bei Audio, LoRA, ungewöhnlicher Samplingkonfiguration oder Speicherdruck kann der Standardpfad greifen. DFlash2 bleibt ein Text-Drafter. Für reale M-RoPE-Gitter die [Positionsbefunde aus Test55](FIELD55.md) und die neuen Messpunkte heranziehen. Die Warnungen bleiben sichtbar.

## 21.12.2026 · Erster Integrationsstand

Das Overlay in [research/test57](../research/test57) prüft den vollständigen Test56-Stand und die zwei zusätzlichen unveränderten Upstream-Dateien vor dem Patch. Die [Windows-Pipeline](../.github/workflows/test57.yml) baut alle acht nativen DLLs. Der private Chat wird weder kopiert noch als Testmaterial eingecheckt.

- **Nano.** Ausschließlich das genaue Tekken-num3-Muster erhält einen iterativen Pfad. Er arbeitet mit denselben Unicode-Klassen und berücksichtigt vorherige Segmentgrenzen. Zahlen werden von rechts in Dreiergruppen geteilt. Lokale Differenzprüfung mit 28.000 kurzen Fällen und Stresslauf mit 1.065.000 Bytes. Bei aktivem Maskentrace werden die ersten 16 Graphen pro Thread und dann jeder 512. inspiziert. Volldiagnose über `Q4R_MASK57_VERBOSE=1`.
- **Windows-CPU.** [Stacklauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50825156771) mit `--load-mode none` zeigt den GDN-Pfad auch beim Ziel allein. Die Metadaten enthalten bereits absolute Record-Nummern. Die CPU folgt nun dem vorhandenen HIP-Vertrag, prüft Bereiche und schreibt bei Ausgabezeile −1 ausschließlich neue Records. HIP-Code und Modellauswahl bleiben dabei unverändert.
- **Flash Next.** Die Paarsteuerung aus Test56 bleibt bei geeignetem Text aktiv. Reine Bildhistorie mit gültigem MTP darf jetzt die Einzelsteuerung und Textsuche verwenden. Ungültige Tokens grenzen Textbereiche ab. Das drafterseitige Kopieren der gesamten Textgeschichte entfällt bei geeignetem reinem MTP. Der Bildpfad bleibt bei Audio, unklaren Medien, LoRA und ungeeigneten Samplern gesperrt. Einzelbild-Batches verwenden die vorhandene unveränderte Eingabe direkt. `Q4R_IMAGE57` trennt Kodierung und Decode einschließlich spekulativem Callback, `Q4R_VISION57` zeigt die gewählte Route. Bildpositionen, Sequenzzustand und Zielprüfung werden nicht umgeschrieben.
- **Muse.** Die fünf Schichtausgaben verwenden vorberechnete Zeilenabstände. Die Schleife ist lokal bytegleich zur Referenz. `Q4R_MUSE57_TRACE=1` zählt Zeit je Größenklasse. Zusätzliches `Q4R_MUSE57_FENCE=1` synchronisiert zur Diagnose und verändert die Messbedingungen.
- **Breite.** Die Einzelsteuerung misst Zeit je ausgegebenem Token und prüft weitere zulässige Breiten wiederholt. Exakte Kopien behalten die eigene Grenze bis sieben. Schwache Zusatzsuchen pausieren und erhalten neue Proben. Der Paarcontroller und explizite Muse-Steuerungen behalten ihre eigene Breitenwahl. `Q4R_VISION57=0` schaltet die Bildoptimierungen ab. `Q4R_TEST57=0` deaktiviert auch die neue Einzelsteuerung und stellt den ausführlichen Maskentrace wieder her. Tokenizer- und CPU-Korrektur bleiben aktiv.

Die [isolierten CPU-Versuche](../verification/analysis57) verwenden kleine synthetische Modelle und einen gesonderten Testserver. Solche Zulassungen dürfen nicht in das Studio-Paket gelangen. Gerätegeschwindigkeit und semantische Qualität erfordern Originalgewichte.

## Ergänzte Windows-Prüfungen

Nach dem erfolgreichen [Hostlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50827035570) ergänzt [nano_http.py](../verification/analysis57/nano_http.py) den realen HTTP-Tokenizer. Das generierte kleine Nano-Modell enthält ein künstliches GPT-2-Bytevokabular mit 272 Einträgen und dem originalen Pre-Tokenizer-Namen. Eingaben mit Textmarkern und zwei lange Wiederholungen testen die ausgegebenen IDs. Die Kontextgröße von 512 wird nur für die kurzen Kontrollantworten verwendet. Die langen Eingaben laufen über `/tokenize`. Der PNG-Test verwendet dagegen einen echten CLIP-Projektor mit Zufallsgewichten, eine Folgefrage, ein zweites verschiedenes Bild und einen separaten Durchlauf mit abgeschalteter Bildoptimierung.

## Kontrollen vom 21.12.2026

Im [Test55-Originalpaket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50828642674) bestehen die kurzen ID-Proben und die gemischte Eingabe mit 130.014 IDs. Der direkt folgende Ziffernblock aus 130.000 Wiederholungen von `123` erzeugt HTTP 500 mit exakt derselben Regex-Fehlerklasse wie im Feld. Der [isolierte Test57-Server](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50827799426) verarbeitet beide Fälle und 130.000 gleiche Buchstaben korrekt. Im selben Prozess sind eine normale und eine gestreamte Folgeantwort erfolgreich. Ein großer Chat kann den Fehler begünstigen. Der Verlauf allein belegt weder eine feste Grenze noch einen bestimmten Auslöser im privaten Chat.

**Stichprobe der Sampler.** Pro Temperatur fünf Anfragen mit je 64 Ausgabetokens. Greedy sind alle fünf identisch. Bei 0,6 stimmen die vier Paaranfragen einschließlich der Rückkehr aus dem Einzelpfad mit dem unabhängigen Ziel überein. Bei der Anfrage mit Logprobs nimmt der MTP-Einzelpfad die eigenen Zufallsströme für Vorschläge und Prüfung. Hier unterscheiden sich 55 von 64 IDs gegenüber der direkten Zielrechnung. Die Folge stimmt exakt mit dem isolierten MTP-Server überein. Mit abgeschaltetem p/q-Sampling stimmen alle fünf Anfragen mit dem Ziel überein. Der reguläre Sampler bleibt unverändert. Dieses Ergebnis garantiert keine identische Zufallsfolge über verschiedene Samplingverfahren.

**Bildübergabe.** Die native Server-API erzeugt pro Start einen Medienmarker. Der Prüfclient fragt diesen über `/props` ab. Beim Wechsel vom Text zum Bild wechselt der Modus von `dual` auf `mtp`. Die Folgefrage verwendet 61 gecachte Positionen einschließlich des Bilds wieder. Eine abweichende zweite Bildanfrage startet in dieser Probe mit kaltem Präfix. Bei reinem Text übernimmt wieder das Paar. Die zusätzliche Greedy-Probe setzt den Verlauf mit einem weiteren Bild unverändert fort und prüft diesen Fall gesondert.

Der [zusätzliche Prüfablauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50828891190) vergleicht eine vollständig fortgesetzte Bildhistorie mit fünf unabhängigen kalten Zielanfragen. Mit aktivem Routing enthalten die beiden späteren Bildanfragen 61 und 93 bereits verarbeitete Positionen. Zwei Bild-Decodes genügen. Die kalte Kontrolle braucht vier. Alle 80 Greedy-Tokens sind gleich. Das Testmodell verwendet einen kleinen CLIP-Projektor und Zufallsgewichte. Diese Kontrolle qualifiziert weder die Bildqualität des Flash-Modells noch seine M-RoPE-Geometrie.

## Vollständiger Text-Prefill unter Windows

Der [gesonderte CPU-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50829315495) baut die Engine aus dem unveränderten Test57-Overlay. Ein generiertes Nano-Modell mit einer auf 131.072 gesetzten Testkontextlänge erhält denselben langen Ziffernfall mit angepasster Länge für das BOS-Token. `/completion` meldet bei allen sechs Anfragen genau die geforderten Eingabelängen, null Cache, keine Kürzung und zwölf Ausgabetokens.

| Kalte Eingabe | Ziel allein | Internes MTP |
| --- | --- | --- |
| 7.225 | PASS | PASS, dieselben zwölf IDs |
| 7.359 | PASS | PASS, dieselben zwölf IDs |
| 130.000 | Nicht Teil dieser Probe | PASS, 27 vorgeschlagene Tokens |
| 141 im selben Prozess danach | Nicht Teil dieser Probe | PASS, 27 vorgeschlagene Tokens |

Der große Test führt die Tokenisierung, Slot-Zuteilung, Prefill-Batches und Generierung tatsächlich aus. Er verwendet weder Originalgewichte noch Bildblöcke oder GPU-Offload. Die lange Eingabe hat keine Aussagekraft für die Modellqualität oder die Geschwindigkeit auf der 8060S.

## Auslieferung

Der [HIP-Vollbau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826604971) hat das [Studio-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826604971/artifacts/17450841573) exportiert. Der [unabhängige Audit](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50831610005) prüft das neu heruntergeladene Archiv gegen die Quellstände und den separat erzeugten DLL-Bericht. [Prüfsummen und Ablaufdatum](PORTABLE.md).

Der [Paketvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50832008729) prüft Test45, 48, 49, 52, 53, 54, 55, 56 und 57. Muse im Zielbetrieb und Nano mit F16- und Q8-Cache liefern die erwarteten Greedy-IDs. Bei Nano gilt dies mit und ohne MTP. Die asymmetrische F32-Kontrolle stimmt von Test54 bis Test57 jeweils bei gleicher Flash-Attention-Einstellung überein. Das heruntergeladene Test57-Paket besteht die langen Tokenizerproben, normale und gestreamte Folgeantworten sowie die beiden kalten Prefills mit 7.225 und 7.359 Tokens. Die vollständige 130.000er Generierung wurde im separaten CPU-Bau geprüft. Die echten DFlash2-Dateien bestehen die Startprüfung mit generierten Ziel- und MTP-Headern. Die letzte Kontrolle deckt Prozesszähler, wiederverwendetes Präfix, Abbruch und Wiederanfrage ab.

Die nachfolgenden Commits auf dem Test57-Zweig ändern Prüfungen und Dokumentation. Der für das Paket maßgebliche [Quellstand](https://github.com/Griggelor/Qwen4-Rulith/tree/41730bff88220a8923eda80484b6f950a3af3fc6) bleibt fest.
