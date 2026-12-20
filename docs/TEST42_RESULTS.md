# Test42 auf der Radeon 8060S

20. Dezember 2026 · [Paket und Schalter](TEST42.md) · [Test40 zum Vergleich](TEST40_RESULTS.md) · [Auswertung](../verification/analysis42/README.md#log-analysis)

**Für den nächsten Alltagslauf** würde ich Muse mit DFlash-2 auf Auto bis 3 und beiden Batches auf 2.048 stellen. Für Nano ebenfalls 2.048 / 2.048 wählen. Bei Flash Next bleiben Q8_0 für K und V, Auto bis 3 und das Wörterbuch die Referenz. Die Flash-Läufe vertrugen 8.192 / 8.192. Das sind Empfehlungen aus den Messungen. Die Engine und die Studio-Vorgaben bleiben unverändert.

## Was die 15 Protokolle belegen

Die Kennungen A01 bis A15 folgen der Aufnahmezeit. A01–A09 ordne ich anhand der Nutzerangabe und der älteren Marker Test40 zu. A10 enthält nur eine Endmeldung. A11–A15 enthalten Test42-spezifische Marker. Der gemeinsame Upstream-Hash allein trennt die Builds nicht. Die 39 Abschlusszeilen enthalten 37 vergleichbar erfasste Antworten aus acht vollständigen Sitzungen. 12 davon stammen aus vier Test42-Sitzungen. A03 enthält zwei Abschlüsse zwischen Abbrüchen und bleibt separat. Ein regulärer Stopp des Studio-Prozesses kann ebenfalls `reason=killed` melden.

| Lauf | Engine, Ziel, Einstellung | Batch / physisch | Abschlüsse | Einordnung |
| --- | --- | ---: | ---: | --- |
| A01 | Test40 Muse M4 | 2.048 / 2.048 | 2 | vollständig |
| A02 | Test40 Muse M3 | 8.192 / 8.192 | 3 | vollständig |
| A03 | Test40 Muse M3 | 8.192 / 8.192 | 2 | drei Abbrüche, Präfixwechsel, aus Zeitvergleich entfernt |
| A04 | Test40 Flash Next Q8_0 | 8.192 / 8.192 | 17 | drei kurze, 14 lange Antworten |
| A05 | Test40 Nano MTP3 | 2.048 / 2.048 | 3 | vollständig |
| A06–A08 | Test40 Nano mit MTP3, zweimal ohne MTP | 8.192 / 8.192 | 0 | dreimal derselbe HIP-Fehler |
| A09 | Test40 Nano | 2.024 / 2.024 | 0 | abgebrochen |
| A10 | unbekannt | — | 0 | keine Messdaten |
| A11 | Test42 Muse M4 | 4.096 / 4.096 | 0 | Abbruch während der Ausgabe, nur Teilfenster |
| A12 | Test42 Muse M3 | 4.096 / 4.096 | 5 | vollständig |
| A13 | Test42 Flash Next Q8_0 | 8.192 / 8.192 | 3 | vollständig |
| A14 | Test42 Flash Next F16 | 8.192 / 8.192 | 2 | vollständig |
| A15 | Test42 Nano MTP3 | 2.048 / 2.048 | 2 | vollständig |

Alle Zeitvergleiche betreffen die gemeldete Serverarbeit in Studio auf demselben Gerät mit einem Slot. Aktivzeit ist Prefill plus Decode ohne Modellstart und Nutzerpausen. Das erste Ausgabetoken zählt zum Prefill. Der zeitlich gemessene Durchsatz ist `(Ausgabe − Anzahl Antworten) / Decode-Sekunden`. Gleiche Promptlängen belegen keine Tokenidentität. Unterschiedliche Antworten, Verlauf und Trefferquoten verhindern ein kontrolliertes A/B.

### Erste Anfrage ohne wiederverwendetes Präfix

| Lauf | Eingabe | Prefill s | Prefill Token/s | Ausgabe | Decode s | Decode Token/s | Aktiv s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A01 Muse | 8.806 | 21,457 | 410,40 | 1.989 | 89,152 | 22,30 | 110,609 |
| A02 Muse | 8.806 | 22,226 | 396,19 | 1.214 | 47,575 | 25,50 | 69,802 |
| A04 Flash Q8 | 8.838 | 7,171 | 1.232,48 | 1.586 | 28,879 | 54,88 | 36,050 |
| A05 Nano | 7.359 | 24,325 | 302,53 | 850 | 23,665 | 35,88 | 47,990 |
| A12 Muse | 8.806 | 21,944 | 401,29 | 871 | 42,493 | 20,47 | 64,438 |
| A13 Flash Q8 | 8.838 | 7,140 | 1.237,84 | 1.552 | 27,545 | 56,31 | 34,685 |
| A14 Flash F16 | 8.838 | 7,114 | 1.242,42 | 3.191 | 60,112 | 53,07 | 67,226 |
| A15 Nano | 7.359 | 23,445 | 313,89 | 1.458 | 41,320 | 35,26 | 64,765 |

Flash Q8 erledigte A13 in 29,75 s weniger aktiver Serverzeit als Muse A12, obwohl die erste Antwort 681 Token länger ausfiel. Davon entfallen 14,80 s auf das Einlesen. Die Ausgabelänge von Flash F16 war mehr als doppelt so hoch wie bei Flash Q8. Die Zeit bis zur vollständigen Antwort ist hier ein schlechter Einzelindikator für den Cachetyp.

## Muse zwischen 11 und 46 Token/s

M4 bezeichnet das geladene Maximum. In A11 und A12 protokolliert `Q4R_MUSE39_LIMIT` für Laufzeit und Slot-Tabelle jeweils 3. Der adaptive [Regler](TEST42_DRAFT.md) war aktiv. A11 reservierte maximal fünf Ausgabezeilen, A12 vier. Die beobachteten Test42-Prüfungen liefen mit zwei bis vier Zeilen einschließlich der zusätzlichen Zielzeile. Ein Durchlauf mit vier tatsächlich angebotenen DFlash-Token ist hier nicht belegt.

Nach 128 Runden hatte A11 218 zeitlich gezählte Token erzeugt, A12 bereits 240. A11 meldete zuletzt 16,34 Token/s über 241 Ausgabetoken und endete dann mit einer Abbruchmeldung. In A12 sank die Rate bei derselben Aufgabe zunächst noch tiefer und stieg später stark.

| Teilfenster der ersten Antwort | Zeit s | Runden | angenommen / angeboten | Ausgabetoken im Fenster | ms / Runde | Token/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A11 M4 bis Token 197 | 3,046 | 31 | 11 / 73 | 42 | 98,26 | 13,79 |
| A12 M3 bis Token 306 | 3,070 | 32 | 3 / 72 | 35 | 95,93 | 11,40 |
| A12 M3 bis Token 841 | 3,021 | 35 | 105 / 105 | 140 | 86,32 | 46,34 |

**Bei 32 Prüfungen mit nur drei Treffern kommen 35 Token heraus. Bei 35 Prüfungen mit je drei Treffern sind es 140.** Der Großteil der Schwankung ist damit erklärt. Auch A01 und A02 enthielten langsame Fenster mit 13,29 und 13,93 Token/s. A12 brauchte über alle Antworten 96,08 ms je Runde bei 23,68 Token/s. A01 lag bei 98,52 ms und 23,12 Token/s, A02 bei 99,67 ms und 23,37 Token/s. Ein genereller Rückschritt oder ein gesicherter Geschwindigkeitsgewinn lässt sich daraus nicht ableiten.

### Welchen Anteil hatte das Wörterbuch?

| A12 | Ausgabe | Decode s | Token/s | Runden | angenommen gesamt | davon exakt | Lexikon und Phrasen | DFlash-2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 871 | 42,493 | 20,47 | 449 | 421 | 197 | 4 | 220 |
| 2 | 579 | 19,191 | 30,12 | 192 | 386 | 219 | 6 | 161 |
| 3 | 334 | 8,617 | 38,64 | 93 | 240 | 225 | 5 | 10 |
| 4 | 444 | 19,985 | 22,17 | 204 | 239 | 26 | 6 | 207 |
| 5 | 721 | 34,047 | 21,15 | 356 | 364 | 38 | 18 | 308 |

In Antwort 3 lieferte das Wörterbuch **230 der 240 angenommenen Vorschläge**. Die 79 Wörterbuchrunden brachten einschließlich ihres Zieltokens 309 der 333 zeitlich gemessenen Token. Unter den exakten Treffern wurden 75 Fortsetzungen einer bereits erkannten Kopie registriert. Die einzelnen Zeitfenster melden keine vollständige Quellenaufteilung. Eine engere Zuordnung erlaubt der Zwischenstand nach 384 Runden der ersten Antwort. Bis dahin gab es 23 exakte Übernahmen. In den letzten 65 Runden kamen 174 weitere hinzu, bei insgesamt 246 neuen Token in rund 5,73 s.

Auch die Reduktion der Tiefe ist messbar. In der ersten Antwort akzeptierte Muse nur 220 von 728 DFlash-Vorschlägen (30,2 %). Der Regler nutzte Tiefe 1, 2 und 3 in 100, 200 und 76 Modellrunden. Auf die schwierigste Passage folgte eine protokollierte Entscheidung für Tiefe 1. Die Rechnung bis zur Annahme ergab für die drei Tiefen 14,12, 17,35 und 17,56 Token/s. Eine niedrige Quote rechtfertigt den Vergleich mit kürzeren Vorschlägen. Weniger Vorschläge allein sparen hier wenig Zeit pro Zielprüfung. Ein Lauf ganz ohne Drafter fehlt.

In allen zwölf abgeschlossenen Test42-Anfragen war `Q4R_COPY42 active=1 cap=3 wide=0`. Die [neue Fortsetzungssuche](TEST42_COPY.md) kam zum Einsatz. Breiten 4 bis 7 kamen in keiner dieser Anfragen zum Einsatz. Für ihren möglichen Mehrwert fehlt damit ein Gerätevergleich. Die 232, 71, 213 und 70 Kettentreffer in A12 bis A15 sind Suchereignisse. Sie dürfen nicht ein zweites Mal den angenommenen Token zugeschlagen werden.

## RAM und SSD während des Prefills

Der Ryzen AI Max+ PRO 395 meldet für die CPU 32.538 MiB, davon in A12 beim Start 20.478 MiB frei. Die GPU meldet 110.505 MiB. Auf dieser [AMD-Plattform mit gemeinsamem Speicher](https://www.amd.com/en/blogs/2025/amd-ryzen-ai-max-395-processor-breakthrough-ai-.html) darf man beide Angaben nicht als unabhängige Speicherbestände addieren. Die folgenden Werte stehen jeweils für einen vom Scheduler ausgewiesenen `ROCm_Host compute buffer` des Zielmodells. Mehrere Meldungen nach Neuplanung werden nicht addiert. Kapazität, tatsächlich berührte Speicherseiten und Windows-Arbeitssatz sind verschiedene Größen.

| Zielmodell bei 262.144 Kontextplätzen | 2.048 / 2.048 | 4.096 / 4.096 | 8.192 / 8.192 |
| --- | ---: | ---: | ---: |
| Muse | 2.375,71 MiB | 4.784,42 MiB | 9.396,84 MiB |
| Nano | 2.227,13 MiB | offen | 8.604,52 MiB vor Fehler |
| Flash Next | offen | offen | 517,32 MiB |

- Muse lag mit 53/53 Zielschichten und 6/6 Drafter-Schichten auf der GPU. Die ROCm-Modellpuffer hatten 14.225,66 und 1.784,23 MiB. Zusätzlich meldete der Host 721,42 MiB für das Modell und 16,58 MiB Rechenpuffer für DFlash. Nano meldete 42/42 Schichten, 51.791,84 MiB auf ROCm und 816,00 MiB Host-Modellpuffer.
- Bei Muse vermeidet der Schritt von 4.096 auf 2.048 nach diesen Messungen **2.408,71 MiB Host-Rechenkapazität**. Die [Test42-Auswahl für gemeinsame Gate/Up-Eingänge](../research/test42/muse42.py) lässt beim Prefill höchstens 2.048 Zeilen zu. A01 meldete den bisherigen Paarpfad für 2.048. Bei A11 und A12 fallen beide vollen 4.096er-Blöcke aus diesem Pfad. Für den Rest mit 588 Zeilen ist der Start belegt. Bei der Ausgabe lief Prüfmodus 1. Der [optionale Panel-Kernel](TEST42_PANEL.md) und die experimentellen Prüfmodi 2 und 3 sind ungetestet.
- Im gestuften Quellstand reserviert `llama_context::sched_reserve` den Graphen mit vollem Speicherzustand und bis zu `min(n_ctx, n_ubatch)` Zeilen. Muse baut über `build_attn_inp_kv_iswa` getrennte Masken für globalen und lokalen Kontext. Eine volle globale F16-Maske allein hat rechnerisch 2.048 MiB bei 262.144 × 4.096 Zellen. Die tatsächliche Belegung bei kurzen Prompts und die komplette Aufteilung des Rechenpuffers sind aus dem Log nicht rekonstruierbar.
- Einen weiteren, separaten Bedarf erklärt `llama_context::output_reserve`. Für DFlash werden fünf Zwischenergebnisse des Zielmodells mit je 6.656 F32-Werten je Token im Host-Ausgabepuffer bereitgestellt. Aus `5 × 6.656 × n_batch × 4 Byte` folgen 260, 520 oder 1.040 MiB. Die physische Batchgröße allein zu senken lässt diesen Anteil bei gleichem logischem Batch stehen. Im ersten A12-Prefill laufen rechnerisch 1,09 GiB an Zwischenergebnissen durch die Schnittstelle, in wiederverwendeten Puffern.
- Das Prompt-Cache-Limit von 8.192 MiB startet in A12 und A15 bei null belegten MiB. In A12 entstanden drei Checkpoints zu je 118,048 MiB während des ersten Prefills, elf Erstellungsvorgänge insgesamt. In A15 waren es zwei zu je 54,200 MiB beim ersten Prefill und vier insgesamt. Ein erstellter Checkpoint ist noch kein Nachweis für eine Dateioperation.

**Was die SSD betrifft**, in A15 meldete Studio rund 19,93 s nach dem letzten Antwortabschluss eine Speicherung für die Wiederaufnahme. Die beiden ausgewiesenen Anhänge enthielten 216,800 MiB Checkpoints und 11,474 MiB Draft-Zustand. Auch A09 speicherte nach dem Abbruch. In A12 fehlt eine entsprechende Dateimeldung. Das protokollierte Laden der Gewichte lag vor dem ersten Prefill. Das Log enthält keine I/O-Zähler, die eine erneute Gewichtslesung oder Windows-Auslagerung während des Prefills belegen.

Zur eindeutigen Trennung nach dem Modellstart einen kurzen [Windows Performance Recorder-Mitschnitt mit Disk I/O und File I/O](https://learn.microsoft.com/en-us/windows-hardware/test/wpt/built-in-recording-profiles) bis kurz nach dem ersten Token aufnehmen. In [Windows Performance Analyzer](https://learn.microsoft.com/en-us/windows-hardware/test/wpt/list-of-wpa-graphs) Zeitfenster, Prozess, Pfad, Richtung und Bytes gegenüberstellen. Studio, Server und System einbeziehen. Zugriffe auf `pagefile.sys`, Modellgewichte und Slot-Dateien getrennt zählen und mit Hard Faults abgleichen. Nur zusammengefasste Werte teilen. Bei Bedarf denselben Kurzauftrag mit 32.768 statt 262.144 Kontextplätzen separat prüfen. Das vermindert die nutzbare Kontextlänge und gehört außerhalb der Vergleichsreihe.

### Wo die rund 22 Sekunden bei Muse bleiben

In A12 meldet `Q4R_MUSE35` nach dem Prompt 20,957 s für `fetch_us`, 0,054 s fürs Zusammenstellen der Merkmale und 0,319 s für die Übergabe an den Drafter. Der Aufruf `llama_get_embeddings_layer_inp_batch` synchronisiert das Zielmodell vor der Rückgabe der fünf Zeiger. Damit fällt dort auch die Wartezeit auf die asynchron gestartete GPU-Arbeit an. Das Zeitfeld misst weder reine Kopierzeit noch SSD-Zeit. Die Servermessung `catchup_us` umfasst diesen Aufruf bereits. Die Zeiten dürfen nicht addiert werden.

Für die nächste Optimierung ist der erste saubere Vergleich Muse bei 2.048 / 2.048 einmal mit DFlash und einmal ohne. Darauf folgen getrennte Gerätezeitmessungen für Zielgraph, Übertragung der fünf Merkmalsreihen und Drafter. Selbst das vollständige Entfernen der gemeldeten 54 ms zum Zusammenstellen könnte allein nur rund 0,24 % des Prefills einsparen. Bei der Ausgabe lohnt sich ein unabhängiges Limit für gut bestätigte Kopien, sofern die Rücksetzkapazität nachweislich reicht. Zuerst muss die Parität bei Abbruch, Teilannahme und Wiederaufnahme stimmen.

## Flash Next mit Q8_0 oder F16

Der Wechsel betraf den Hauptcache K und V. Der separate Index mit 768 MiB und der F16-Draft-Cache blieben gleich. Bei 262.144 Plätzen ergibt sich aus den KV-Nutzdaten eine Differenz von 2.880 MiB oder **2,81 GiB**. Die Zusatzkosten des Allokators sind hier ausgeklammert.

| Messgröße | A13 Q8_0 | A14 F16 |
| --- | ---: | ---: |
| Hauptcache K + V | 3.264 MiB | 6.144 MiB |
| Erster Prefill | 7.139,836 ms | 7.113,512 ms |
| Erste Antwort, mittlere Runde | 50,92 ms | 48,21 ms |
| Erste Antwort, Token pro Runde | 2,87 | 2,56 |
| Erste Antwort, Token/s | 56,31 | 53,07 |
| Erste neun Zeitfenster | 1.528 Token in 27,233 s | 1.318 Token in 27,268 s |
| Nach 512 Runden, zeitlich gezählte Token | 1.438 | 1.200 |
| Davon exakt kopierte Token | 147 | 7 |
| Zweite Antwort, Token/s | 40,65 | 40,90 |
| Alle Antworten, Token/s | 50,19 bei 3 Antworten | 51,73 bei 2 Antworten |

F16 spart beim Prefill hier 26,324 ms bzw. 0,37 %. F16 hat in der ersten Antwort kürzere Runden, Q8 liefert mehr Token pro Runde. Die Vergleiche wechseln je nach Textstelle und Anzahl der Antworten die Reihenfolge. Über alle Antworten kosteten MTP-Runden der Breiten 1, 2 und 3 in A13 jeweils 40,94 / 47,83 / 55,20 ms und in A14 41,06 / 48,55 / 54,43 ms bis zur Annahme. Der Cachetyp zeigt keinen durchgängigen Tempovorteil. Ein Qualitätsvergleich fehlt.

Das erweiterte Chat-Wörterbuch war in allen fünf Flash-Antworten aktiv, einschließlich Lexikon, Phrasen und Suffixsuche mit geladenem Projektor. In der ersten Q8-Antwort kamen **219 exakte und neun lexikalische Übernahmen** zusammen. Aus 80 Wörterbuchrunden entstanden mit den Zieltoken 308 von 1.551 zeitlich gezählten Token. Die Wörterbuchrunden brachten 78,55 Token/s bis zur Annahme, die übrigen MTP-Runden 53,08. In A14 wurden in der ersten Antwort 441 exakte, zehn lexikalische und 30 Phrasentoken übernommen. Ein erheblicher Teil dieser Treffer könnte auch unter der früheren exakten Suche gelingen. Welche Zeit das neue Wörterbuch zusätzlich spart, braucht denselben Ablauf mit und ohne Erweiterung.

A04 ist die einzige neue Langkontextmessung. Sie gehört zu Test40 mit Q8_0. Der lange Einstieg verarbeitete 126.203 Eingabetoken in 117,130 s, entsprechend 1.077,46 Token/s. Die 14 Antworten bis 142.603 belegte Positionen erreichten zusammen 35,44 Token/s, die ersten drei kurzen 50,94. Für Test42 fehlen gepaarte Q8/F16-Langläufe.

## Nano und der Absturz bei 8.192

**A06 bis A08 scheiterten beim ersten 7.359-Token-Prompt.** Alle drei Test40-Prozesse meldeten `hipErrorInvalidConfiguration` (9) in rocBLAS, `CUBLAS_STATUS_INTERNAL_ERROR` im HIP-Pfad `ggml_cuda_mul_mat_cublas_impl` bei `hipblasSgemm` und Exit-Code 3221226505. Der erste lief mit MTP3, die anderen mit `draft_max=0`. Der Fehler setzt MTP also nicht voraus. Die Meldungen bestimmen weder die fehlerhafte Tensorform noch eine exakte Grenze und belegen keinen Speichermangel.

`Q4R_PREFILL33` meldete `plan=4096 actual=8192`. Der Plan ist ohne aktivierte Begrenzung nur ein Vorschlag. Für 4.096 liegt keine erfolgreiche Nano-Messung in dieser Serie vor. Für 2.048 liegen vollständige Läufe mit beiden Versionen vor. A15 erreichte mit MTP im Mittel 34,71 Token/s. Das Wörterbuch lieferte 235 angenommene Token und der Drafter arbeitete in 894 von 955 MTP-Runden mit Tiefe 1. Der große Nano-Batch bleibt für Test42 ungeprüft.

## Prüfstand und Reproduktion

- **PASS** für die Zähler aller zwölf vollständigen Test42-Antworten einschließlich Quellenbilanz und Copy-Marker. Die [Intervallauswertung](../verification/analysis42/progress42.py) prüft 219 Fortschrittsmeldungen einschließlich Teilverläufen. Sie bildet Differenzen kumulativer Zähler innerhalb einer Anfrage und zieht das erste Token nur einmal ab. Laufende Fenster dienen zur Diagnose. Für den vollständigen Durchsatz gelten die Abschlusszeiten.
- **FAIL** für Nano Test40 bei 8.192 in drei Versuchen. **Offen** bleiben der genaue GPU-Auslöser, die SSD-Zuordnung beim Prefill, numerische Parität und ein wiederholter, kontrollierter Geschwindigkeitsvergleich.
- Zur Nachprüfung die [Analysewerkzeuge](../verification/analysis42/README.md#log-analysis) je einzelner Sitzung ausführen. Für Test42 `--expect-copy` setzen und bei Flash zusätzlich `--expect-flash`. Die Quelldateien `src/llama-context.cpp`, `src/llama-graph.cpp`, `src/models/muse-glimmer.cpp`, `common/speculative.cpp` und `common/round36.h` beziehen sich auf den [Test42-Bau](https://github.com/Griggelor/Qwen4-Rulith/commit/ac42b28617cc1ddce620f0a044c2c3b700a551ab) mit der [festgelegten Basis](../source-lock.json). Keine privaten Eingaben oder Protokolle im Repository.
