# Test61 · Nano im Agentenlauf und zwei Rulith-Kontrollen

22.12.2026 · [Erste Serie](FIELD61.md) · [Test62 und Auswirkungen](PLAN62.md) · [Roadmap](ROADMAP.md) · [Prüfprogramme](../verification/analysis62/README.md)

**Entscheidung.** Nano wird der Schwerpunkt. Der neue Agentenlauf wächst bis 102.805 Positionen. Mit 37,92 Tokens/s im Decode, 54 serverseitig freigegebenen Aufrufen und vollständiger Übernahme aller 21 Folgepräfixe liefert er die bisherige Arbeitsgrundlage für diese Aufgabe. Für rund 130k verwenden wir zusätzlich die näher liegenden drei Antworten der ersten Serie mit 33,57 Tokens/s. Einen durchgehend kalten 130k-Lauf mit Nano gibt es in diesen Daten noch nicht.

## Stichprobe und Messmethode

| Lauf | Erkennung | Prompt und Pfad | Erste Antwort PP / TG | Alle regulären TG |
| --- | --- | --- | ---: | ---: |
| Nano Agent | Test61 `fc32449`, MXFP4 MoE, Projektor | 16.630 frisch, integriertes MTP | 1.209,62 / 33,41 | 37,92 (22) |
| Flash Next Original | `b11973-04b4b8072`, EXL3 4,05 Bit | 126.247 frisch, 9 Bilder, `ngram-mod`, kein MTP | 1.014,40 / 20,05 | 20,33 (2) |
| Flash Next Test61, erste Serie | `fc32449`, EXL3 4,05 Bit | dieselbe Bildgeometrie, MTP und Kopierpfade, DFlash2 geparkt | 969,49 / 27,25 | 29,46 (10) |
| Muse Original | `b11973-04b4b8072`, INT4 Q4_K | 8.872 frisch, separater DFlash2 | 473,01 / 14,96 | 14,96 (1) |
| Muse Test61, erste Serie | `fc32449`, INT4 Q4_K | 8.872 frisch, DFlash2 und Kopierpfade | 475,87 / 14,32 | 15,79 (3) |

Angaben in Tokens/s. Zuordnung der beiden Originale zu Rulith 0.10.0 laut Testbericht. Der eingeblendete Build ist in beiden identisch. Ein Paket- oder Gewichtsabgleich per Prüfsumme liegt nicht vor. Das Flash-Original ist ein Lauf **ohne MTP, mit n-Gramm-Suche**. Ausgewiesen werden zwei vollständige Antworten. Die dritte wurde nach einem Fortschrittsstand von 100 Tokens abgebrochen, ohne abschließende Zeitmessung. Bei Muse stammt der gesonderte Microbatch 64 vom Drafter. Der Ziel-Microbatch ist 2.048.

Alle drei neuen Starts verwenden einen Slot, 262.144 Kontextkapazität und Ziel-Batch/Microbatch 2.048. Sichtbare Samplerwerte sind Temperatur 0,6, Top-k 20, Top-p 0,95, Min-p 0 und Präsenzstrafe 1,5. Bei TG wird je Antwort der bereits im PP enthaltene erste Token abgezogen. Messungen sind Serverzeiten, kein Zeitvergleich identisch ausgeführter Nutzeraufträge. Unterschiedliche Ausgabelängen, Quantisierungen der Zusatzmodelle, Seeds, Leistungsaufnahme und fremde Lasten bleiben mögliche Störgrößen. Eine gleiche Tokenanzahl garantiert keine gleichen Inhalte.

## Nano · Zeit, Bilder und Kontext

| Teil | Frisch | PP Sekunden | Ausgaben inkl. erster Tokens | TG Sekunden | TG/s | ms je MTP-Runde |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Antworten 1–5 | 28.562 | 26,179 | 2.159 | 56,525 | 38,11 | 63,80 |
| 6–13 | 25.782 | 47,518 | 7.755 | 204,764 | 37,83 | 64,74 |
| 14–22 | 30.563 | 66,349 | 8.006 | 210,720 | 37,95 | 65,89 |
| **Gesamt** | **84.907** | **140,046** | **17.920** | **472,009** | **37,92** | **65,13** |

Die 21 Folgeaufträge starten auf dem jeweiligen Endstand des Vorgängers. 84.907 + 17.920 − 22 = 102.805. Weder ein zusätzlicher kompletter Kontextaufbau noch eine Wiederholungswarnung, ein abgebrochenes Generierungsende oder ein spekulatives Replay erscheint in diesem Lauf. Die abschließende Prozessbeendigung folgt auf reguläre Enden, Leerlauf und Sicherung des Slot-Zustands. Das sagt nichts über die Güte einzelner Antworten.

- **Laufende Agentenarbeit.** 77,1 % der 612,055 s gemessenen Serverarbeit entfallen auf Generierung. Neue Bilder betreffen vier Aufträge, zusammen 17 Bilder und 16.992 Bildzeilen. Auf Kodierung und Bild-Decode entfallen 22,822 + 27,850 = 50,672 s, rund 36,2 % des gesamten PP. Diese Zeiten sind bereits enthalten. Für die 18 Aufträge ohne neue Bilder ergeben 67.761 frische Positionen in 87,923 s rund 771 t/s. Ein Teil enthält weiterhin Bildhistorie.
- **Große Texteingabe.** In der [ersten Serie](FIELD61.md) kosteten 124.271 neue Positionen bei 2.048 vorhandenen 188,972 s. Dort dominiert der lange Kontext. Der Agentenlauf fügt kleinere Blöcke hinzu und misst eine andere Aufgabe. Der erste neue Prompt mit 16.630 Positionen benötigte 13,748 s. Selbst diese kurze Anfangsrate liegt unter dem Ziel von 2.000 t/s.
- **Aktiver Pfad.** Erneut `Q4R_NANO61 admission active=0`, `qscale_set=0 slots_set=1 sampled_slots_set=1`. Die Herkunft der beiden Tabellen ist weiterhin offen. 7.247 Prüfungen auf Breite 3, 10.651 von 21.741 Vorschlägen akzeptiert (49,0 %), 5.181 / 3.397 / 2.073 Treffer je Position. Alle 7.247 Clone-Vorgänge blieben aktiv. Keine eigene Kopierrunde belegt. Aus der bloßen Anzahl der Clones ergeben sich keine eingesparten Millisekunden.
- **Graphen.** Alle 25 protokollierten vollen 2.048er Zielgraphen zeigen `idx=mask`, `compact=fused=0`. Größter einzelner Score-Tensor 253,125 MiB. Bei den 58 Zielgraphen mit vier Zeilen dagegen jeweils acht kompakte Attention-Knoten, keine dichte Top-k-Maske und keine als fusioniert gezählten Knoten. Das trennt zwei Optimierungsaufgaben. Knotenanzahl und Tensorgröße sind keine GPU-Zeitangaben. Diese Zahlen sind Stichproben der Graphprotokollierung.

## Die 18 HTTP-400-Antworten

Die 21 Werkzeuggruppen enthalten 54 Aufrufe. Bei allen stimmen `raw_valid`, `parsed` und `released` überein. Antwort 22 war Text. Alle 18 Meldungen `reason=consecutive_assistant` sind mit einer 400-Exception gepaart.

| Freigegebene Aufrufe pro Antwort | Anzahl Antworten | 400 je Antwort im Folgeintervall | Gesamt |
| ---: | ---: | ---: | ---: |
| 0 | 1 | 0 | 0 |
| 1 | 6 | 0 | 0 |
| 2 | 4 | 0 | 0 |
| 3 | 5 | 1 | 5 |
| 4 | 5 | 2 | 10 |
| 5 | 1 | 3 | 3 |

**Starke Erklärung für diese 400er.** Bei jeder von 22 Antworten und bei allen vier Antworten der ersten Nano-Serie stimmt die Anzahl exakt mit `max(Aufrufe − 2, 0)` überein. Die Zuordnung erfolgt nach Logreihenfolge zwischen zwei `Q4R_TOOL61`-Abschlüssen. In der früheren Simulation erklärt diese Regel auch den einzelnen Fehler nach drei Aufrufen.

Am 22.12. wurde [Unsloth Studio #24800](https://github.com/unslothai/unsloth/pull/24800) aufgenommen. Für das Platzbudget vor einem Aufruf erzeugte [die frühere Fassung](https://github.com/unslothai/unsloth/blob/0d6c2f25599980a0bec1d6a54e9e6031771d641d/studio/backend/core/inference/llama_cpp.py#L66071-L66099) pro noch ausstehendem Aufruf eine Assistant-Nachricht. Bei mindestens zwei ausstehenden Aufrufen wurde die Hilfsanfrage abgewiesen. Die Ersatzschätzung konnte die ersten Ergebnisse stärker kürzen. [Die Änderung](https://github.com/unslothai/unsloth/commit/2469cb8f06513b263bbebd0d84afa1083dea4eb3) fasst die ausstehenden Beschreibungen für diese Zählung in einer Nachricht zusammen. Der [Zählpfad](https://github.com/unslothai/unsloth/blob/2469cb8f06513b263bbebd0d84afa1083dea4eb3/studio/backend/core/inference/llama_cpp.py#L67741-L67796) kann `/apply-template` verwenden. In unserem Test61 ruft dieses Ziel denselben Parser auf wie die Generierung (`server-context.cpp` ab 12140, `server-common.cpp` ab 1738).

Der lokale Nachbau der Rollenanzahl ergibt für die bisherige Form 18 + 1 und für die zusammengefasste Form 0 + 0 Ablehnungen. Er bildet den Normalfall ohne Zusatzhinweis bei überschrittenem Werkzeuglimit ab. Der installierte Studio-Stand und der tatsächliche HTTP-Pfad fehlen im Log. Die 18 Meldungen daher nicht als 18 fehlgeschlagene Werkzeugausführungen werten. Umgekehrt beweisen 54 Freigaben keine 54 fehlerfreien Ausführungen. Der frühere manuell bestätigte Speicherfehler bleibt eigenständig offen. Die [Tests zu Feldreihenfolge, Bestätigung und Persistenz](../verification/test62/README.md) bleiben erforderlich.

## Flash Next · Gleicher Bildaufbau, unterschiedliche Arbeit

Für den ersten Auftrag stimmen alle neun protokollierten Startindizes und Bildlängen überein, siebenmal 644 und zweimal 350, zusammen 5.208 Zeilen. Die folgende Rechnung nutzt auf beiden Seiten dieselben Host-Zeitmarken von `encoding mtmd batch` über `decoding image batch` bis `image decoded`. Dadurch ergeben sich geringe Rundungs- und Abgrenzungsunterschiede zur internen Test61-Instrumentierung.

| Erster Auftrag | Original mit n-Gramm | Test61 mit MTP | Test61 minus Original |
| --- | ---: | ---: | ---: |
| Hostzeit bis Bild-Batch | 5,222 s | 3,174 s | −2,047 s |
| Bild-Batch bis Ende | 5,742 s | 19,625 s | +13,883 s |
| Gesamte Bildintervalle | 10,964 s | 22,800 s | +11,835 s |
| PP außerhalb dieser Intervalle | 113,491 s | 107,421 s | −6,070 s |
| Gesamter PP | 124,455 s | 130,220 s | **+5,765 s** |
| Erste Ausgabe | 64 Tokens, 20,05 t/s | 98 Tokens, 27,25 t/s | andere Ausgabe |

Das Original war beim Kaltstart um 5,765 s schneller. Bei zwei vollständigen Originalantworten waren es 20,33 t/s. Über die erste Test61-Antwort beträgt der beobachtete TG-Abstand zum ersten Original gut 35,9 %. Der gesamte Vergleich vermischt andere Builds, Draft-Methoden und Antwortinhalte. Das ist kein isolierter Beleg für die Kosten von MTP. `process_mtmd_chunk` leitet die Bild-Embeddings über einen Callback an `common_speculative_process` weiter. Ob dort Nachführung oder zuvor aufgelaufene GPU-Arbeit wartet, ist der kleine Untersuchungsauftrag für Flash. Keine Umgehung der Synchronisation, der Mediengrenzen oder der DFlash2-Pause.

## Muse · Zurückgestellt

Beim Original 18,757 s PP und 18,187 s TG für 273 Ausgaben. DFlash2 nahm 83 von 567 Vorschlägen an (14,6 %). Beim ersten Test61-Auftrag 18,644 s PP und 20,184 s TG für 290 Ausgaben. Die kürzere Originalantwort und der kleine Abstand rechtfertigen keine allgemeine Rangfolge. Beide erreichen beim Prefill knapp 475 t/s. Für Test62 bleiben bestehende Profile und Regressionstests erhalten. Keine neue Muse-Optimierung.

## Alle Nano-Antworten

Kontext jeweils am regulären Ende. TG schließt den ersten Token aus. HTTP 400 bezeichnet den nachfolgenden Abschnitt, keine Zuordnung zu einem konkreten Werkzeug. Leere Bildspalte bedeutet keine neue Kodierung.

| Nr. | Kontext | Frisch | PP s | Ausgaben | TG/s | Freigaben | HTTP 400 | Neue Bilder |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 17.064 | 16.630 | 13,748 | 435 | 33,41 | 2 | 0 | – |
| 2 | 20.308 | 3.044 | 3,002 | 201 | 37,35 | 3 | 1 | – |
| 3 | 25.181 | 4.355 | 4,449 | 519 | 40,95 | 2 | 0 | – |
| 4 | 27.653 | 1.663 | 1,692 | 810 | 38,58 | 4 | 2 | – |
| 5 | 30.716 | 2.870 | 3,287 | 194 | 42,31 | 4 | 2 | – |
| 6 | 35.149 | 4.066 | 11,190 | 368 | 39,64 | 5 | 3 | 4 |
| 7 | 40.591 | 5.022 | 13,802 | 421 | 41,34 | 4 | 2 | 5 |
| 8 | 45.780 | 4.055 | 4,807 | 1.135 | 36,69 | 3 | 1 | – |
| 9 | 48.388 | 1.816 | 2,313 | 793 | 38,32 | 2 | 0 | – |
| 10 | 55.331 | 6.303 | 8,378 | 641 | 36,73 | 3 | 1 | – |
| 11 | 61.891 | 3.493 | 4,960 | 3.068 | 37,21 | 1 | 0 | – |
| 12 | 63.741 | 690 | 1,331 | 1.161 | 37,90 | 1 | 0 | – |
| 13 | 64.245 | 337 | 0,737 | 168 | 50,21 | 4 | 2 | – |
| 14 | 68.937 | 4.029 | 12,852 | 664 | 38,25 | 3 | 1 | 4 |
| 15 | 78.492 | 9.198 | 15,173 | 358 | 45,25 | 3 | 1 | – |
| 16 | 86.441 | 7.799 | 12,908 | 151 | 43,08 | 1 | 0 | – |
| 17 | 91.633 | 3.482 | 6,297 | 1.711 | 35,13 | 1 | 0 | – |
| 18 | 92.500 | 654 | 1,532 | 214 | 41,06 | 4 | 2 | – |
| 19 | 97.782 | 4.029 | 14,279 | 1.254 | 38,04 | 1 | 0 | 4 |
| 20 | 99.215 | 142 | 0,461 | 1.292 | 41,65 | 2 | 0 | – |
| 21 | 100.226 | 335 | 0,847 | 677 | 37,27 | 1 | 0 | – |
| 22 | 102.805 | 895 | 2,000 | 1.685 | 36,55 | 0 | 0 | – |

**Belegstatus.** Auswertung lokal mit fünf freigegebenen Logs, davon drei neu und zwei als Vergleich. Die Prüfschritte, Kontrollfälle und Grenzen stehen im [Prüfverzeichnis](../verification/analysis62/README.md). Private Rohdaten bleiben außerhalb von Git.
