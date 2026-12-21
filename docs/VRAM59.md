# Flash Next und DFlash2 auf der Radeon 8060S

**21.12.2026** · [Test57 im Feld](FIELD57.md) · [Studio-Anleitung](BUILD59.md) · [Ausgangspunkt Test58](BUILD58.md) · [Entwicklungszweig](https://github.com/Griggelor/Qwen4-Rulith/tree/test59-vram) · [Quelländerung](https://github.com/Griggelor/Qwen4-Rulith/blob/test59-vram/research/test59/engine.patch) · [Kontrollfälle](https://github.com/Griggelor/Qwen4-Rulith/blob/test59-vram/verification/analysis59/vram.cpp)

## Was den zweiten Drafter blockiert hat

Die automatische Paarwahl prüft die beiden zusätzlichen Modelle **vor** ihrer Allokation. Zu diesem Zeitpunkt sind Zielmodell, dessen Kontext und der Vision-Projektor bereits geladen. Die vorhandene Belegung steckt damit schon im freien Speicherwert. Das Budget umfasst MTP und DFlash2 zusammen. Eine Messung bei bereits laufendem Einzel-MTP ist ein anderer Zeitpunkt.

| Test57, ein Start | Beobachtung | Bedeutung |
| --- | ---: | --- |
| Windows beim Start | 32.538 MiB gesamt | Entspricht der 32-GiB-Konfiguration für den Host |
| ROCm beim Start | 110.505 MiB gesamt | Andere Bezugsgröße als die vom Anwender beobachteten 96 GiB |
| N-Gramm-Tabelle | 37.231 MiB logisch | Direkte Lesezugriffe und bedarfsgesteuertes Laden aktiv. Die Zahl ist kein Nachweis dauerhaft belegter RAM-Seiten. |
| Zielmodell | 49 von 49 Schichten auf GPU, 61.575,93 MiB Modellpuffer auf ROCm0 | Vor der Initialisierung der Drafter. Weitere Puffer für Kontext und Rechenarbeit kommen hinzu. |
| Vor der Anlage des Zielkontextes | 47.064 MiB auf ROCm frei | Für die spätere Auswahl zu früh gemessen |
| Automatische Auswahl | 18.140 MiB frei, 4.880 MiB Reserve, 24.677 MiB geschätzt | Die Reserve passt zu 15 Prozent des Windows-RAM. Test57 wählte den kleineren freien Betrag. Es verblieben rund 13.260 MiB. |
| Rund 51 ms danach | 38.113 MiB auf ROCm frei | Vor dem Laden des einzelnen MTP. Kein zeitgleicher lokaler Windows-VRAM-Wert. |
| Einzel-MTP | 50 von 50 Schichten auf GPU, 2.437,01 MiB Modellpuffer auf ROCm0 | Nur MTP wurde geladen. DFlash2 erhielt gar keinen Allokationsversuch. |

Rein rechnerisch blieben bei 38.113 MiB nach der bisherigen HIP-Reserve von 16.575 MiB rund 21.538 MiB. Auch dieser spätere Wert hätte die frühere Schätzung von 24.677 MiB unterschritten. Der RAM war bei der Entscheidung ausschlaggebend. Ein Wechsel des Zählers allein hätte die alte Überschätzung des KV-Speichers nicht beseitigt.

Der direkte Zugriff auf die Tabelle bleibt erhalten. Der [Loader](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/src/llama-model-loader.cpp#L1096-L1130) unterscheidet den bedarfsgesteuerten Zugriff vom vollständigen Laden. Auch ein dateigestützter Zugriff kann echte RAM-Seiten, Arbeitspuffer und Dateicache beanspruchen. Der nominale Tabellenumfang wird im Paarbudget nie noch einmal abgezogen.

## Was Test58 bereits ändert

Bei bestätigter Geometrie rechnet Test58 mit einem MTP-Kopf und fünf lokalen DFlash2-Schichten mit Fenster 2.048. Bei Kontext 262.144 und Mikrobatch 2.048 sinkt der KV-Ansatz von 16.384 auf 3.072 MiB. Die folgende Rechnung arbeitet mit Beispielwerten für die getrennten Dateigrößen aus dem [Kontrollmodell](https://github.com/Griggelor/Qwen4-Rulith/blob/test58-nano-guard/verification/analysis58/budget58.cpp).

| Zusätzlich veranschlagter Posten | MiB |
| --- | ---: |
| MTP-Datei und DFlash2-Datei | 2.437 + 632 |
| Kontext einschließlich Sicherheitspuffer | 3.072 |
| Zwei vorsorglich mit voller Batchgröße berechnete Logit-Puffer | 3.880 |
| Arbeitsbereich | 320 |
| Weitere Reserve innerhalb der Bedarfsschätzung | 1.024 |
| **Gesamtschätzung** | **11.365** |

Der getrennte Ansatz 2.437 + 632 ist ein Rechenbeispiel zur Nachbildung der Summe, keine Vermessung der Dateien. Die beiden DFlash2-Dateien sind jeweils rund 622 MiB groß. Der MTP-Modellpuffer aus dem Log entspricht ebenfalls nicht zwingend der Dateigröße. Die Implementierung fragt die tatsächlichen Dateigrößen beim Start ab. Aus der alten Gesamtmeldung ergibt sich bei unveränderten übrigen Positionen 24.677 − 16.384 + 3.072 = 11.365 MiB.

Die 11.365 MiB entsprechen rund 11,10 GiB für **beide** Drafter. Die Zahl ist weder ein gemessener Mehrverbrauch noch die Größe von DFlash2 allein. Tatsächlich begrenzt die Laufzeit die Ausgabereihen der Draft-Kontexte. Ob die 3.880 MiB für Logits reduziert werden können, hängt von den realen Allokationen und Ausführungswegen ab.

Test58 verlangt zusätzlich, dass die gesamte Schätzung in **jede** der beiden Speichersichten passt. Je Sicht bleiben mindestens 2 GiB oder 15 Prozent des Gesamtwerts frei. Dieser doppelte Zulassungstest kann bei vollständiger GPU-Auslagerung berechtigte Starts verhindern. Die Rechnung addiert die Speicherwerte nicht. Im historischen Beispiel könnten die 13.260 MiB auf dem Host für die reduzierte Schätzung reichen. Ein Test58-Gerätelauf steht aus.

## Speicherentscheidung in Test59

- Nur für die automatische Flash-Next-Paarwahl unter Windows mit einem eindeutig zugeordneten ROCm-Gerät. Zielmodell und Draft-Auswahl müssen dasselbe Gerät verwenden. Die GGUF-Header müssen den MTP-Aufbau mit einer zusätzlichen Schicht und die fünf lokalen DFlash2-Schichten bestätigen. Die Schichtgrenze für vollständige Auslagerung beträgt in dieser Kombination 50 einschließlich Ausgabe. Im [direkten Draft-Lader](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/common/speculative.cpp) wird ein negativer Wert an die [Modellfunktion](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/src/llama-model.cpp#L2796-L2799) weitergegeben und bedeutet alle Schichten einschließlich Ausgabe. Die tatsächliche Platzierung wird separat geprüft.
- Für den GPU-Pfad müssen KV- und Operationsauslagerung aktiv sein. Die Aufteilung erfolgt schichtweise ohne Draft-Tensorvorgaben. Bei explizitem Teil-Offload, weiteren GPUs, abweichenden Metadaten oder einer abweichenden Gerätewahl bleibt bei aktiver Test58-Rechnung diese zuständig. Die neue Prüfung bezieht sich auf die automatische Auswahl. Der ältere manuell erzwungene Versuch `Q4R_DMTP_EXPERIMENT` ist davon ausgenommen.
- Für diesen Fall wird der volle Schätzwert einmal dem GPU-Budget zugeordnet. Die Windows-Hostseite behält eine gesonderte Notgrenze von 2 GiB für Betriebssystem, temporäre Daten und Übergaben. Der [Lader hält die Modelleingabe auf der CPU](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/src/llama-model.cpp#L1934-L1939). Für eine eigene `token_embd.weight` der beiden Drafter wird deren Größe laut Dateiverzeichnis vorab zusätzlich im RAM verlangt. Der GPU-Schätzwert bleibt konservativ und umfasst die vollständigen Dateien. Die übrigen GPU-Kosten werden auf dem Host nicht nochmals gefordert. Die logische N-Gramm-Größe wird nicht gesondert addiert. Beide Anzeigen können dieselben physischen Ressourcen betreffen. Kurzzeitige Spitzen und ein später sinkendes Budget bleiben Risiken.
- [GGML](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/ggml-cuda.cu#L9366-L9376) nutzt in der [HIP-Übersetzung](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/vendors/hip.h#L100) die Gerätedaten von HIP. [AMD](https://rocm.docs.amd.com/projects/HIP/en/latest/doxygen/html/group___memory.html) weist für Windows auf potenziell zu optimistische Werte von `hipMemGetInfo` hin. Für genau einen passenden 8060S-Adapter wird deshalb zusätzlich [DXGI LOCAL](https://learn.microsoft.com/en-us/windows/win32/api/dxgi1_4/ne-dxgi1_4-dxgi_memory_segment_group) abgefragt. Der engere Betrag aus HIP-frei und [Budget abzüglich CurrentUsage](https://learn.microsoft.com/en-us/windows/win32/api/dxgi1_4/ns-dxgi1_4-dxgi_query_video_memory_info) zählt. Das lokale Prozessbudget kann sich ändern. Es entspricht nicht zwingend der Anzeige des Task-Managers. Nichtlokaler Speicher wird nie aufgeschlagen.
- Bei zugeordneter LOCAL-Abfrage mit positivem Budget und gemeldeter Nutzung bleiben mindestens 2 GiB oder 15 Prozent des zusätzlichen Bedarfs als Abstand, je nachdem, was größer ist. Bei fehlender Windows-Messung gilt weiter die höhere HIP-Reserve von mindestens 15 Prozent des gesamten Gerätewerts und 2 GiB. Ein gemeldetes Nullbudget oder ein späterer Verlust der zuvor aktiven LOCAL-Messung führt zur Ablehnung bzw. Druckmeldung. Die 96-GiB-Angabe ist keine einprogrammierte Grenze.
- Nach dem Laden muss jeder Drafter auf demselben Gerät Modell- und Kontextpuffer belegen. Die Prüfung nutzt die [tatsächliche Aufschlüsselung](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/src/llama-ext.h#L65-L92) nach Puffertyp. Der [native Prüfer](../research/test59/engine.patch) kontrolliert alle Schichtzuordnungen, das Ausgabegerät und die Puffer der tatsächlich angelegten eigenen Tensoren. Nur die Eingabetabelle darf auf dem Host verbleiben. Ein auf dem Host fixierter Transferpuffer zählt nicht als GPU-Gewicht. Der gesamte als Kontext gemeldete Speicher muss auf der gewählten GPU liegen. Rechen- und Transferpuffer dürfen Hostanteile haben. Scheitert diese Prüfung, wird das Paar verworfen und `fallback=placement` gemeldet. Die freie Reserve wird erneut geprüft, ohne die bereits geladenen Gewichte nochmals abzuziehen. Fehler beim Paarstart führen wie bisher zum Einzel-MTP.
- An Anfragegrenzen und alle 32 Paarrunden fließt das aktuelle GPU-Budget in die Druckprüfung ein. Unter Druck werden DFlash2-Vorschläge ausgesetzt. Für die Rückkehr gelten mindestens 4 GiB frei auf beiden Seiten und die GPU-Reserve. Das Parken des zweiten Pfads entlädt keine Gewichte. Bei Bildern bleibt die bisherige MTP-Route bestehen.

**Beispiel mit 96 GiB und 79 GiB Belegung** unter der Annahme, dass beide Werte dieselbe lokale Budgetmessung vor dem Laden bezeichnen. 17 GiB freier Spielraum abzüglich 11,10 GiB Planbedarf und 2 GiB Abstand ergeben etwa 3,90 GiB rechnerischen Rest. Test58 ließe bei einem Gesamtwert von 96 GiB und 15 Prozent Reserve nur 2,60 GiB zur Verfügung. Mit den tatsächlich anders definierten HIP-Werten kann die Entscheidung anders ausfallen. Die Konfiguration wird live gemessen.

## Auswertung auf der Radeon 8060S

Im [ersten Studio-Lauf](FIELD59.md) waren vor dem Paar 38.113 MiB laut HIP frei, nach dem Laden 31.348 MiB. Beide Platzierungsprüfungen gelangen. Die kleinste beobachtete HIP-Reserve über alle 15 Stichproben lag bei 27.084 MiB freiem Speicher. `legacy58=1` zeigt, dass auch Test58 zugelassen hätte. Die Messung belegt weder das absolute Speichermaximum noch das Verhalten bei Speicherdruck.

| Marker | Aussage |
| --- | --- |
| `Q4R_HEAD59` | Format der eigenen Eingabe- und Ausgabetabelle, gemeinsames Tensorobjekt und Referenz auf einen weiteren Kontext |
| `Q4R_MEMORY56`, `Q4R_MEMORY58` | Vergleichsentscheidungen der Vorgänger. Bei aktivem Test59 allein nicht maßgeblich. |
| `Q4R_ADMISSION59` | `requested=1` erlaubt die Prüfung, `gpu=1` wählt sie tatsächlich aus. `legacy58` dokumentiert den früheren Vergleich. Bei `gpu=0` entscheidet hier Test58. |
| `Q4R_VRAM59` | Phase vor bzw. nach Laden und am Antwortende, HIP-Werte, LOCAL-Budget, Nutzung, Bedarf, Reserve, Ergebnis und Grund. Die Speicherwerte stehen in MiB. `host_input_mib` ist die vorab berücksichtigte Eingabetabelle. `dxgi=1` erfordert ein positives Budget und sichtbare Nutzung. |
| `Q4R_PLACEMENT59` | Je MTP und DFlash2 die Bytes für Modell, Kontext und Rechenpuffer auf dem gewählten Gerät und in den übrigen Puffern. `kv` erfasst die Kontextkategorie. `weights=1` zeigt bestandene Gewichtsprüfung, `ok=1` die vollständige Platzierungsprüfung je Drafter. |
| `Q4R_LOAD56`, `Q4R_MODE56`, `Q4R_DUAL_CYCLE` | Tatsächlich geladener Modus, Wechsel und ausgeführte Vorschläge beider Köpfe |
| `Q4R_PRESSURE59` | Wechsel des Druckzustands. Ausgewählte Stichproben können kurze Spitzen übersehen. |

Für die Gegenprobe im neuen Stand setzt `Q4R_VRAM59=0` die Speicherwahl auf Test58 zurück. `Q4R_TEST59=0` deaktiviert die neue Steuerung insgesamt. Die älteren Schalter behalten Vorrang. Test58 selbst enthält die neuen Marker und Schalter noch nicht.

## Zurückgestellte Gufo-Vorschläge vom 21.12.2026

Die folgende Bewertung ist ein Archiv der Voruntersuchung. Keiner der drei Vorschläge fließt in Test59 ein. Die Prozentwerte aus den fremden Tests sind keine Messergebnisse von Qwen4-Rulith.

### [#2273 · Dauerhafte Rate der DFlash2-Verifikation](https://github.com/gufo-org/gufo/pull/2273)

Geschlossen ohne Merge. Der [Änderungsvorschlag](https://github.com/gufo-org/gufo/pull/2273/files) schaltet eine vorhandene Optimierung für Flash Next ein. Das Replay modellierte +1,6 Prozent bei Greedy und +0,9 Prozent bei Sampling. In der [späteren Gegenprobe auf gfx1151](https://github.com/gufo-org/gufo/pull/2273#issuecomment-7909800109) erreichte eine Sitzung +0,3 Prozent Greedy bzw. +2,2 Prozent bei Standardsampling. Bei vier gleichzeitigen Sitzungen mit aktiver Denkphase fiel die Rate um 1,3 bis 1,6 Prozent.

Für unseren einzelnen Slot ist der Ansatz relevant. Test58 glättet Zeit und Ausgabe getrennt im **einzelnen MTP-Pfad**. Die Paarsteuerung in `policy56.h` glättet weiterhin einzelne Zeitquotienten. Der nächste Vergleich muss die gesamte verifizierte Ausgabe pro Gesamtzeit samt Nachholkosten erfassen. Pro Kontextbereich, Sampler und Quelle auswerten. Vorher belegen, dass DFlash2 tatsächlich Vorschläge lieferte.

### [#2274 · Gewichte direkt verwenden](https://github.com/gufo-org/gufo/pull/2274)

[In Gufo integriert](https://github.com/gufo-org/gufo/commit/fba3378ebdade9885143a72be4213ddc6814384c). Passende BF16-Eingabetabellen und Q6_K-Ausgabeköpfe können ohne zusätzliche Q8_0-Konvertierung verwendet werden. Die gemeldeten 1.355 MB betreffen die passende Kombination. Der Q6_K-Kopf ersetzt die zusätzliche Q8_0-Kopie in diesem Gufo-Pfad nur ohne MTP. Der genannte Flash-Next-Vergleich mit Q8_0 für beide Tabellen ist eine andere Konfiguration.

Das Test57-Zielmodell meldet EXL3- und Q8_0-Tensoren, keine BF16- oder Q6_K-Tensoren. Der getrennte MTP hat ein anderes Typeninventar. Die [DFlash-Implementierung](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/src/models/dflash.cpp#L1068-L1081) kann fehlende Ausgabetabellen bereits aus dem Zielkontext verwenden. Auch bei der [Eingabe](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/src/models/dflash.cpp#L923-L935) gibt es diesen Weg. Die [unabhängige Prüfung der GGUF-Verzeichnisse](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50870909608) hat die SHA-256-Werte beider freigegebenen Q8_0-Dateien bestätigt. Der [Leser](https://github.com/Griggelor/Qwen4-Rulith/blob/test59-vram/verification/test59/tables.py) erfasst auch anders benannte Tabellen mit entsprechender Form.

| DFlash2 | Bytes | Tensoren | Eigene `token_embd.weight` oder `output.weight` | Vollständige Tabellen mit 2.560 × 248.320 Einträgen |
| --- | ---: | ---: | --- | ---: |
| incoai | 652.101.024 | 81 | keine | 0 |
| skeggsguy | 652.100.992 | 81 | keine | 0 |

Der DFlash-Graph greift für diese beiden Dateien auf die Tabellen des Zielmodells zu. Das belegt die logische Wiederverwendung. Es schließt separate Umformatierungen oder temporäre Kopien im Backend nicht aus. Den MTP-Kopf separat betrachten. Keine pauschale Einsparung in die Rechnung aufnehmen.

### [#2277 · Exakte Vorauswahl vor der Tokenprüfung](https://github.com/gufo-org/gufo/pull/2277)

[In Gufo integriert](https://github.com/gufo-org/gufo/commit/ee3b22d614e02673074cea0b480e54f1cc229844). Ein geeigneter separater Q8_0-Ausgabekopf wird im vorhandenen Speicher umgeordnet. Eine obere Schranke kann Zeilen sicher ausschließen. Verbleibende Kandidaten und von Strafen betroffene Tokens werden exakt berechnet. Für Flash Next meldete Gufo in zwei alternierenden HTTP-Runden 1,4 bzw. 1,7 Prozent kürzere Gesamtzeit mit MTP und 1,4 bzw. 0,9 Prozent mit DFlash2 für Greedy bzw. Sampling. Die verglichenen Ausgaben waren identisch.

Der vorhandene Diagnosepfad aus Test54 ist auf einzelne direkte Nano-Zeilen beschränkt. Für Flash Next erst die Eignung des konkreten Kopfes prüfen. Die Breite 2.560 allein reicht nicht. Skalen, Zeilengruppen, geteilte Gewichte und alle Verbraucher der Tabelle sind zu berücksichtigen. Vor einer Aktivierung im Rulith-Backend erst im Schattenbetrieb gegen vollständige Logits testen. Bei Grammatik, Logit-Bias, angeforderten Logprobs, nicht unterstützten Samplern oder fehlendem Beweis bleibt die vollständige Berechnung maßgeblich. Die Gufo-Kernel wurden nicht übernommen.

## Reproduktion

[Test59-Baustand](https://github.com/Griggelor/Qwen4-Rulith/commit/87ce97c88191b11e1ff9f9b36cdf7aab7af29d23) · [Windows](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874265113) · [Kontrollfälle auf Linux](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874781255) · [Lokale Logauswertung](../verification/analysis59/report.py)

[Vorprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50870718625) · [Früherer Quellstand](https://github.com/Griggelor/Qwen4-Rulith/commit/1d6f462bf70b4a23805bdb024216691e25626c95)

Der [Windows-Ablauf](https://github.com/Griggelor/Qwen4-Rulith/blob/test59-vram/.github/workflows/test59-vram.yml) prüft zuerst die bisherige Quellkette und das neue Inventar. Er führt die Rechenfälle aus, kompiliert den Windows-CPU-Server mit DXGI-Pfad und prüft Start und Medienverarbeitung. Die erste Studio-Serie ergänzt den Nachweis der HIP-Platzierung. Gepaarte Leistungsmessungen stehen aus. Rohlogs, Pfade, Gewichte und Gesprächsinhalte bleiben privat.
