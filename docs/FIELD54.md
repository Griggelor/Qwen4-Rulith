# Test54 im Echtsystem · Auswertung vom 21.12.2026

[Plan Test55](TEST55.md) · [Roadmap](ROADMAP.md) · [Prüfstand](STATUS.md) · [Bau Test54](TEST54.md)

13 private Studio-Protokolle aus zwei Übergaben, darunter vier Nachläufe. Windows x64, HIP, gfx1151. Referenz ist der im Server gemeldete [Bau e003f1f4](https://github.com/Griggelor/Qwen4-Rulith/tree/e003f1f49c1c08744fdeb6dd11789a8c6714c52a). Die Uhrzeiten stammen aus den Dateizeitstempeln in Berliner Zeit. Beobachtungen aus diesem System sind keine kontrollierte Gerätefreigabe. Die Originaldaten bleiben privat. Alle Zeilennummern im Folgenden beziehen sich auf die zusammengesetzte Engine dieses Baus.

## Flash Next EXL3 · zwei unterschiedliche Starts

1. **13:06:51 · Laden abgewiesen.** Die Konfiguration enthält MTP und DFlash2 jeweils mit eigener Dateiangabe. In `common/arg.cpp` (4328–4344) schreiben `-md` und `--spec-draft-model` in dasselbe Feld. Typangaben werden dagegen angehängt. Die Prüfung in `tools/server/server-context.cpp` (3030–3039) lehnt beide neuronalen Typen in diesem Einzelkontext ab und verweist auf den DMTP-Sidecar. Der Prozess endet nach rund 0,22 s mit Code 1. Das prüft weder den Inhalt der Q8_0-Datei noch ihre EXL3-Kompatibilität.
2. **13:06:53 · separater Retry.** Nur `ngram-mod` ist als spekulative Implementierung registriert. Die Meldung zur Initialisierung des spekulativen Kontexts kann also auch ohne neuronalen Kopf erscheinen. Kein MTP, kein DFlash2, kein Nachweis des Advanced-Routings. Frühe Klassifikation 0, später Flash mit `matched=0`, Projektor geladen, ein Slot, Checkpoint-Modus FULL und null RS-Rücknahmeschritte. Die letzte Anfrage verwendet Temperatur 0,6. Der Studio-interne Grund für die genaue Ersatzkonfiguration ist aus der Engine allein nicht ersichtlich.

Für die heutige [Dualvariante](DUAL45.md) sind ein einzelner MTP-Eintrag, ein getrennter zugelassener DFlash2-Sidecar, ein Textslot ohne Projektor und Greedy erforderlich. Ein zweites Paar von CLI-Argumenten stellt diese Trennung nicht her. Auch mit getrennten Pfaden wären Projektor und Sampling gesondert zu klären. Der [Einzeltest des DFlash2-Kopfs](FLASH45.md) muss separat stattfinden.

| Anfrage im Retry | Ausgabe | Verifikation | Beobachtung |
| --- | ---: | --- | --- |
| 1 | 92 | 0 Vorschläge | 32,26 t/s, kalter Prefill 8.675 Tokens in 7,097 s |
| 102 | 163 | 0 Vorschläge | 32,16 t/s |
| 269 | 1.446 | 109 von 120 in 40 Prüfungen | 33,69 t/s. Nur rund 7,5 % der Ausgabe stammen aus akzeptierten Vorschlägen. |
| 1618 | 509 beim letzten Fortschrittsbericht | 181 von 183 in 61 Prüfungen | 41,78 t/s bis dahin. Abbruch ohne Schlussmessung. |

Beim dritten Auftrag zählt die interne n-Gramm-Statistik 114 akzeptierte Tokens, die Anfrage 109 bei fünf Restores. Die Differenz passt zur gesonderten Replay-Korrektur um einen Token (10011–10015). Für die Nutzerbilanz gelten die Anfragezähler. Die Schlussstatistik des vierten Auftrags fehlt. Eine hohe Annahmequote bei wenigen Vorschlägen sagt wenig über die Gesamtlaufzeit aus.

## Stillstand bei der vierten Anfrage · oberste Priorität

10.468 Eingabetokens, davon 10.449 wiederverwendet. Bei 100 und 198 generierten Tokens gibt es noch keine Vorschläge. Bei 362 sind 102 von 102 akzeptiert, bei 509 dann 181 von 183 und eine Wiederherstellung. Zwischen dem letzten Bericht bei 2:00,771 und der Stornierung bei 6:08,111 liegen **247,34 Sekunden ohne weitere Fortschrittsmeldung**. Der Slot wird etwa 4 ms nach dem Abbruchsignal freigegeben. Der spätere Prozessstopp ist ein separates Ereignis. Der Kontextzähler steigt von 10.976 im letzten Bericht auf 10.988 bei Freigabe. Daraus lässt sich keine exakte letzte Ausgabelänge ableiten.

Nach einem Übergangsfenster kommen **80 aufeinanderfolgende vollständige Serverfenster** mit jeweils `rows = 3 × passes` und `draft_us = 0`. In Summe 4.319 Durchläufe, 12.957 Batchzeilen und 242,168 s erfasste Laufzeit, davon 178,205 s im Decode-Abschnitt. Das sind CPU-seitig gemessene Zeiten. Zeilen sind keine ausgegebenen Tokens. Das Muster zeigt fortgesetzte Rechenarbeit ohne protokollierten Fortschritt. Der Server verarbeitet den Abbruch. Ein feststehender GPU-Aufruf erklärt dieses Muster schlecht.

### Konkreter Schleifenpfad im Quellcode

Die folgende Zustandsfolge ist aus dem Code ableitbar. Das Protokoll enthält weder ein Endtoken-Merkmal noch den Replay-Zustand der betroffenen Durchläufe. Der Auslöser dieses konkreten Vorfalls bleibt daher eine Hypothese.

- Ein verworfener Rest erfordert in FULL eine Wiederherstellung. Ein bestätigtes Präfix kann mit einem vom Ziel bestimmten Endtoken (EOG) abschließen. Beispiel mit zwei Einträgen `[A, EOG]`.
- Der Server speichert diese Liste zum erneuten Einspielen, stellt Modell und Sampler wieder her und verlässt die Runde vor der Ausgabe (9874–9924). Ein vorhandener Vorschlag überspringt das neue Drafting (8002 ff.). Das letzte Zieltoken plus zwei Einträge benötigen drei Batchzeilen (1690–1742).
- Beim erneuten Einspielen kann `server_accept_replay` (489–510) die beiden bestätigten Einträge übernehmen und noch einen Bonus ziehen. Auch den alternativen Verifizierer in `common/sampling.cpp` (1698 ff.) prüfen. Die gemeinsame Abschneidelogik (9867 ff.) entfernt alles nach EOG. Übrig bleibt erneut `[A, EOG]`.
- Damit ergibt sich wieder `n_rollback = 2 + 1 − 2 = 1`. FULL stellt abermals denselben Zustand her. Die Ausgabe und die Aktualisierung von `n_gen` (10011–10074) werden nicht erreicht. Das erklärt sowohl die konstante Breite als auch die fehlende neue Draftzeit. Andere Wiederholungsursachen müssen über Zustandszähler abgrenzbar werden.

**Prüfauftrag für Test55** ist ein synthetischer Nachweis vor jeder Änderung sowie ein Regressionstest mit derselben Zustandsfolge danach. Ein externer Timeout allein würde den Zustandsfehler verdecken. Eine Endlosschleife darf auch bei anderen Draftern nicht möglich sein.

## Nano · neues Profil ist angekommen

Vier frühere Versuche erreichten die F32-Assertion, darunter einer ohne MTP und einer ohne Flash Attention. Ein weiterer endete vorzeitig. Um 13:03:48 und 13:04:12 melden beide neuen Starts `Q4R_PROFILE54 active=1` mit allen acht Anforderungen auf 1. `NEMO_HC_UNFUSED` steht jeweils auf −1, also ungesetzt. Die frühere Vermutung einer generell unterbrochenen BAT-Weitergabe trägt für diese Starts nicht.

Der erste Nachlauf scheitert nach etwa 19,75 s in der Graphreservierung beim Prüfen der fusionierten Hyper-Connections an `comb->type == GGML_TYPE_F32` in `ggml/src/ggml.c` (7069). Der zweite wird während des Ladens beendet. Insgesamt fünf gleichartige Fehler und zwei abgebrochene Ladevorgänge. Die Aktivierung belegt keinen erfolgreichen HIP-Dispatch. Die Assertion belegt einen von F32 abweichenden Typ. Der konkrete Typ und der betroffene Layer sind noch unbekannt. In `src/models/nemochonk.cpp` (356–380) übernehmen View und Transposition den Typ der kleinen Mischmatrix. Attention und FFN nutzen diesen Pfad. Der unfusionierte Vergleich steht aus.

## Vergleichswerte aus allen abgeschlossenen Anfragen

Kalter Prefill jeweils bei null wiederverwendeten Tokens. Decode als Summe der je Anfrage um den ersten Token verminderten Ausgabelängen geteilt durch die Summe der Decode-Zeiten. Annahme als Summe akzeptiert durch Summe angeboten. Getrennte Gruppen mit unterschiedlichen Aufgaben und Längen, kein kausaler Geschwindigkeitsvergleich.

| Modell und Start | Anfragen | Kalter Prefill in t/s | Decode in t/s | Annahme |
| --- | ---: | ---: | ---: | ---: |
| Flash MTP 12:19, kurz | 11 | 1.250 | 49,34 | 63,73 % |
| Flash MTP 12:44, kurz | 3 | 1.254 | 45,90 | 63,61 % |
| Flash MTP 12:44, 126–138k | 12 | 1.087 | 35,59 | 60,48 % |
| Flash n-Gramm 13:06, kurz | 3 | 1.222 | 33,46 | 90,83 % |
| Muse 12:26 | 17 | 409 | 23,54 | 58,93 % |
| Muse 12:53 | 2 | 403 | 25,42 | 76,52 % |

**Flash.** Für 126.203 Tokens wurden 116,11 s benötigt. Es fehlt eine frühere Langvergleichsgruppe. Beim MTP-Lauf sind 8.192 angefordert und umgesetzt, der Vorschlag von 2.048 war ohne aktives Prefill-Profil unverbindlich. Der Retry nutzt 2.048 bei geändertem Drafter. Hieraus folgt kein genereller Vorteil von 2.048. Die frühe Erkennung verlangt einen Dateityp, der im EXL3-Zielheader nicht ausgewiesen ist. Die Geometrie passt zu Flash. Das spätere MTP-Matching war erfolgreich. Der Projektor sperrt zusätzlich das frühe Textprofil. Die Laufzeitwahl prüft weitere Bedingungen einschließlich Sampling und Medienhistorie. Die klassische Flash-Suche ist bei den früheren MTP-Anfragen aktiv, Realtime45 dort aus.

**Muse.** Realtime45 und Advanced sind in beiden Läufen aktiv. Im längeren letzten Auftrag entfallen auf DFlash2 758/1.072 angenommene Vorschläge, auf exaktes Kopieren 521/542, auf Lexikon 9/12, Phrasen 4/8, Skipgram 0/4, Zähler 0/10 und Konsens 1/9. Zusammen 1.293/1.657. Zwischen zwei ausgewählten Zeitfenstern schwankt die Annahme von 3/16 auf 130/130. Die Route lässt sich keinem bestimmten Text sicher zuordnen. Seltene Treffergruppen benötigen größere Stichproben.

**Speicher.** Muse reserviert bei rund 262k Kontext und Batch/Microbatch 4.096 bei deaktivierter Speicherbegrenzung unter anderem 4.784,42 MiB ROCm-Host-Rechenpuffer, rund 3,48 GiB Ziel-KV und 520 MiB für fünf Schichtabgriffe. Die Modellpuffer liegen bei rund 13,89 GiB ROCm und 0,70 GiB Host für das Ziel sowie 1,74 GiB für den Drafter. Auf gemeinsamem Speicher ist die Summe kein gemessener Prozesshöchstwert. Bei 2.048 Zeilen wären für die fünf Abgriffe rechnerisch 260 MiB nötig. Die Gesamtersparnis bleibt zu messen.
