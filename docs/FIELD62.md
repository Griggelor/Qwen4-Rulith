# Test62 · Nano mit neun Bildern auf der Radeon 8060S

22.12.2026 · [Status](STATUS.md) · [Roadmap](ROADMAP.md) · [Zahlen](../verification/analysis62/field62.json) · [Lokale Auswertung](../verification/analysis62/field62.py) · [Testaufbau](BUILD62.md)

**Für den nächsten langen Studio-Chat ist Nano-PP die erste Wahl zum Weiterprüfen.** Es spart in dieser Serie 73,17 Sekunden beim ersten Aufbau. Die adaptive Variante erreicht 4,13 % mehr Durchsatz bei der Ausgabe. Beide Varianten liefen getrennt. Es gibt noch keinen Lauf mit beiden Vorteilen und keine Änderung der Standardwerte.

## Was die drei Prozesse belegen

Drei Studio-Läufe mit [demselben Engine-Bau](https://github.com/Griggelor/Qwen4-Rulith/tree/d66da40f357372ab1dc7035424cfee2b59e15047), je eine Beobachtung. Windows HIP, Radeon 8060S, alle 42 Schichten auf der GPU, Nano mit 58 MXFP4- und 414 Q8_0-Tensoren, eingebettetem MTP, Projektor, Flash Attention und F16-KV. Ein Slot, Kapazität 262.144, Batch und Microbatch je 2.048. Temperatur 0,6, Top-k 20, Top-p 0,95, Min-p 0, Präsenzstrafe 1,5. Beide Draft-Tabellen gesetzt. MTP lieferte in **allen** Varianten Vorschläge.

| Test62 | Kalter Aufbau | PP in Tokens/s | Erste Ausgabe in Tokens/s | Gesamte Generierung in Tokens/s | Antworten | Letzte Kontextgröße |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Studio | 208,41 s | 643,31 | 32,26 | 32,21 | 7 | 143.180 |
| Nano-PP | 135,24 s | 991,39 | 28,99 | 31,05 | 7 | 140.047 |
| Nano-MTP | 216,64 s | 618,89 | 30,28 | 33,54 | 8 | 149.540 |

- Jeweils 134.073 frische Positionen, davon 7.017 Bildzeilen. Alle neun Bilder haben in allen Läufen die gleichen Startpositionen und Zeilenzahlen. Keine Prüfsummen der Chat- und Bildinhalte. Spätere Antworten und Aufträge unterscheiden sich.
- Die erste Antwort umfasst nur 89, 103 bzw. 62 Tokens. Über alle Antworten zählen die Folgetokens geteilt durch die Summe der Generierungszeiten, ohne das erste Token jeder Antwort. Werkzeugwartezeiten und neuer Promptaufbau bleiben außen vor. Keine Aussage über die gesamte Zeit bis zum gelösten Auftrag.
- Alle 19 Folgeanfragen übernehmen das vollständige bisherige Präfix. 19 serverseitig validierte und freigegebene Werkzeugaufrufe und drei abschließende Textantworten. Keine gemeldete Wiederholung, Parserabweichung, HTTP-Ablehnung, Wiederherstellung, Wiedergabe oder abgebrochene Antwort. Die Prozesse enden erst nach regulärer Freigabe der letzten Antwort im Leerlauf. Der Clientempfang, die sachliche Richtigkeit und eine persistente Änderung in Home Assistant sind offen.
- **UNQUALIFIED** gemäß [Vorprüfung](../verification/analysis62/qualify.py). Sie verlangt 131.072 frische Positionen mit mindestens 257 Ausgabetokens in derselben Anfrage. Für den anhaltenden Vergleich fordert das [Messprotokoll](BENCHMARK_PROTOCOL.md) mindestens 512 Ausgabetokens. Wiederholte Paare und Geräteparität fehlen. Die Feldmessungen sind gültige Beobachtungen. Ein Produktionsnachweis steht aus.

## Warum der Aufbau schneller wurde

Nur Nano-PP meldet `Q4R_NANO_PREFILL62 dispatch=1` mit 64 Zeilen, 4.096 Zellen, k=2.048 und F16. Das ist der erste tatsächliche Kernelaufruf. Die Graphzählung ergänzt diesen Nachweis. Von 58 protokollierten 2.048er Zielgraphen zeigen 57 die fusionierte Attention, in beiden anderen Läufen 57 die Maskenvariante. Der erste Graph hat noch keinen aktiven Indexer. Der experimentelle Top-k-Sonderpfad ist hier nicht belegt.

| Abschnitt | Studio | Nano-PP | Nano-MTP |
| --- | ---: | ---: | ---: |
| Bildkodierung | 8,98 s | 9,20 s | 9,36 s |
| Bildzeilen im Sprachmodell | 14,55 s | 8,88 s | 15,09 s |
| Rest der Promptzeit | 184,88 s | 117,16 s | 192,19 s |
| Frühes Textintervall 6.144–20.480 | ~1.195 t/s | ~1.242 t/s | ~1.181 t/s |
| Mittleres Textintervall 34.816–59.392 | ~818 t/s | ~1.159 t/s | ~761 t/s |
| Spätes Textintervall 121.186–127.330 | ~464 t/s | ~986 t/s | ~447 t/s |

Die Intervalle beruhen auf gerundeten Fortschrittszeiten ohne Bilder innerhalb des jeweiligen Abschnitts. Die GPU arbeitet asynchron. Phasengrenzen können daher Wartezeit für frühere Aufträge enthalten. Bild-Callbacks liegen bereits in den Phasen. Summierte Wartezeiten beim Abholen der Hidden States ebenfalls nicht addieren.

Der PP-Durchsatz steigt um 54,1 %, die Zeit sinkt um 35,1 %. Rechnerisch liegen 67,72 der 73,17 eingesparten Sekunden außerhalb der beiden Bildphasen. Der größte relative Fortschritt zeigt sich tief im Kontext. Für 2.000 t/s bei dieser konkreten Last dürfte der Aufbau 67,04 s dauern. Es fehlen weitere 68,20 s. Selbst ohne jede markierte Bildzeit blieben 117,16 s. Schon im frühen Textabschnitt müssen wir die Grundkosten reduzieren.

## Weshalb der MTP-Gewinn klein bleibt

| Variante | Prüfungen | Angenommen / angeboten | Annahme | Folgetokens je Runde | ms je Runde inkl. Nebenkosten |
| --- | ---: | ---: | ---: | ---: | ---: |
| Studio | 927 | 1.129 / 2.781 | 40,60 % | 2,218 | 68,85 |
| Nano-PP | 1.321 | 1.505 / 3.963 | 37,98 % | 2,139 | 68,90 |
| Nano-MTP | 1.438 | 1.335 / 2.559 | 52,17 % | 1,928 | 57,49 |

Die Folgetokens jeder Antwort entsprechen exakt den Prüfungen plus den angenommenen Tokens. Studio und PP nutzen Breite 3. Die engere Messgrenze `through_us` liefert fast gleiche 68,23 und 68,27 ms je Runde. Die geringere Ausbeute erklärt rechnerisch den Rückgang der PP-Variante bei der Ausgabe. Ob der geänderte Promptpfad die Tokenwahl beeinflusst hat, erfordert einen kontrollierten Vergleich.

Bei Nano-MTP greift der Regler trotz beider Tabellen. 445 Runden mit Breite 1, 865 mit Breite 2 und 128 mit Breite 3 liefern innerhalb von `through_us` jeweils 33,84, 34,61 und 29,21 t/s. Der Regler wählt je nach Verlauf und lässt zusätzlich 1.438 Sampler-Kopien aus. Eine feste optimale Breite folgt daraus noch nicht. Die Runde wird insgesamt 16,5 % kürzer, die Ausbeute sinkt um 13,1 %. Bei heutigen 1,928 Tokens je Runde erfordern 50 bzw. 70 t/s noch 38,57 bzw. 27,55 ms.

In den ausgewählten etwa dreisekündigen Serverfenstern mit aktiver Spekulation entfallen 68–76 % der Wandzeit auf `decode_us` und 18–25 % auf `draft_us`. Das sind Host-Zähler. Für die Zuteilung an einzelne GPU-Kernel fehlen HIP-Zeitmessungen. Die höchste Priorität hat die gemeinsame Prüfung der Vorschläge im Zielmodell.

**Konkrete Stelle im Test62-Quellstand.** In allen 34 erfassten kleinen Zielgraphen mit Indexer und 2–4 Zeilen stehen `compact=8` und `fused=0`. Der PP-Pfad für mehr als sechs Zeilen erfasst sie nicht. In `src/models/nemochonk.cpp`, Zeilen 720–764 des erzeugten Baums, materialisiert `ggml_get_rows` ausgewählte K/V-Zeilen als F32. Bei vier Zeilen entsprechen 4 × 8 Schichten × 2 Banken × 2.048 Schlüssel × 256 Werte × 4 Bytes genau 128 MiB logischen Zwischenergebnissen über alle Schichten. Die Zahl ist weder ein gemessener DRAM-Transfer noch ein Spitzenbedarf oder eine Zeitprognose. Ein direkter Gather-Pfad existiert bereits hinter `Q4R_NANO_FUSED34` und weiteren Geräteprüfungen. Vor jeder Freigabe tatsächlichen Dispatch, Parität und Gesamtzeit für kleine Batches isoliert prüfen.

## Nano-Sampling im Studio-Vergleich

22.12.2026 · Laut Nutzer stammten die Werte aus Studio. Alle drei Prozesse bestätigen dasselbe wirksame Profil. Kein Beleg für ein universelles Nano-Standardprofil in sämtlichen Studio-Versionen.

| Parameter | Test62 bisher | Vorerst für den Qualitätsvergleich |
| --- | ---: | ---: |
| Temperatur | 0,6 | 1,0 |
| Top-p | 0,95 | 1,0 |
| Min-p | 0 | 0,005 |
| Top-k | 20 | 0 (aus) |
| Präsenzstrafe | 1,5 | 0 |
| Häufigkeitsstrafe | 0 | 0 |
| Wiederholungsfaktor | 1 | 1 |

Die ersten drei Werte empfiehlt [Mistral für NemoChonk Nano Preview](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview). Die restlichen Werte sind unsere Wahl für einen Vergleich ohne weitere Einschränkungen. Das bisherige Profil zieht bei jedem kürzlich gesehenen Token einmal 1,5 vom Logit ab, mit einem Fenster von 64 Tokens vor Top-k und Top-p. Gerade JSON, wiederkehrende Schlüssel und ähnliche Template-Zeilen erfordern Wiederholungen. Einen Zusammenhang mit dem früheren fehlgeschlagenen Schreibversuch belegen diese Logs nicht.

In der untersuchten Studio-Revision setzt der [Min-p-Regler](https://github.com/unslothai/unsloth/blob/af91a321bf72a52f74a64b58693544e9f333ad72/studio/frontend/src/features/chat/chat-settings-sheet.tsx#L1615-L1664) eine Schrittweite von 0,01. Das [Zahlenfeld](https://github.com/unslothai/unsloth/blob/af91a321bf72a52f74a64b58693544e9f333ad72/studio/frontend/src/features/model-picker/components/numeric-value-input.tsx#L108-L124) rundet neue Eingaben ebenfalls. Falls die installierte Version nur Hundertstel übernimmt, 0,01 als separat gekennzeichnete Annäherung testen. Der Filter ist damit strenger. Punkt als Dezimalzeichen benutzen und den am Server eingegangenen Wert kontrollieren. Die installierte Version ist hier nicht verifiziert.

**NOT_RUN** für das neue Profil. Zuerst bei konstantem Nano-PP nur die Präsenzstrafe entfernen, anschließend das vollständige Vergleichsprofil separat messen. Identische Eingaben, mehrere Wiederholungen, vollständige Argumente, isoliertes Schreiben und Rücklesen, Schleifen, MTP-Ausbeute und Zeit bis zum korrekten Ergebnis zählen. Keine neue Geschwindigkeitszusage und keine automatische Umstellung.

## Gufo unter Windows in Lemonade

22.12.2026 · **Lokale Gegenprobe des Nutzers** mit Nano UD-Q4_K_XL. Ein Textmodell auf gfx1151, eine Sitzung, MTP geladen und Vorschläge angenommen. Beide Streaming-Anfragen endeten mit HTTP 200 und regulärem Stopp. 262.144 ist die Kapazität der Sitzung. Die zwei Anfragen reichen einschließlich Ausgabe bis 4.070 und 5.037 Tokens. Keine 130k-, Bild- oder Werkzeugqualifikation.

| Messgröße | Erste Anfrage | Zweite Anfrage |
| --- | ---: | ---: |
| Prompt gesamt / aus Cache / frisch | 3.701 / 0 / 3.701 | 3.766 / 3.701 / 65 |
| Prefill frisch | 2.219,1 t/s | 489,0 t/s |
| Zeit bis zum ersten Token laut Gufo | 1.703,7 ms | 143,2 ms |
| Ausgabetokens / Decode laut Gufo | 369 / 50,5 t/s | 1.271 / 60,2 t/s |
| HTTP-Dauer | 8.992,0 ms | 21.290,4 ms |
| Angenommen / vorgeschlagen / Runden | 166 / 356 / 203 | 712 / 1.247 / 559 |
| Annahmequote | 46,6 % | 57,1 % |
| Vorschläge je Runde | 1,754 | 2,231 |
| Folgetokens je Runde | 1,813 | 2,272 |
| Geschätzte ms je Runde | 35,90 | 37,83 |

Die Cacheübernahme der zweiten Anfrage dauerte 5,7 ms. Der gleiche Präfix von 3.701 Tokens entspricht dem gesamten ersten Prompt. Ob die erste Antwort Teil des weiteren Verlaufs war, ist damit nicht belegt. Der neue Prefill umfasste nur 65 Tokens in rund 133 ms. Diese Rate eignet sich nicht für einen Vergleich mit einem langen kalten Prompt.

**Nachrechnung.** Beide Male gilt Ausgabe = Runden + angenommene Vorschläge. Für den Vergleich mit Rulith zählt die Ausgabe ab dem zweiten Token. Die Schätzung pro Runde verwendet (HTTP-Dauer − Zeit bis zum ersten Token) / Runden. Sie enthält Nebenkosten und kann von der internen Decode-Zeit abweichen. Als Gegenprobe ergeben die so gemessenen Folgetokens 50,49 und 60,06 t/s. Über beide Antworten wurden 878 von 1.603 Vorschlägen in 762 Runden angenommen. Der zweite Lauf gewinnt bei der Ausgabe vor allem durch mehr Folgetokens je Runde.

**Nächstliegende eigene Kurzläufe.** [Test60](FIELD60.md) verarbeitete zweimal 7.547 frische Positionen ohne Bildphasen mit MXFP4_MOE, geladenem Projektor und fest drei Vorschlägen. Bei Batch und Microbatch 1.024 waren es 998,60 PP, 32,58 TG und 51.232,409 ms / 838 Prüfungen. Bei 2.048 waren es 1.240,04 PP, 32,52 TG und 41.088,268 ms / 672 Prüfungen. Das ergibt je rund 61,14 ms und 1,99 Folgetokens je Runde. Gufo war im ersten Kurzlauf trotz geringerer Ausbeute schneller. Kurzläufe von Test62 mit gleichem Prompt fehlen. Die historischen Unterschiede bei Modellformat, Template, Eingabe, Sampling, Draft-Länge, Messgrenzen und Softwarestand verhindern eine Zurechnung an einen einzelnen Kernel.

**Speicher und Sampling.** Laden laut Gufo in 17,644 s. Gemeldete GPU-Belegung unmittelbar danach 74.468 von 110.505 MiB (72,72 von 107,92 GiB) für das Gerät. Das ist keine Prozessspitze oder Angabe zum festen BIOS-Speicher. Cachebudget im RAM rund 9,48 GiB, anfangs für die Host-Seiten rund 2,10 GiB zugesagt. Disk-Cache aus. Die beim Laden gemeldeten Vorgaben entsprechen dem [Nano-Vergleichsprofil](#nano-sampling-im-studio-vergleich). Effektive Parameter je Anfrage und installierter Gufo-Commit fehlen. Keine Evidenz für einen kausalen Sampling-Gewinn.

**Warum sieben kein Zielwert für die Draft-Länge ist.** Im untersuchten [Gufo-Quellstand](https://github.com/gufo-org/gufo/blob/0c2b9356f51c1a3fa84124d604e5b51604bdd6fa/src/models/nemochonk_nano/nemochonk_engine.hpp#L268-L277) erlaubt eine Prüfung acht Zeilen. Der reguläre MTP-Kopf hat Tiefe drei. Für Treffer aus dem Kontext sind bis zu sieben Vorschläge vorgesehen. Der [Vorschlagspfad](https://github.com/gufo-org/gufo/blob/0c2b9356f51c1a3fa84124d604e5b51604bdd6fa/src/models/nemochonk_nano/nemochonk_speculative.cpp#L599-L652) unterscheidet diese Quellen. Ein [gesampelter Pfad](https://github.com/gufo-org/gufo/blob/0c2b9356f51c1a3fa84124d604e5b51604bdd6fa/src/models/nemochonk_nano/nemochonk_speculative.cpp#L675-L712) nutzt eine Wahrscheinlichkeitsschwelle für weitere Vorschläge. Das Nutzerlog belegt weder die exakte Version noch den Quellenmix. Für Test63 daher Breite, Zeit und Ertrag nach Quelle trennen. Aus dem protokollierten Limit allein folgt keine Änderung des Rulith-Profils.

## Gufo auf derselben GPU

[Öffentliche Tabelle](https://gufo.blog/benchmarks/nemochonk-nano) und [Versuchsaufbau](https://github.com/gufo-org/gufo/blob/ae1cae70b14c1ca371672586a46d194c8a4a609c/docs/internal/models/nemochonk-nano/BENCHMARKS.md), Messstand 20.12.2026 bei `c9d91a33`. Radeon 8060S, Linux, ROCm 10.1, UD-Q4_K_XL mit separatem Q8_0-MTP, Greedy, Seed 1, eine aufgewärmte Probe pro Punkt. 131.072 Positionen liegen bereits im Cache. Hinzu kommen 2.048 neue Texttokens und 128 Ausgabetokens.

| Gufo bei Tiefe 131.072 | PP | TG |
| --- | ---: | ---: |
| Ohne Spekulation | 1.927,73 | 36,09 |
| MTP, gemischter Text | 1.873,94 | 59,27 |

Die Repository-Tabelle fasst beim spekulativen PP das Maximum der Textarten zusammen (1.896,55). Oben steht durchgängig der gemischte MTP-Fall der Webseite. Ein [separater Experimentbericht](https://github.com/gufo-org/gufo/blob/ae1cae70b14c1ca371672586a46d194c8a4a609c/docs/internal/models/nemochonk-nano/EXPERIMENTS.md) nennt auch 2.134,3 t/s bei `pp131072` ohne Spekulation. Das belegt ein ernstes Potenzial bei langem Text. Ein Vorsprung von 77 % bei der Ausgabe ergibt sich nur als Quotient zwischen sehr unterschiedlichen Lastfällen. Ein entsprechender Gewinn im Bild- und Werkzeugchat bleibt ungemessen.

### Was sich übernehmen lässt

1. **Datenlayout und Rechenkerne.** Gufo nutzt ebenfalls [MXFP4-Experten](https://github.com/gufo-org/gufo/blob/ae1cae70b14c1ca371672586a46d194c8a4a609c/docs/internal/models/nemochonk-nano/README.md), ordnet sie beim Laden in Gruppen von 128 Werten an und hat eigene WMMA- und Rekurrenzpfade. [PR 2263](https://github.com/gufo-org/gufo/pull/2263) bündelt kleine GPU-Aufträge und überlappt Experten mit anderen Operationen. Die Änderung wurde nach der Tabelle integriert. Ihre Einzelgewinne lassen sich nicht auf die Tabellenwerte aufschlagen. Bei Rulith müssen diese Verfahren zu ggml-Graphen, den vorhandenen Gewichten, Direct-Read und dem Windows-Speicherbudget passen.
2. **Lange Attention.** [Gufo](https://github.com/gufo-org/gufo/blob/ae1cae70b14c1ca371672586a46d194c8a4a609c/src/models/nemochonk_nano/nemochonk_engine.cpp#L1416-L1446) schaltet ab 65.536 auf gefilterte Auswahl um, im Prefill hier mit 512er Teilstücken und beim Decode bis acht Zeilen. Test62 spart im PP bereits Maskenarbeit. Die Scores werden weiter großflächig geschrieben. Ein eigener kombinierter Score- und Auswahlpfad kommt nach der Kostenmessung infrage. [PR 2331](https://github.com/gufo-org/gufo/pull/2331) behebt bei Gufo eine fehlerhafte Auswahl bei mehr als 4.096 Gleichständen. Das ist ein wichtiger Regressionstest, kein Befund eines Absturzes in diesen Logs.
3. **Sampling hat Grenzen.** [Gufos Bedingungen](https://github.com/gufo-org/gufo/blob/ae1cae70b14c1ca371672586a46d194c8a4a609c/src/models/nemochonk_nano/nemochonk_runner.cpp#L145-L183) schließen bei unserem Profil sowohl `NemoChonkSampledScreen` (u. a. Min-p 0) als auch `NemoChonkCoupled` (u. a. Top-k 20) aus. Top-p 0,95 und aktive Strafen schließen beide aus. Das betrifft zwei spezielle Verfahren. Normale Spekulation ist weiter möglich. Der veröffentlichte Greedy-Lauf misst diese beiden Sampling-Verfahren gar nicht. Ihre Sperre erklärt den Abstand daher nicht quantitativ.
4. **Gegenprobe.** Einen reinen Textlauf nach Gufo-Protokoll und separat den echten Studio-Lastfall vergleichen. Gleiches Gerät, gleiche Gewichte soweit kompatibel, feste Leistungsgrenzen und Funktionstests. Abweichende Formate, Betriebssysteme und nicht unterstützte Medienpfade getrennt kennzeichnen. Keine Änderung von Sampling, Werkzeugvertrag oder Modell als verdeckter Geschwindigkeitsgewinn.

[Prioritäten für Test63](ROADMAP.md) · [Frühere Referenzen](STRIX62.md) · [Nachweise zur Geräteauswertung](../verification/analysis62/README.md)
