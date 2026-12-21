# Test55 auf der Radeon 8060S

**21.12.2026 · Erste Studio-Feldserie** · [Test55-Bau](https://github.com/Griggelor/Qwen4-Rulith/tree/5041f44c5adf268b127f7393306cf286d54f67c8) · [Test54 im Feld](FIELD54.md) · [Roadmap](ROADMAP.md) · [Status](STATUS.md) · [Messverfahren](BENCHMARK_PROTOCOL.md)

## Nachtrag vom 21.12.2026 · Welcher Chat bei Nano scheiterte

Nach dem schnellen Lauf mit kleinem Kontext lud der Anwender Nano in denselben zurückgespulten Chat mit Bildern, der regelmäßig für Flash Next verwendet wird. Der Chat hat bei Flash rund 130.000 Tokens. Der Fehler trat aus Anwendersicht sofort beim Prefill auf.

Die 16 Regex-Meldungen passen zeitlich zur Eingabeaufbereitung vor der ersten protokollierten Slot-Ausführung des großen Chats. Die Größe des Chats unter Nano, die von Studio übergebene Bildrepräsentation und eine Ausführung des GPU-Prefills für diese Anfrage sind nicht belegt. Nano hatte im Log keinen geladenen Bildprojektor. Der Testfall 7.359 Tokens bleibt eine separate Regression. [Prüfplan Test57](BUILD57.md).

Alle drei Modelle laden und liefern zusammen 27 abgeschlossene Antworten mit 8.552 generierten Tokens. Flash Next erkennt Text, Bilder und Bildhistorie automatisch. Bei Nano blockiert nach vier Antworten ein Fehler in der Vorverarbeitung weitere Eingaben. **Die erste Priorität ist die Stabilität des Nano-Tokenizers.** Eine allgemeine Freigabe bleibt offen.

## Messbasis

Drei private Studio-Protokolle, jeweils ein Windows-HIP-Prozess mit demselben `Q4R_TEST55`-Baukennzeichen. Ein Slot, Kontextkapazität 262.144, Batch und Microbatch jeweils explizit 2.048, Temperatur 0,6, Top-k 20, Top-p 0,95 und Presence Penalty 1,5. Die Zeiten bis zum Eintrag `model loaded` ab Prozessstart betragen bei Nano 19,79 s, bei Muse 8,03 s und bei Flash 30,12 s. Diese Zeiten sind vom Prefill getrennt. Das erste Token in der Oberfläche wurde nicht separat gemessen.

| Modell und Eingabe | Antworten | Ausgabe | Kalter Prefill | Decode gesamt | Spanne je Antwort | Angenommen / angeboten |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Nano MXFP4 MoE, internes MTP | 4 | 2.181 | 7.225 in 5,654 s · 1.277,80 t/s | 37,43 t/s | 33,29–38,70 | 1.048 / 2.109 · 49,69 % |
| Muse Glimmer 1.5 INT4, DFlash2 | 3 | 1.542 | 8.659 in 18,269 s · 473,97 t/s | 22,86 t/s | 17,08–23,72 | 824 / 1.484 · 55,53 % |
| Flash Next EXL3, Text mit Projektor | 4 | 903 | 8.690 in 7,544 s · 1.151,90 t/s | 37,53 t/s | 36,36–40,63 | 359 / 710 · 50,56 % |
| Flash Next EXL3, Bild oder Bildhistorie | 16 | 3.926 | 126.218 in 128,286 s · 983,88 t/s | 33,67 t/s | 29,76–44,63 | 2.245 / 3.804 · 59,02 % |

Kalt bedeutet `cached=0`. Jede Zeile hat genau einen solchen Fall. Die gemischte Flash-Eingabe umfasst Bildtokens. Decode ist `1000 × Σ(gen − 1) / Σ(gen_ms)`. Die Annahmequote bezieht sich auf alle geprüften Vorschlagstypen zusammen. Private Aufgaben, Ausgabelängen, Historien und Einstellungen unterscheiden sich. Die Vergleiche mit früheren Bauten sind deskriptiv.

## Nano · erfolgreicher Lauf, danach Fehler vor der Generierung

**Beobachtet.** Der HC-Abbruch aus Test54 tritt bei diesem Start nicht auf. 42 von 42 Schichten liegen auf der GPU. Der erste Prompt beginnt mit leerem Präfix. Drei Blöcke mit je 2.048 und ein Block mit 1.081 Zeilen ergeben 7.225. Die abschließende Zeitmessung und die Zeitstempel stimmen überein. Die frühere Zwischenanzeige von 1.953,10 t/s bei 6.144 Tokens ist kein Endwert. Der Lauf übertrifft 1.000 t/s in diesem Fall. Der historische 7.359-Token-Fall, der konkrete Typ der HC-Matrix und die Skalierung bis 200k bleiben separat zu prüfen.

| Antwort | Wiederverwendet | Neue Eingabe | Ausgabe | Decode | Annahme |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 0 | 7.225 | 118 | 38,70 t/s | 62 / 114 |
| 2 | 7.342 | 9 | 117 | 33,29 t/s | 40 / 80 |
| 3 | 7.467 | 11 | 134 | 36,53 t/s | 66 / 140 |
| 4 | 7.611 | 15 | 1.812 | 37,72 t/s | 880 / 1.775 |

**Welche Optimierungen liefen?** Alle acht Test54-Schalter stehen im Profil auf 1. `Q4R_NANO_PAIR54 enqueue=1` erscheint für 2.048 und 1.081 Zeilen, `Q4R_NANO_SPARSE54 active=1` für K=4.096 und M=768. Es gibt auch Graphmeldungen zu Masken und fusionierten Operationen. Die Marker reichen nicht aus, um alle acht Ausführungen, deren numerische Gleichheit oder einzelne Zeitgewinne zu bestätigen.

`Q4R_AUTO28` meldet `probabilistic=1`. In `tools/server/server-context.cpp` (2530–2555, 5145–5153) schließt diese Draft-Option den Realtime45-Pfad aus. Alle vier Anfragen zeigen `active=0`. Die gewöhnliche MTP-Tiefenwahl und das bisherige Wörterbuch bleiben aktiv. `Q4R_RESULT32` zählt 276 von 303 angenommenen Lookup-Tokens, davon 254 von 270 in der langen vierten Antwort. Die breiten Kopien erreichen über alle vier Antworten 227 von 240 (`Q4R_COPY42`). Diese Teilmengen nicht zu den Anfragezählern addieren. Der gesonderte Draft-Modus und die Temperatur des Ziels sind verschiedene Einstellungen.

**Fehler nach Antwort 4.** In zwei Gruppen zu je acht erscheint `regex_error(error_stack)`. 14 Ereignisse sind ausdrücklich mit Servercode 500 protokolliert. Zwei weitere folgen auf Streaming-Einträge ohne eigene Statuszeile. Die Anzahl unterschiedlicher Nutzereingaben bleibt unbekannt. Es gibt danach keine weitere gestartete Slot-Generierung. Der Prozess meldet weiterhin Leerlauf und speichert später Slot- und Draft-Zustand. Die letzte Host-Stichprobe vor den Fehlern meldet etwa 15,93 GiB verfügbar. Das Protokoll belegt weder einen globalen Speichermangel noch einen GPU-Absturz.

**Quellnachweis.** Der GGUF-Header nennt `tekken-num3`. Alle 16 protokollierten Muster stimmen Zeichen für Zeichen mit der im Test55-Bau zusammengesetzten `src/llama-vocab.cpp` (424–430, 2593–2597) überein. Diese Variante stammt aus den Änderungen gegenüber dem ursprünglichen Basisstand. Der [spezialisierte Splitter](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/src/unicode.cpp#L1219-L1257) erkennt das Muster nicht. Der [allgemeine Pfad](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/src/unicode.cpp#L1563-L1660) nutzt für Unicode-Kategorien eine reduzierte Darstellung und den [STL-Regex-Iterator](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/src/unicode.cpp#L908-L941). Die konkrete Zeichenfolge, Schwelle und betroffene Alternative im Ausdruck bleiben offen.

**Nächster Versuch.** Den Fehler unter Windows mit synthetischen Buchstaben-, Ziffern-, Satzzeichen- und Leerraumfolgen, Unicode-Markierungen und langen ungetrennten Abschnitten eingrenzen. Einen eigenen iterativen Splitter nur nach Prüfung identischer Token-IDs für die Tekken-Variante aktivieren. Rechtsbündige Dreiergruppen, Unicode und Wortgrenzen erhalten. Tokenisierung, normale und gestreamte Generierung sowie eine Folgeanfrage nach Fehler testen. Keine private Eingabe protokollieren.

**Diagnosekosten.** `Q4R_NANO_MASK49` belegt 4.055 von 5.128 Zeilen. `src/llama-context.cpp` prüft bei aktivem Schalter nach erfolgreichem Graphaufruf alle Knoten und schreibt auch bei null Treffern. Detailmeldungen künftig begrenzen und Summenzähler erhalten. Der Zeitanteil ist ungemessen. Die doppelten Startoptionen für Lademodus bei Nano und Muse und die doppelte Draft-Obergrenze bei Nano separat bereinigen. Beide Nano-Grenzen lauten 3.

## Flash Next · Text, Bilder und Präfix

**Kopfsuche und Auswahl.** Der Windows-Server meldet automatisch je einen MTP- und DFlash2-Kandidaten. `Q4R_ENGINE55 owner=mtp projector=1` und die späteren MTP-Aufrufe bestätigen die Auswahl. Der GGUF-Header und die EXL3-Tensoren sind aussagekräftiger als die generische F16-Schätzung. Die vorläufigen Profilfelder `mtp=0 dflash=0` sind kein Ausführungsnachweis. Der Zahlenwert 4.294.901.760 bei `overrides` entspricht der Bitmaske `0xffff0000` für 16 bereits gesetzte QSA-/Indexer-Optionen. Es gibt echte Wave32- und Wave32-Paar-Dispatchmeldungen. Die Speicherformate für den Ziel-KV sind Q8_0. DFlash2 wurde in diesem Prozess nicht als zweiter Kopf ausgeführt.

| Reihenfolge | Modus | Tatsächliche Verarbeitung |
| --- | --- | --- |
| 1–4 | `text_routing` | Projektor geladen, keine Medien, Realtime45 und Wörterbuch aktiv. MTP lieferte 352 von 359 angenommenen Vorschlägen. |
| 5 | `legacy_media` | Erste Bildanfrage mit 9 Bildblöcken und leerem Cache für diese Eingabe. MTP bleibt aktiv. |
| 6–13 | `legacy_media` | Präfix mit Bildhistorie wiederverwendet, keine neuen Bildblöcke decodiert. |
| 14–16 | `legacy_media` | Bildhistorie wiederverwendet und je ein weiterer Bildblock decodiert. |
| 17–20 | `legacy_media` | Weiter mit Bildhistorie. Die letzte Antwort nutzt 140.600 bestehende und 29 frische Tokens, danach 141.497 Tokens im Slot. |

Alle 15 Folgeanfragen nach dem ersten Bild melden `reused_mask=1`. In jeder stimmt `cached` mit dem Kontext am Ende der vorangegangenen Antwort überein. Das erklärt den Verbleib auf dem Medienpfad. Es gab keinen anschließenden unabhängigen Text ohne Bildhistorie. Ein Zurückschalten ist damit offen. Bei `realtime=0` im Medienpfad arbeiten die bestehenden Kopierfunktionen weiter. `Q4R_RESULT32` meldet dort 327 von 503, `Q4R_CHAT37` im Lexikon 105 von 143 und bei Phrasen 5 von 6. Die Zähler sind Teil der Anfragestatistik.

**Kosten.** Die 20 Flash-Antworten ergeben 4.829 generierte Tokens und 34,33 t/s. Die vier Textantworten belegen 23,95 s der 140,06 s Decode-Zeit. 116,11 s oder **82,9 %** entfallen auf den Medienpfad. Der zeitbasierte Wechsel der beiden Text-Drafter in Test56 kann bei dieser Verteilung nur einen kleinen Teil der Gesamtlaufzeit direkt beeinflussen. Wiederverwendung des multimodalen Präfixes und Aufwand pro neuem Bild sind eigene Ziele.

- Beim Wechsel zur großen Eingabe prüft der Server acht Checkpoints gegen Position 1.608. Der früheste beginnt bei 2.047. Das Protokoll nennt fehlende passende Cache-Daten und erzwingt die vollständige Verarbeitung. Der neue Prompt ist viel größer. Es gibt keinen Beleg dafür, dass ein bereits aufgebauter 126k-Kontext durch die Medienumschaltung verloren ging.
- Beim kalten Durchlauf summieren sich die neun gemeldeten `image decoded`-Zeiten auf **19,562 s** innerhalb von 128,286 s. Die Abstände vom Start der MTMD-Kodierung bis zum Start des jeweiligen Bildbatches ergeben zusätzlich rund 3,12 s. Das sind Abschnittszeiten auf dem Host. Überlappungen und Synchronisation verhindern eine exakte Zuordnung zu einzelnen GPU-Kernels.
- Bei den 15 Folgeanfragen ergeben sich 25,480 s Prefill. Nur drei davon enthalten neu decodierte Bilder. Diese drei beanspruchen 12,294 s (48,2 %), davon 9,830 s in den Bild-Decodes. Die anderen zwölf brauchen zusammen 13,186 s. Die Eingabelängen variieren. Die reine Bild-Decodierung macht 38,6 % des gesamten Folge-Prefills aus.
- Bei dichter Bildverarbeitung sinkt der interne Microbatch ausgehend von 2.048 auf 1.792, 1.280, 1.024 und schließlich 768. Das entspricht dem Budget für dichte Eingaben in `src/llama-memory-hybrid-idx.cpp` (541–558). Die allgemeine Test55-Regel für knappen freien Speicher hat den fest eingestellten Startwert unverändert gelassen.

### 48 Positionswarnungen bei zwölf Bildblöcken

Pro Bild treten zwei gleiche Meldungen beim Eintritt und zwei beim Wechsel zurück zu den Textzeilen auf. `src/llama-memory-recurrent.cpp` (960–966) vergleicht die letzte Position mit der alten Position plus der Zahl neuer Zeilen. Die [M-RoPE-Bildposition](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/tools/mtmd/mtmd.cpp#L2786-L2797) hat eine konstante Zeitkoordinate. Für den nächsten Text zählt die [größere Gitterdimension](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/tools/mtmd/mtmd.cpp#L2856-L2860).

| Bildzeilen | Häufigkeit | Abgeleiteter Positionsfortschritt | Passendes Gitter |
| ---: | ---: | ---: | ---: |
| 644 | 7 | 28 | 28 × 23 |
| 350 | 2 | 25 | 25 × 14 |
| 510 | 2 | 30 | 30 × 17 |
| 736 | 1 | 32 | 32 × 23 |

Beispiel für den ersten Übergang mit 644 Zeilen und folgendem Textblock von 2.048 Zeilen. Die Zeitposition springt von 46.383 auf 46.384. Aus der letzten Textposition folgt `48.459 − 46.384 − 2.048 + 1 = 28`. Alle zwölf Übergänge passen zur M-RoPE-Geometrie. Das erklärt die Warnung plausibel. Ob gespeicherter Zustand, Logits und Bildverständnis stimmen, ist mit einer frischen Referenz zu prüfen. Die Warnung zum empfohlenen Minimum von 1.024 Bildtokens betrifft insbesondere die räumliche Lokalisierung. Vor einer Änderung die Qualität kleiner Beschriftungen und Koordinaten gegen die zusätzlichen Kosten abwägen.

## Muse · Wörterbuch und Wartezeit

Der kalte Prefill lag rund 16–18 % über den 403–409 t/s der früheren Test54-Feldserie. Der gewichtete Decode lag mit 22,86 t/s unter den damaligen 23,54–25,42 t/s. Für einen kausalen Vergleich fehlen identische Prompts und Batchgrößen. Mit 2.048 statt 4.096 Zeilen sinken der reservierte ROCm-Host-Rechenpuffer des Ziels von 4.784,42 auf 2.375,71 MiB und der Puffer für fünf Schichtabgriffe von 520 auf 260 MiB. Das sind Reservierungen. Die Spitze des gesamten Systems lässt sich daraus nicht bestimmen.

**Prefill.** Der erste `Q4R_MUSE35`-Bericht nach 8.659 Zeilen erfasst 16,904 s bei `fetch_us`, 73,7 ms Gather und 312,6 ms Einspeisung. Der gebündelte Abruf von fünf Schichten ist aktiv. `llama_get_embeddings_layer_inp_batch` synchronisiert zuerst den Zielkontext (`src/llama-context.cpp`, 5087–5094). Deshalb schließt die Abrufzeit Wartezeit auf die GPU ein. Vor einem Umbau der Kopien Zielgraph, Synchronisation, eigentlichen Transfer und DFlash2-Nachführung per GPU-Ereignissen trennen.

**Decode.** 145, 93 und 1.304 Ausgabetokens erreichten 20,60, 17,08 und 23,72 t/s. Die lange Antwort enthält sämtliche exakten Kopien. Die Quelle lässt sich über `Q4R_ROUTE45` aufschlüsseln. Die zusammengefasste Draft-Statistik allein würde die Beiträge des Wörterbuchs dem Drafter zurechnen.

| Quelle über alle drei Antworten | Runden | Angenommen / angeboten | Ausgegebene Tokens | t/s innerhalb dieser Runden |
| --- | ---: | ---: | ---: | ---: |
| Ziel direkt | 128 | — | 128 | 13,29 |
| DFlash2 | 522 | 635 / 1.246 | 1.157 | 22,75 |
| Exakte Kopien | 49 | 184 / 212 | 233 | 42,87 |
| Lexikon | 4 | 1 / 4 | 5 | 15,06 |
| Phrasen | 2 | 4 / 4 | 6 | 33,69 |
| Skipgramm, Zahlen, Konsens | 10 | 0 / 18 | 10 | 11,93 |

Die exakten Treffer erreichen 86,79 % Annahme. Bis zur siebten Position kommen neun von elf angebotenen siebten Tokens durch. Die Positionen vier bis sieben tragen insgesamt 65 angenommene Tokens bei. In der langen Antwort macht das Wörterbuch mit exakten Treffern und Phrasen 188 der 717 angenommenen Vorschläge aus. Schwächere Quellen haben bisher zu wenige Beobachtungen für eine globale Abschaltung.

DFlash2 mit angeforderter Breite zwei erreicht 24,27 t/s über 250 Runden, Breite drei 22,30 t/s über 237 Runden. Bei Flash-Text liegen die MTP-Werte bei 39,42 und 33,82 t/s über 99 und 39 Runden. Der Regler wählt Breiten situationsabhängig. Als nächsten Schritt beide Breiten bei gleicher Eingabe abwechselnd messen und die Kopiertiefe unabhängig lassen. Die Raten einzelner Quellen sind keine isoliert gemessenen Beschleunigungsfaktoren.

## Bilanz, Grenzen und Reproduktion

| Gruppe | Σ gen | Σ gen_ms | Σ Verifikationen | Σ angenommen | Σ angeboten |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nano | 2.181 | 58.158,107 | 1.001 | 1.048 | 2.109 |
| Muse | 1.542 | 67.313,400 | 587 | 824 | 1.484 |
| Flash Text | 903 | 23.952,151 | 526 | 359 | 710 |
| Flash Medien | 3.926 | 116.112,174 | 1.665 | 2.245 | 3.804 |
| Alle | 8.552 | 265.535,832 | 3.779 | 4.476 | 8.107 |

- **PASS für die Bilanz.** Der [lokale Auswerter](../verification/analysis55/report.py) bestand seinen Selbsttest. Er erkannte je einen Prozess und 4, 3 und 20 Abschlüsse. Zu jeder Task wurden `Q4R_REQUEST` und `Q4R_END55` über Generation, Vorschläge, Annahmen, Verifikationen und Restores abgeglichen. In allen 27 Fällen gilt `ctx = cached + pp + gen − 1` und `stream_through = gen`. Die separat gedruckten Prompt- und Decode-Zeiten bestätigen die gerundeten Raten. Bei Realtime45 stimmen Summe der Angebote und Annahmen mit den Anfragezählern überein. Die ausgegebenen Tokens dieser Runden ergeben jeweils `gen − 1`.
- **Kein beobachteter Stillstand in der Generierung.** Alle 27 Abschlussmeldungen zeigen `stop=1`, `cancelled=0`, `replay=0`, `restores=0` und jeweils `truncated=0` bei Freigabe. Kein passendes Drei-Zeilen-Fenster aus dem Test54-Verdacht. Eine echte Endtoken-Rücknahme oder ein manueller Abbruch im Replay wurde hier nicht ausgelöst. Alle drei Studio-Prozesse enden mit `reason=killed` nach Leerlauf. Bei Nano und Flash sind Speichermeldungen für Checkpoints und Draft-Zustand vorhanden. Ein erfolgreicher Neustart daraus ist offen.
- **FAIL bei Nano nach der vierten Antwort.** Die 16 Regex-Meldungen sind separat ausgewertet. Sie sind weder 16 weitere abgeschlossene Antworten noch 16 nachweislich verschiedene Benutzereingaben.
- **NOT_RUN in dieser Feldserie.** Flash-Dualbetrieb, DFlash2 allein bei Flash, Rückkehr zur bildfreien Unterhaltung, Audiopfad, NPU, isolierte Kernelparität und gepaarte Geschwindigkeitsvergleiche. Der Test56-Zweig ist getrennt zu bewerten.

**Prüfpfad.** Für eine interne Wiederholung zuerst `python verification/analysis55/report.py --test`, dann den Auswerter mit den lokalen Logs ausführen. Für die Zeiten die Dezimalfelder `pp_ms` und `gen_ms` direkt aus den `Q4R_REQUEST`-Zeilen lesen. Bei Flash nach `Q4R_MEDIA55` gruppieren. Neue Bildarbeit anhand der Zeilen für decodierte Bildbatches zählen. Für jede Quelle `Σ emitted × 1.000.000 / Σ us` aus `Q4R_ROUTE45` bilden. Den gerundeten Durchschnitt einzelner t/s-Angaben vermeiden.

Die Quellzeilen beziehen sich auf den komponierten Test55-Stand. Das [Windows-Quelldelta des Bau-Commits](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50805586352) wurde mit der GitHub-Prüfsumme abgeglichen. Nach Anwendung auf [e71cd5c6](https://github.com/rulith-dev/llama.cpp/tree/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944) stimmten die sechs SHA-256-Werte für Vokabular, Kontext, Batch, rekurrenten Speicher, hybriden Index und Serverkontext mit dem [Test55-Inventar](https://github.com/Griggelor/Qwen4-Rulith/blob/5041f44c5adf268b127f7393306cf286d54f67c8/research/test55/expected.json) überein. `src/unicode.cpp` und die MTMD-Helfer sind im Delta unverändert. Nach Ablauf des temporären Artefakts lässt sich der Stand über den [Host-Workflow](../.github/workflows/test55-host.yml) rekonstruieren. Rohdaten, Prompts und lokale Pfade bleiben privat.
