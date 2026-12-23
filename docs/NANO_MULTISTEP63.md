# Nano · Mehrere Vorschlagsquellen und exakte Verifikation auf gfx1151

23.12.2026 · [Roadmap](ROADMAP.md) · [Arbeitsplan und Abnahme](NANO_BACKLOG63.md) · [Reproduzierbare CPU-Versuche](NANO_LAB63.md) · [Pfadvergleich](NANO_TRACE63.md)

**Empfehlung.** Zuerst eine kurze neuronale Kette um besonders günstige Folgeangebote aus Text und bereits berechneten Kandidaten ergänzen. Das kann dieselbe Viererprüfung nutzen und eine weitere neuronale Berechnung ersetzen. Danach die vierte Zeile zwischen Tiefe und Alternative aufteilen. Bei breiteren Fenstern entscheidet der gemessene Mehraufwand der Experten. TensorFold-DFlash2 bekommt einen eigenen Kompatibilitäts- und Kostenversuch. Die Zielverteilung bleibt unter alleiniger Kontrolle des vollständigen Rulith-Zielpfades.

## 1. Was die Ziele auf diesem Rechner verlangen

[Ausgangslage](FIELD62.md) unter Windows HIP, Radeon 8060S, 128 GiB mit rund 96 GiB dediziert und 32 GiB für Windows, ein Slot, Kontextkapazität 262.144, UD-Q4_K_XL. Test62-Nano-PP erreichte in einem Feldlauf bei 134.073 frischen Positionen einschließlich 7.017 Bildzeilen 991,39 PP und über die sieben Antworten 31,05 TG. Die separate adaptive Variante erzielte 33,54 TG. Ein kontrollierter Vergleich muss beide Kennzahlen am selben Paket messen.

Die für die Planung genannte Gufo-Spanne 60–90 TG und ca. 2.000 PP bei 130k dient als **Referenzziel**. Aus den vorhandenen Protokollen ist diese Kombination für einen kalten, unveränderten 130k-Chat noch nicht nachgewiesen. Gufo r31 erreichte bei 91.432 Positionen mit 7.162 frischen und 1.449 Ausgabetokens 55,8 TG. r28 kam nach Kontextfehlern bei 118.911 mit 4.163 frischen auf 49,4 TG und 1.984 PP. Kurze Antworten und warme Präfixe getrennt ausweisen.

**Rechenregel.** C umfasst die gesamte Runde einschließlich Vorschlag, Ziel, Wartezeiten, Korrektur, Rücknahme und Pflege aller aktiven Drafter. Y zählt bestätigte Folgetokens einschließlich einer etwaigen Korrektur oder des Bonustokens. `TG = 1000 × ΣY / ΣC_ms`. Ein Baum mit T Zielzeilen kann bei der hier verwendeten Aufteilung mit Anker höchstens T Tokens ausgeben. Bei Verzweigung begrenzt die längste gültige Kette den Ertrag zusätzlich.

| Dauer der Runde | Y für 70 TG | Y für 90 TG | Y für 100 TG | Y für 130 TG |
| ---: | ---: | ---: | ---: | ---: |
| 30 ms | 2,10 | 2,70 | 3,00 | 3,90 |
| 35 ms | 2,45 | 3,15 | 3,50 | 4,55 |
| 42,5 ms | 2,98 | 3,83 | 4,25 | 5,53 |
| 50 ms | 3,50 | 4,50 | 5,00 | 6,50 |
| 60 ms | 4,20 | 5,40 | 6,00 | 7,80 |
| 68,904 ms wie bisher | 4,82 | 6,20 | 6,89 | 8,96 |

**Folgerung.** Zwei vorhergesagte Tokens mit Anker ergeben maximal drei. Selbst perfekte Annahme verlangt 30,00 bzw. 23,08 ms für 100 bzw. 130 TG. Eine Viererprüfung erreicht bei 42,5 ms höchstens 94,1 TG. Im bisherigen Lauf war Y=2,139. Bei unverändertem Y wären für 100 TG nur 21,39 ms verfügbar. Bei 42,5 ms reichen Y=2,55 bis 2,98 für 60–70 TG. Der zweite Weg zu hohen Spitzen sind lange, sehr sichere Kopien. **100–130 TG bleiben Forschungsziele**, zuerst für geeignete strukturierte Antworten, danach getrennt für freie Sprache und lange Agentenläufe.

### Wie viel Gewicht pro Runde bewegt werden darf

[AMD](https://www.amd.com/de/products/processors/desktops/ryzen/ryzen-ai-halo/ryzen-ai-max-plus-395.html) nennt 40 CUs und 256 GB/s. Theoretisch stehen bei 100 TG 2,56 GB je ausgegebenem Token und bei 130 TG 1,97 GB zur Verfügung. CPU, GPU und Anzeige teilen sich die Bandbreite. Pro Lauf die effektive lokale Rate unter derselben Last bestimmen.

[Formmodell](NANO_HW63.md) für den Zielpass mit vollständigem Kopf, gemeinsamem Anteil einmal gelesen und disjunkten Experten je Zeile, ohne Cachetreffer. Gerundet `4,582 + 0,936 × T` dezimale GB. Zwei gegensätzliche Annahmen stecken darin. Gemeinsame Gewichte sind optimal geteilt, geroutete Gewichte überhaupt nicht. Die Tabelle ist ein Szenario, keine universelle Untergrenze.

| Zielzeilen T | Gewichtsvolumen | Ideale Transferzeit bei 256 GB/s | Y für 100 / 130 TG allein bei dieser Zeit |
| ---: | ---: | ---: | ---: |
| 3 | 7,390 GB | 28,87 ms | 2,89 / 3,75 |
| 4 | 8,326 GB | 32,52 ms | 3,25 / 4,23 |
| 8 | 12,070 GB | 47,15 ms | 4,71 / 6,13 |
| 16 | 19,558 GB | 76,40 ms | 7,64 / 9,93 |
| 32 | 34,534 GB | 134,90 ms | 13,49 / 17,54 |

KV, Aktivierungen, Vorschläge und Zustand kommen hinzu. Mehrfachnutzung bei gleichem Experten, übersprungene W2-Paare und ein günstigerer Kopf können diese Modellwerte verringern. U pro Schicht sowie W2-Masken aus E0 erfassen. `U` ist erst nach der Routenauswahl bekannt. Für die Auswahl des nächsten Fensters nur historische Aggregate und zugängliche Merkmale verwenden. Eine Vorhersage des exakten Routings durch einen zusätzlichen Zielpass würde den Gewinn gefährden.

### Wie realistisch sind die Sprünge?

[Die 29 Test62-Fenster](NANO_TRACE63.md) verorten überschlägig 17,43 ms beim Vorschlagen und 46,87 ms bei der Verifikation. Der Vergleich bei rund 90k ist besonders aufschlussreich. Test61 und Gufo erreichen 2,308 und 2,288 bestätigte Tokens je Runde bei 65,70 und 41,04 ms. Gufo war in diesen beiden Läufen vor allem **früher mit der Runde fertig**. Die Hauptarbeit bleibt, dieselben Gewichte über mehrere Zeilen zu teilen und unnötige Projektionen zu entfernen.

| Rechenfall ab Nano-PP | TG bei gleichbleibendem Y=2,1393 | Konsequenz |
| --- | ---: | --- |
| Heutige 68,904 ms | 31,05 | Ausgangswert |
| Drei Draftköpfe von je 816 auf 55,38 MiB gemäß D1/D2, einmaliger Transfer bei 256 GB/s, sonst alles gleich | 35,9 | Rechenbeispiel mit 9,35 ms weniger Verkehr. Zusätzliche Auswahlkosten können den Gewinn verringern, niedrigere reale Bandbreite kann ihn vergrößern. |
| Gesamten Vorschlag auf null setzen | 41,56 | Theoretische Grenze bei unverändertem Rest |
| Gesamte Runde auf 42,5 ms bringen | 50,34 | Erstes anspruchsvolles Gesamtziel. 60–70 TG setzen höheren Ertrag oder noch schnellere Prüfung voraus. |

**Was bei langen Kopien nötig wird.** Nur als Sensitivitätsrechnung mit konstanter bedingter Annahme a je erreichter Stelle und T Zielzeilen gilt `Y = 1 + a + … + a^(T−1)`. Die folgende Tabelle löst das Polynom per Bisektion im Intervall 0 bis 1. Die angenommenen Zeiten sind Budgets. Tatsächlich jede Überlebensstufe separat auswerten. Die übliche Gesamtquote angenommene/getätigte Vorschläge ist kein Ersatz für a.

| T und angenommene Dauer | Erforderliches a für 70 TG | für 100 TG | für 130 TG |
| --- | ---: | ---: | ---: |
| 4 in 42,5 ms | 80,5 % | unmöglich | unmöglich |
| 8 in 60 ms | 80,3 % | 91,6 % | 99,3 % |
| 16 in 90 ms | 85,4 % | 91,6 % | 95,6 % |
| 32 in 150 ms | 90,9 % | 94,4 % | 96,5 % |

**Bewertung.** 50 TG ist ein begründetes erstes Bauziel. 60–70 TG sind ein plausibles zweites Ziel mit kurzen Prüfungen und besseren Treffern. Bei 90 TG müsste eine 42,5-ms-Viererprüfung schon rund 97 % pro erreichter Stufe schaffen. Für 100–130 TG in freier Sprache fehlt derzeit ein belastbarer Nachweis. Diese Schwellen bei strukturierten Aufgaben früh messen, hohe Wiederholung nur bei korrektem Ergebnis werten. Bei der Zwischenabnahme für PP und TG jeweils den gleichzeitigen Wert der anderen Kennzahl sowie die komplette Zeit bis zum korrekten Tool-Ergebnis ausweisen.

## 2. Basalt 0.11.0 auseinandernehmen

[Release](https://github.com/jesdga95/basalt/releases/tag/v0.11.0), Code [14a54d72](https://github.com/jesdga95/basalt/tree/14a54d72362ff3c92d15acc19fd3054cf20bc3b6). RTX 5090, 400 W, INT8-KV, automatische Platzierung, zwei Läufe je Version. Gespräch 270 → 377 TG (+39,6 %), Prosa 274 → 375 (+36,9 %), strukturiertes JSON 471 → 1.700 (+261 %), 16k-PP 12.073 → 14.543 und 64k-PP 13.821 → 15.845. Das sind Versionsunterschiede. Die folgenden Einzelversuche haben andere Basen und werden weder addiert noch multipliziert.

### #4079 betrifft den verifizierenden Kopf

[PR und Rohdaten](https://github.com/jesdga95/basalt/pull/4079) · [2-Bit-Packung](https://github.com/jesdga95/basalt/blob/14a54d72362ff3c92d15acc19fd3054cf20bc3b6/src/kernels/cuda/mx_vhead.cu#L156-L198) · [Schwellen](https://github.com/jesdga95/basalt/blob/14a54d72362ff3c92d15acc19fd3054cf20bc3b6/src/kernels/cuda/mx_vhead.cu#L24-L42) · [erneute Berechnung](https://github.com/jesdga95/basalt/blob/14a54d72362ff3c92d15acc19fd3054cf20bc3b6/src/kernels/cuda/mx_vhead.cu#L559-L636) · [Zulassung](https://github.com/jesdga95/basalt/blob/14a54d72362ff3c92d15acc19fd3054cf20bc3b6/src/models/mistral5/session_decode.cpp#L37-L57) und [min-p](https://github.com/jesdga95/basalt/blob/14a54d72362ff3c92d15acc19fd3054cf20bc3b6/src/models/mistral5/session_decode.cpp#L128-L136).

- Eine Zusatzdarstellung derselben 262.144 Zeilen enthält 2 Bit je Gewicht und eine FP16-Skala je 32 Gewichte. Zusammen 192+48=240 MiB. Das Original in Basalt ist 792 MiB MXFP8. Bei Rulith rechnen wir mit 816 MiB Q8_0, vor Ort Typ prüfen. Gewichtsgröße des Gesamtmodells und Datentyp des Ausgabekopfs unterscheiden.
- Bei vier Prüfzeilen sank die gemessene Kopfzeit 491 → 178 µs. Bei 32 Zeilen 884 → 646 µs. Für flache Werteverteilungen wurde die Auswahl langsamer als die Vollrechnung. Das Gesamtgespräch gewann 6,7 %, Prosa 3,3 %, der strukturierte Fall verlor 1 %. Im separaten min-p-Vergleich bei 240k ergibt der Mittelwert 228,25 → 240,0 TG, ca. +5,1 %.
- Die Abstände 4 zum ungefähren Rang 64 und 12 zusätzlich zur min-p-Tiefe sind empirisch. Im Versuch waren frühere kleinere Margen unzureichend, ein relativer Fehler betrug 9,3 Logits. Die Übernahme als exakter Ausschluss ist damit nicht begründet. Ruliths historisches Profil mit Präsenzstrafe 1,5 fällt bereits aus dem entsprechenden einfachen Zulassungsfall. Rohlogits, Logprobs, Masken, Grammatik-Neuziehung, unbekannte Ketten und erzwungene Tokens erfordern die vollständige Ausgabe.
- Für Q8_0 wären bei **einmaligem gemeinsamem Lesen** je Prüfpass 576 MiB Differenz vor der Nachrechnung, ideal 2,36 ms bei 256 GB/s. Bei C=68,904 ms und gleichbleibendem Y entspräche das isoliert ca. +3,5 %. Bei 4 Zeilen die Differenz nicht nochmals vervierfachen. Den tatsächlichen Wiederlesefaktor messen. Bei vereinfachtem Volumen `240 + 816×f` MiB muss die Vereinigung f der nachgerechneten Zeilen unter 70,6 % liegen. Zusätzliche Transaktionen verringern diesen Spielraum.

**Zwei getrennte Projekte.** D1–D3 im bisherigen [Backlog](NANO_BACKLOG63.md) betreffen den Vorschlag. Dort darf die Vorauswahl 1- oder 2-bittig sein, sofern korrekt verifiziert wird. Fürs Ziel gelten [Screen54](SCREEN54.md) und [Shadow54](SCREEN54_SHADOW.md). Die bisherige Diagnose läuft nach dem vollen Kopf mit einer Zeile und FP64-Referenz. Ein Diagnoseerfolg allein spart keine Projektion.

**Sichere Zielauswahl.** Für jede Zeile i braucht man eine obere Grenze Uᵢ des realen FP32-Ergebnisses nach der relevanten Samplertransformation. Einen kleinen Satz exakt auswerten. Greedy darf nur Uᵢ strikt unter dem besten bestätigten Wert ausschließen, Top-k strikt unter dem k-ten bestätigten. Für T=1, top-p=1, min-p=0,005, keine sonstigen Filter, min-keep ≤1 liegt die mathematische Grenze 5,298317 Logits unter dem Maximum. Nur nach außen gerundet und unter Berücksichtigung der tatsächlichen Filterreihenfolge verwenden. Allgemeines Top-p benötigt die Gesamtmasse. Bei fehlendem Beweis oder einem vollen Kandidatenpuffer vor jeder Auswahl den Vollpfad verwenden. Im aktuellen HIP-Produkt [Q8_0 × Q8_1](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/vecdotq.cuh#L246-L259) zählen Integer-Dot, Blockskalen, Rundung, Reihenfolge und der konkrete Kernel. Der Term `‖w−ŵ‖₂ ‖x‖₂` allein deckt keine Implementierungsabweichungen ab.

**Eigenes CPU-Ergebnis.** Auf 262.144 × 3.072 synthetischen Gewichten mit vier Abfragen ließ die gewählte konservative Schranke bei 1 und 2 Bit sämtliche Zeilen zu, selbst mit bekanntem exaktem Sieger. Ein alternativ aufgeteiltes 6+2-Bit-Format musste bei Greedy 0,74 %, bei Top-20 6,43 % und bei min-p 17,86 % als Vereinigung nachlesen. Bei vollständigem erneuten Lesen dieser Zeilen entspräche das ca. 631/677/771 MiB vor weiteren Nebenkosten. Der beste dieser Fälle spart ideal nur 0,76 ms. Kein Benchmark mit Modellgewichten und keine Nachbildung der Basalt-Quantisierung. [Versuchsaufbau und Einschränkungen](NANO_LAB63.md). Die erste Umsetzung verwendet die billige Suche deshalb nur beim Vorschlagen. Das 6+2-Layout wäre ein späterer Schattenversuch ohne dauerhafte zweite Vollkopie.

### #3741 trennt regelmäßige Folgen vom Speichereffekt

[PR und ABBA-Werte](https://github.com/jesdga95/basalt/pull/3741) · [Folgeerkennung](https://github.com/jesdga95/basalt/blob/14a54d72362ff3c92d15acc19fd3054cf20bc3b6/src/spec/suffix_drafter.cpp#L274-L366) · [Planer](https://github.com/jesdga95/basalt/blob/14a54d72362ff3c92d15acc19fd3054cf20bc3b6/src/models/mistral5/memory_plan.cpp#L209-L237) · [Gewichtsreserve](https://github.com/jesdga95/basalt/blob/14a54d72362ff3c92d15acc19fd3054cf20bc3b6/src/models/mistral5/model.cpp#L94-L111).

| Test | Gespräch | JSON | Prosa |
| --- | ---: | ---: | ---: |
| Konstante Anfangsbelegung | 239,3 → 236,7 | 476,8 → 1.083,3 | 244,6 → 246,3 |
| Automatische Belegung | 238,2 → 292,9 | 478,2 → 1.262,0 | 247,3 → 289,7 |

Beim festen Vergleich steigen die JSON-Tokens pro Fenster von 3,29 auf 17,07, während die Fensterzeit von 6,90 auf 15,76 ms wächst. Gespräch und Prosa liegen nahe am Ausgangswert. Die automatische Platzierung erhöhte die Zahl anfänglicher Expertenkopien pro Schicht von 207 auf 275. Die ersten zusätzlichen Prozentpunkte sind hier von echter Nichtresidenz abhängig.

**Übernehmen.** Kandidaten aus bereits bestätigter Ausgabe für wiederholtes Format, Zyklus und konstante Zahlenschritte. Basalt begrenzt die Schrittsuche auf 256 Token Abstand und Zykluslängen bis vier. Nur vollständig rekonstruierbare Tokenfolgen vorschlagen. Seine bis zu 32 **Prüfzeilen** gelten für den einzelnen Greedy-Fall. Bei Sampling und Grammatik bleibt der normale Weg. In Test62 begrenzt `tools/server/nano62.h:19–21` neuronale Angebote auf drei, `copy42.h:8–27` den betreffenden Kopierpfad auf sieben sowie auf die reale Rücknahmekapazität. Erst 4/8 Zeilen, dann 16/32 nach State-Prüfung. Bei Tools keine Fortschreibung von IDs, Zahlen oder Werten aus bloßer Mustertreue. Eine erwünschte Wiederholung in einer Tabelle und ein wiederholter fehlerhafter Tool-Aufruf sind getrennt zu behandeln.

**Zurückstellen.** Beim bereits residenten Nano entfallen voraussichtlich kaum Hauptspeicherzugriffe durch weitere Expertenkopien. Reale Transfers und Auslagerung prüfen. Unbelegter logischer Kontext ist kein Nachweis freier physischer Seiten. Weder einen zweiten Expertensatz anlegen noch im laufenden Prefill auf die rechtzeitige Rückgabe geliehener Seiten vertrauen. Unter Windows auf dem gemeinsamen Speicher der 8060S haben KV-Wachstum, Bildpuffer, Graphen, Desktop und Rücknahme Vorrang. Ein späterer Versuch erfordert echte seitenweise Reservierung, exklusives Eigentum, Stream-Fences und Ablehnung vor dem nächsten Wachstum bei fehlender Reserve. Kein erneuter Überlastversuch mit G64.

## 3. TensorFold-DFlash2 konkret in Test62

[Modellkarte](https://huggingface.co/TensorFold/NemoChonk-Nano-95B-A7B-DFlash2) und [Implementierung 2e284b6f](https://github.com/ashhart/TensorFold/tree/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749). Die Modellkarte wurde gelesen. Die Originaldatei `config.json` war über die Webansicht nicht separat abrufbar. Die folgenden Schlussfolgerungen beruhen zusätzlich auf den konkreten Modelllesern, Testdaten und Ausführungspfaden von TensorFold. Die 81 Tensoren des 1.843.449.008 Byte großen BF16-Dateisatzes wurden weder geladen noch hier validiert. Vor einer Umsetzung Originaldatei, Prüfsummen, Tokenizer, Lizenz und Leserechte prüfen. Kein automatischer Download oder Modellbestandteil im Rulith-Paket.

### Der entscheidende Unterschied liegt vor der ersten Draft-Zeile

[Nano-Konfiguration](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/engines/vulkan_tf/src/nemochonk_dflash2_config.zig#L6-L35), [Testkonfiguration](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/zig/src/families/nemochonk/dflash2_config.zig#L217-L250), [Tensorzuordnung](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/engines/vulkan_tf/src/nemochonk_dflash2_weights.zig#L86-L152). 5 Blöcke, H=3.072, FFN=12.288, 24 Query- und 8 KV-Köpfe zu 128, vier lokale Fenster à 4.096, eine globale Schicht ohne RoPE, Blockbreite 16, Masken-ID 999. Dynamische Faltung mit Breite 4 und Gruppenbreite 16. Kandidatenauswahl Rang 256, Top-32. Vokabular 262.144. Der vorhandene Loader arbeitet mit GGUF. Eine geprüfte Konvertierung mit vollständiger Metadatenzuordnung oder ein separater Leser ist nötig.

Quellzeilen hier und im Arbeitsplan beziehen sich wie im [rekonstruierten Test62](NANO_TRACE63.md) auf `N = src/models/nemochonk.cpp`, `X = common/speculative.cpp`, `L = src/llama-context.cpp` und `S = tools/server/server-context.cpp`. `D = src/models/dflash.cpp` bezeichnet ebenfalls die Version nach den Rulith-Patches.

| Anforderung | Befund im aktuellen Code | Nötige Anpassung |
| --- | --- | --- |
| Fünf `block_readout`-Werte | `X:1312–1321` aktiviert einzelne Layer-Inputs. `N:434–488` führt drei Residualströme und stellt die benötigten Ausgaben für DFlash nicht bereit. `src/llama-graph.cpp:1596–1600` und `L:3001–3028` verlangen nichtleere Tensoren genau einer Hidden-Breite. | Vor Aktivierung eigener Nano-Geometrie- und Featurevertrag. Der unveränderte Pfad kann bei fehlender Ausgabe in eine Assertion laufen. |
| Richtige Zuordnung | [Vulkan](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/engines/vulkan_tf/src/nemochonk_model.zig#L236-L276) und [Metal](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/zig/src/families/nemochonk/forward.zig#L176-L214) verwenden nach Block 0/10/19/29 die normalisierte Eingabe des nächsten Mixers, nach 39 den finalen Kopf-Readout. | In `N:367–390,437` den vorhandenen `cur` bei il=1/11/20/30 den Slots 0/10/19/29 zuordnen. In `N:487–488` den finalen `x` für Slot 39 abgreifen. Niemals den ungemischten dreifachen `l_out`, den Mittelwert oder den MoE-Shortcut wählen. Den letzten Slot nicht zu Layer 40 verschieben. |
| Vollständige letzte Zeile jeder Position | `N:271–280,450–464` kann vor dem letzten FFN auf die angeforderten Ausgaben kürzen. | Für benötigte Tap-Zeilen vor dem Verkürzen vollständige Berechnung garantieren. Erst nach Gewinnung aller benötigten Hidden-Zeilen Logits beschneiden. Im übrigen Prompt den schnellen Pfad bewahren. |
| Kein RoPE in Schicht 4 | `D:870–877,912,1037–1038` rotiert in diesem Pfad injizierte K und neue Q/K ohne passenden schichtweisen Ausschluss. | Metadatum für diese Maske auswerten, bei K-Injektion **und** beim Draft-Schritt anwenden. Positionszählung, Theta, Normalisierung und SWA-Grenzen separat prüfen. |
| Blocklänge und Vorgänger | [Vorwärtslauf](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/engines/vulkan_tf/src/nemochonk_dflash2.zig#L310-L395) mit einem bekannten Token und 15 Masken. Bidirektionale Block-Attention, kausale Faltung. `X:997–1002,1715–1736` kann bei gewöhnlichen Profilen nur `n_draft+1` Eingaben aufbauen. | Alle 16 Zeilen durch die Schichten rechnen, erst die Ausgabereihen und die Zielprüfung verkürzen. Einen auf drei gekappten Verify-Wunsch nie still als Vierer-Diffusionsblock ausführen. |
| Auswahl | `D:559–663,1110–1236` besitzt Vorgänger-/Nachfolger-Tabellen, geteilten Kopf und bedingtes Überspringen der Ankerprojektion. `X:1791–1820` läuft im bestehenden Zweig am Maximum der Vorgängerzeile entlang. | Test auf IDs und Übergänge der 32+32²=1.056 Einträge je Kandidatenzeile, Starttoken, Zeilenversatz und exakte Abbildung ins Vokabular. Den Muse-Schalter nicht pauschal aktivieren. Für stochastische Vorschläge muss das tatsächliche bedingte q vorliegen. |
| Zwei Drafter | `X:3542–3601` begrenzt die Paarinitialisierung auf bestehende Qwen-Fälle. `X:4300–4651` hat Checkpoint- und Nachführungslogik, darunter Flash-spezifische Voraussetzungen. | [DMTP-Erfahrungen](DMTP.md) und [DFlash-Vertrag](DFLASH2.md) wiederverwenden. Eigenes Profil für Nano, separate Zustandsbesitzer, keine Übernahme eines Flash-Ringfensters von 2.048. |

Die Tabelle beschreibt eine Implementierungshypothese. Für jeden Slot vor dem ersten Leistungsvergleich die gleich positionierte Ausgabe gegen einen Referenzlauf mit überprüftem Gewichtsstand vergleichen. Bei unterschiedlicher Quantisierung zusätzlich die Driftrichtung gegen eine unabhängige Berechnung aus denselben Rulith-Strömen isolieren. Ein gleicher Tensorname oder eine ähnliche Kosinuszahl belegt keine richtige Zuordnung.

### Ein 130k-Zielpräfix erfordert nicht zwingend 130k Draft-Historie

Die Modellkarte beschreibt die letzte Schicht als volle Aufmerksamkeit. TensorFolds [Vulkan-Konfiguration](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/engines/vulkan_tf/src/nemochonk_dflash2_config.zig#L6-L32), [Metal-Konfiguration](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/zig/src/families/nemochonk/dflash2_config.zig#L5-L65) und [CUDA-Konfiguration](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/zig/src/families/nemochonk/cuda/dflash2_config.zig#L5-L65) setzen in den gelesenen Pfaden ein globales Draft-Fenster von 16.384. Das ist eine Laufzeitentscheidung. Für den Drafter zunächst zwei getrennte Versuche festlegen. Voller Kontext als Kontrollvariante, 16k wie in dieser Referenz als Versuchskandidat. Der Zielkontext bleibt bei beiden vollständig. Ein eingeschränkter Drafter darf die Vorschläge und damit die Ausbeute ändern. Die Zielverteilung bleibt nur bei korrekter Verifikation erhalten.

Mit BF16-KV kostet eine Position einer Schicht `2 × 8 × 128 × 2 = 4.096` Byte. Bei vier lokalen Ringen und einem globalen Ring ergeben sich folgende Größen. Rechts steht die Dimension nach Addition von 16 Blockpositionen und Aufrundung auf 128 wie [in TensorFold](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/engines/vulkan_tf/src/nemochonk_dflash2_config.zig#L68-L79).

| Globale Draft-Spanne | KV logisch | Mit Block und Rundung |
| ---: | ---: | ---: |
| 16.384 | 128 MiB | 130,5 MiB |
| 131.072 | 576 MiB | 578,5 MiB |
| 134.073 | 587,72 MiB | 590 MiB |
| 262.144 | 1.088 MiB | 1.090,5 MiB |

**Zusatzkosten.** Reines Parameterwerk etwa 1.758 MiB. Bei getrennten KV-Bänken kämen für die 16k-Variante rund 130,5 MiB hinzu. Fünf Abgriffe à 3.072 BF16-Werte brauchen bei 2.048 Positionen 60 MiB, in F32 120 MiB. Die Summe ist noch keine Freigabe. Checkpoints, temporäre Allokationen, Graphen, Adapter, Konvertierung und der bestehende MTP-Zustand fehlen. Allein eine komplette 134.073-Zeilen-Historie dieser Features würde 3.927,9 MiB BF16 oder 7.855,8 MiB F32 belegen. `L:2686–2692,3001–3040` und `X:1439–1572` auf Hostkopien prüfen. Besser die fünf Abgriffe in einem begrenzten Gerätebuffer hinterlegen, die Projektion dort ausführen und nur die benötigten Zustände behalten.

**Konkrete Prefill-Ersparnis gegenüber einem naiven DFlash-Port.** TensorFold [überspringt alte Blöcke bei der KV-Übernahme](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/engines/vulkan_tf/src/nemochonk_forward.zig#L222-L235). Die [Übernahme](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/engines/vulkan_tf/src/nemochonk_dflash2.zig#L242-L284) projiziert fünf Hidden-Zeilen in eine und erzeugt fünf K/V-Paare. Mathematisch 157.286.400 FLOP je Position für diese Produkte. 134.073 Positionen entsprächen 21,09 TFLOP, 16.400 nur 2,58 TFLOP. Rund **87,8 % dieser Zusatzarbeit** sind im idealen Endabschnitt vermeidbar. Im echten Batch kommt der überstehende Streifen hinzu. Das ist keine 87,8-%-Beschleunigung des Rulith-Prefills.

Rulith kann bei bekannter Endposition zusätzlich die **Erfassung selbst** für alte Abschnitte weglassen. Dafür vollständige Nachversorgung ab der letzten geeigneten Grenze sicherstellen. Bei unklarer Endposition, Rewind, kurzem Folgeturn, abgeschnittenem Medienblock oder Wechsel mitten in einem unverfügbaren Präfix auf MTP/Kopie bleiben. Ohne alte Zwischenwerte kann man den Drafter nicht spontan an beliebiger Position kostenlos einschalten. Das begründet die Trennung von Sitzungsauswahl und Rundensteuerung.

### Erwartete Kosten der Blockgenerierung auf Strix

[Anordnung der Gewichte](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/engines/vulkan_tf/src/nemochonk_dflash2_weights.zig#L94-L149) und [Auswahl des Kopfes](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/engines/vulkan_tf/src/nemochonk_dflash2.zig#L485-L503). Die fünf BF16-Schichten kommen für QKV, O und drei MLP-Projektionen auf 1.320 MiB, die beiden dynamischen Faltungsprojektionen pro Schicht auf zusammen 90 MiB über alle fünf. Die beiden 256-dimensionalen Codebücher umfassen gemeinsam 256 MiB, bei gezielten Zugriffen werden nur Ausschnitte gelesen. Einmaliges Lesen von 1.410 MiB, 128 MiB KV und 816 MiB gemeinsamem Q8_0-Ausgabekopf ergibt idealisiert **9,64 ms**, mit 576 MiB KV **11,48 ms**. Ohne vollen Kopf mit einer angenommenen 65.536er-Q8-Teilmenge wären es im ersten Fall 7,14 ms. Rechenarbeit, zusätzliche Zugriffe, Synchronisation, Layer-Normen, Auswahl und Rücknahme fehlen. Die Apple-Angabe von 2,75 ms pro Draft ist kein Zeitansatz für diesen Rechner.

Die [Vulkan-Implementierung](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/engines/vulkan_tf/src/nemochonk_forward.zig#L170-L182) schaltet DFlash2 im untersuchten Pfad bei Greedy zu. Die [Modellkarte](https://huggingface.co/TensorFold/NemoChonk-Nano-95B-A7B-DFlash2) nennt für 18 unbekannte Aufgaben bei Block 16 im Mittel 2,57 bzw. 2,42 Tokens pro Runde für Greedy bzw. Sampling und 3,74 beim gesampelten Tool-Teil. Apple-Tree-Messungen mit einzelnen Werten bis 7,00 und der 11-Prompt-Mittelwert 2,46 haben andere Bedingungen. Vor der Übernahme Zählung von Anker, angenommenen Vorschlägen und Bonustoken vereinheitlichen. Ein mittleres Y von 2,42 bei z. B. 45 ms entspräche 53,8 TG. Das ist eine Bedingungsrechnung.

**Gegenprobe für den Regler.** [Vulkan-Kostentabelle](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/engines/vulkan_tf/src/nemochonk_tree_plan.zig#L4-L11) bei acht bzw. neun Zielzeilen 71,5 → 98,5 ms, [Apple-Tabelle](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/zig/src/families/nemochonk/dflash2_probs.zig#L6-L17) bei acht 16,30 ms. Das sind im Code hinterlegte Konstanten für andere Varianten. Rulith auf HIP bekommt eigene Kosten. Bei einem Vorsprung von 60 auf 75 TG und 512 Folgetokens dürfen Last und Nachführung gemeinsam nur 1,71 s zusätzliche Einmalkosten erzeugen. Bei 64 Folgetokens sind es 213 ms. Kurze Tools rechtfertigen den Drafter deshalb eher über eine Sitzung mit wiederverwendbarem Zustand.

## 4. MTP und DFlash2 kombinieren

[Gufo #1810](https://github.com/gufo-org/gufo/issues/1810) behandelt Qwen4-35B-A3B. Der Fork meldete auf einem kurzen Greedy-Codefall 98,65 → 122 TG und bei rund 16k 68,35 → 87,81. Die [spätere Gegenprobe](https://github.com/gufo-org/gufo/issues/1810#issuecomment-7635763792) auf Strix mit eigener Implementierung und einem DMTP-spezifischen Checkpoint ergab bei einem Nutzer im Sampling 134,3 → 124,6 TG, bei vier −5,4 % und acht −4,8 %. Der erste Vorschlag verbesserte sich von 75 auf 79 %. Insgesamt standen 3,87 gegen 3,95 angenommene Tokens und 1,7 ms zusätzlicher Aufwand. Der Gegenversuch verwendete einen stärkeren DFlash2-Vergleich und einen anderen Tail. Kein Gewinnnachweis für Nano.

1. **Sitzung.** Nicht spekulieren, MTP oder DFlash2 mit eigenem sicheren Speicherprofil auswählen. Falls beide geladen sind, die Kosten der inaktiven Seite in jeder Runde anrechnen. Nur nach warmem, nachgewiesen identischem Präfix umschalten. Beobachtete Gewinne über den verbleibenden Horizont müssen Wiederanlauf und Lebenszyklus bezahlen.
2. **Runde.** Für passende Textstellen darf die billigere Kopie jede der Quellen ersetzen. Einen MTP-Schritt um Lookup erweitern. DFlash2 bei geeignetem vollständigem Zustand als unabhängige Alternative vorschlagen. Keine erneute Modellladung je Token.
3. **Echte Verkettung.** Der vorhandene Nano-Drafter ist kein ausgewiesenes DMTP-Tail-Modell. Ein von MTP vermutetes Token ersetzt weder die fünf bestätigten Abgriffe noch den dokumentierten Anker. Nur mit bewiesenem Konditionierungsvertrag oder passendem Checkpoint einen Versuch starten. Gleicher Zielzustand, gleiches Budget, MTP allein, DFlash2 allein, Umschaltung und Verkettung separat. [Stratas Nano-DMTP5](https://github.com/Niko1221/Strata/blob/715c2c3b1d19d4b87b1a930e20a3286d25765d11/engine/src/nemochonk/ncx/ncx_dmtp.inc#L1-L18) ist ein auf besondere LoRA-Slots und Auswahl trainierter weiterer Referenzweg mit gemeinsamem Zielpass. Daraus folgt keine Kompatibilität zum TensorFold-Checkpoint.

## 5. Nachdraften mit kontrollierter Verteilung

### Drei Varianten in aufsteigender Komplexität

**A · Ein MTP-Schritt, danach günstiger Text.** Der vorhandene MTP-Pfad in `X:2405–2504` kann schon vor dem Zielpass mehrere Tokens nacheinander erzeugen. Zwei Vorschläge und eine gemeinsame Zielrechnung sind also bereits möglich. Neu ist, **wer den nächsten Schritt bezahlt**. Nach dem ersten oder zweiten MTP-Token mit genau diesem hypothetischen Textpräfix in der lokalen Tabelle nachsehen. Wenn ein belastbarer Anschluss existiert, diesen deterministisch als nächsten Vorschlag mit q=1 anbieten. Sonst den bisherigen nächsten MTP-Schritt ausführen oder die Kette beenden. Im ersten Versuch nur den Rest der Runde mit Text auffüllen. Das erspart eine noch nicht gesicherte Rückkehr von einem Textvorschlag in den MTP-Zustand. Bei drei Vorschlägen bleibt es bei vier Zielzeilen. Erspart der neue Weg in einer 42,5-ms-Runde 3 ms, darf der erwartete Ertrag um weniger als 7,06 % sinken. Kontrollfall mit unverändertem Ziel und deaktiviertem Wörterbuch.

**B · Die vierte Zeile umwidmen.** [Gufo beschreibt die drei Formen](https://github.com/gufo-org/gufo/blob/a24cc2790230b2d077b6a140427114b2a6aba2a8/src/models/nemochonk_nano/nemochonk_engine.hpp#L430-L454) und [die Rücknahme](https://github.com/gufo-org/gufo/blob/a24cc2790230b2d077b6a140427114b2a6aba2a8/src/models/nemochonk_nano/nemochonk_engine.cpp#L2891-L2938). Für Rulith mit Anker R und erster und zweiter Vorhersage A/B die vierte Zeile dynamisch verwenden. Die Position eines Knotens folgt der Baumtiefe. Die physische Zeilennummer kann davon abweichen.

| Zielzeilen | Elternindizes, Wurzel −1 | Erwarteter Ertrag bei zielseitigem Ziehen ohne frühen Stop |
| --- | --- | --- |
| R, A, B, D | −1, 0, 1, 2 | 1 + a + ab + abd |
| R, A, B, C als Alternative zu A | −1, 0, 1, 0 | 1 + a + ab + c |
| R, A, B, E als Alternative zu B | −1, 0, 1, 1 | 1 + a + ab + ae |

a, b und d sind die konditionalen Zielwahrscheinlichkeiten entlang der Kette, c die unbedingte Alternative am Anker und e die Alternative nach A. Zum Planungszeitpunkt sind dies Schätzungen. Bei gleicher Dauer den größten Zusatzbeitrag wählen. Bei unterschiedlichen Kosten die **gesamten Quotienten** vergleichen. Ein abgedeckter zweiter Wurzelkandidat spart bei einer falschen ersten Vorhersage eine neue Runde. Die Breite bleibt vier und die Zahl gleichzeitig aktiver Experten kann sich trotzdem ändern. Gufos API belegt die Fähigkeit des Prüfers, nicht die tatsächliche Wahl in einem historischen Lauf.

**C · Vorsorgliche Fortsetzungen.** Während die GPU den bereits fixierten Zielpass rechnet, auf der CPU für höchstens zwei mögliche Enden kurze lokale Fortsetzungen nachschlagen. Die Treffer sind reine ID-Folgen. Bei stimmigem bestätigtem Präfix, Rollenstatus und unveränderter Epoche kann der richtige Vorschlag in die Folgerunde. Wenn das Bonus- oder Korrekturtoken noch unbekannt ist, nur eine Übergangstabelle vorbereiten und nach dem Draw nachsehen. Kein Warten auf unbrauchbare Arbeit. Erst danach eine GPU-Variante mit niedrigem Zusatzverkehr messen. Ohne verfügbaren aktuellen Hidden-State kann ein zusätzlicher neuronaler Schritt keine exakte Fortsetzung des Zielzustands vorwegnehmen.

Die Obergrenze idealer Überlappung zweier unabhängiger Teile A und B wäre `min(A,B)` Zeitersparnis. Bei gemeinsamem DRAM gilt zusätzlich `C ≥ (tatsächliche DRAM-Bytes A+B) / effektive Bandbreite`. Bei zwei Durchläufen am Bandbreitenlimit bleibt kaum Spielraum. CPU-Nachschlagen neben HIP, Vorbereitung kleiner Masken und die vorhandene Überlappung unabhängiger Routerarbeit sind die ersten Vergleichsfälle. Separate Puffer, begrenzte Queues und Events ohne hostseitige Gerätesynchronisation pro Knoten. Ablehnungen, Energie und Wartedauer mit erfassen.

### Wann ein Baum wirklich exakt ist

Für die erste Integration zwei Wege strikt trennen.

1. **Lineares Rejection Sampling.** Die Quelle der Position vor ihrer Zufallsziehung anhand des bisherigen Präfixes und der verfügbaren Merkmale festlegen. Jede Position im Entwurf kennt das tatsächlich verwendete q. Korrektur mittels `min(1,p(x)/q(x))` und bei Ablehnung der auf Summe eins normierten positiven Restmasse `(p−q)₊` des unveränderten Ziels. Bei einem deterministischen Wörterbuchtreffer x gilt `q=δ_x`. Ein vorab gezogener, vom aktuellen Token unabhängiger Modus darf sein bedingtes q verwenden. Werden mehrere gezogene Kandidaten nachträglich verglichen, ist das q des Gewinners im Allgemeinen falsch. Zwei faire Würfe, bevorzugt 0 wählen und q weiterhin als 50/50 melden, ergeben bei ebenfalls fairem p fälschlich 75 % Nullen. Das ist bei Auswahl, Zurückziehen oder Verlängern bereits gezogener Tokens relevant.
2. **Baum mit Zielziehung.** Baum vor der echten Zielziehung fixieren und ohne Kenntnis der künftigen Ziel-Zufallszahlen bilden. Greedy das echte Maximum nehmen. Beim Sampling nur am jeweils erreichten Knoten aus der vollständigen seriellen Zielverteilung ziehen. Ist das gewählte Token ein Kind, dessen bereits geprüfte Zeile nutzen. Andernfalls dieses Token ausgeben und die Runde beenden. Nur passende Kinder verfolgen, jedes Kind je Elternknoten höchstens einmal. Kein einfaches Ausprobieren mehrerer Geschwister mit derselben Rejection-Formel. Dieser Weg benötigt keine Annahme aus einer nachträglich veränderten Vorschlagsverteilung. Er kann weniger effizient sein als ein korrekt implementiertes Rejection Sampling. Beide unter derselben Last messen.

Beim Baum darf der Ziel-RNG nur für tatsächlich emittierte Tokens in der vorgesehenen Reihenfolge fortschreiten. Die lineare Methode muss den gesonderten Zufallsvertrag für Annahme und Korrektur erfüllen. Separater RNG für Vorschlagsarbeit und Erkundung. Gleiche marginale Verteilung garantiert bei geänderter Ziehungsfolge keine identischen Seed-Texte. Bis zur Prüfung explizit gesetzter Seeds die bisherigen Wege erhalten. Voreinstellungen beibehalten, den historischen und den Mistral-Vergleichssampler getrennt auswerten. Keine alten oder auf eine kleine Kandidatenliste reduzierten Zielwahrscheinlichkeiten in der Restmasse. Bei Grammatik, Bias, Tools und Reasoning-Budget alle zulässigen Zustände vor jeder Ausgabe wiederherstellen, sonst die komplette Referenz **vor** einer Änderung von RNG, Stream oder KV verwenden.

**Zustände pro Zweig.** Ein lineares Attention-Maskenfeld reicht bei Nano nicht. Jeder Knoten sieht das gemeinsame Präfix und ausschließlich seine Vorfahren. Absolute Position, Indexer-Sichtbarkeit, MQA-K/V und Indexzeilen bilden eine Einheit. GDP-Zustand und Conv-Historie müssen aus dem Elternzustand entstehen. Nach drei internen Updates je echtem Token die korrekte Zeile sichern. Das alte Snapshot-Fenster kann einen linearen Suffix verwerfen, aber nicht aus sich heraus Geschwister isolieren. Nur den gewonnenen Pfad in Ziel, MTP, Draft-KV, Grammatik, Penalty-Historie und Wörterbuch committen. Bei der Seitenwahl Indizes korrekt umsetzen. Ein unberechnetes Bonustoken bleibt bis zum nächsten Aufruf als Anker offen. Abort, Restore, Vision, Klon und Slotwechsel testen. Zunächst gegen getrennte serielle Berechnung jedes Pfades prüfen, danach Kurzbaum mit fester Elternmaske. Die [synthetischen Tests](NANO_LAB63.md) sind keine Prüfung des Nano-GDP-Kernels.

### Wie die Forschungsarbeiten die Planung ändern

| Quelle | Belastbare Aussage aus der Arbeit | Transfer und Grenze |
| --- | --- | --- |
| [Token Recycling](https://arxiv.org/pdf/2408.08696), Abschnitte 3.1–3.3 | Beim Prüfen verfügbare Top-Kandidaten als Nachfolger speichern, in späteren Schritten baumartig ablaufen. Untersucht überwiegend Greedy. | Auf bestätigtem Pfad und auf abgelehnten Prüfzeilen Kandidaten nur als Vorschläge getrennt speichern. IDs sind verwendbar, ihre alten Verteilungen sind es nicht. Keine globale, sitzungsübergreifende Tabelle. |
| [SpecBlock](https://arxiv.org/pdf/2605.07243), Abschnitte 3–4 | Abhängigkeiten innerhalb eines Blocks, Wiederbeginn an inneren Positionen, trainierter Rangkopf und kostenabhängige Anpassung. Berichtete 8–13 % gegenüber EAGLE-3 stammen aus dessen Versuchsanordnung. | Übernehmen lassen sich Blockplanung, Auswahl zwischen Breite und Tiefe und Kostenregel. Neue Shift-Schichten, Rangkopf und deren Training sind ein separates Modellprojekt. Keine Online-Gewichtsänderung in Studio. |
| [EVICT](https://arxiv.org/pdf/2605.00342), Abschnitte 3.2–3.3 und 4.4.1 | Verzweigungen vergrößern die Vereinigungsmenge benötigter Experten. Elternvollständige Kandidaten nach kumulativem Ertrag ordnen und den besten Präfix relativ zu gemessenen Kosten wählen. CPU-Aufwand kann die Ersparnis aufzehren. | Erste Priorität. Kleine vorbereitete Formen, Entscheidung ohne zusätzliche GPU-Rundreise, eigene HIP-Zeiten. Das gemeldete Mittel von 1,21× gegenüber EAGLE-3 lässt sich nicht auf Nano multiplizieren. |
| [Target Probability Reuse](https://arxiv.org/pdf/2610.29210), Abschnitte zu exakter Wiederverwendung und Root-Draw | Allgemein ist exakte direkte Wiederverwendung an den vollständigen neuen Kontext gebunden. Wer dafür einen Token zurückhält, kann den Ertrag verringern. Die gezeigte Überlappung mit eigenständigen Draftern nutzte auch zwei RTX A6000. | Nur eine wirklich verfügbare Zeile am identischen Präfix mit passendem Samplerzustand ist autoritativ. Vorherigen Bonus nicht still weglassen. Extrapass auf einer APU nur nach nachgewiesener Nettoersparnis. |

### Wörterbuch, N-Gramm und Prompt-Lookup

[TLAR aus Test40](TEST40_TLAR.md), [Regler aus Test42](TEST42_DRAFT.md) und die Text- und Projektorgrenzen aus `S:5394–5468` sowie `tools/server/nano60.h` beibehalten. Die Quellen getrennt zählen. Prompt-Lookup liest exakt passende bestätigte Textspannen. N-Gramm setzt einen lokal häufigen Übergang fort. Das Wörterbuch speichert längere bestätigte Phrasen. Recycling gewinnt einen möglichen Nachfolger aus bereits bezahlter Zielarbeit. Nicht gleichartige Vorschläge mehrfach als unabhängige Evidenz werten.

Erster Entwurf pro Slot mit 4.096 Einträgen × vier Paare aus ID und Zähler zu acht Byte, also 128 KiB Nutzdaten vor Schlüsseln und Verwaltung. Schlüssel aus kurzem Kontext, Rolle, Medientrennung und Epoche. Bei Kollision das genaue Suffix prüfen. Kandidaten nur aus bereits verfügbaren Top-Listen oder einer kleinen Geräteauswahl beziehen. Keine zusätzliche volle Logitkopie, keine persistierten Tool-Argumente oder fremden Inhalte. Quelle und Ablaufzeit markieren. Gleichstände deterministisch entscheiden. Abgelehnte Knoten dürfen lediglich die Vorschlagsquelle beeinflussen. Sie aktualisieren weder bestätigte Texte noch Target-KV, Tool-Aktionen oder Frequenzstrafen. Bei Schleifen denselben Übergang zeitweilig sperren, auf das unveränderte Ziel zurückfallen und die Ursache getrennt zählen.

## 6. Auswahlregel für den adaptiven Drafter

**Pro Sitzung** nur Modi mit passender Geometrie, warmen Zuständen und validierter Reserve aktivieren. Vor jedem unverifizierten Schritt nur anhand bereits verfügbarer Informationen entscheiden. Ein Modus kann mehrere Quellen enthalten, beispielsweise MTP gefolgt von einem kopierten Textrest. Kein zusätzlicher Forward nur für eine Entropieschätzung.

- Für jedes zulässige Schema schätzen wir `Y = 1 + Σ P(Knoten wird entlang des Zielweges erreicht)`. Für die lineare Kette sind dies kumulative Überlebenswahrscheinlichkeiten. Bei Stop, Tool-Ende und kleinem Restbudget abschneiden. Bei kombinierter Rejection-Methode deren eigene gemessenen Pfadwahrscheinlichkeiten verwenden.
- `C` enthält Vorschlag, Fixkosten je gewähltem Drafter, Verifikation inklusive Experten, Nachführung, Hostwartezeiten, Korrektur und anteilige Kosten eines Moduswechsels. Alle zulässigen Breiten vergleichen. Nachträgliche Auswahl aus einem bereits vollständig gerechneten DFlash-Block spart zunächst nur Verifikation. Ein zeitweise teurer zusätzlicher Schritt kann durch spätere Tokens lohnen. Eine rein lokale Verlängerungsregel allein kann das übersehen.
- Regler vorerst nach Quellenfamilie, realer Zellklasse, Breite, letzter Erfolgsserie, Entropieklasse, Abstand der ersten Kandidaten und Messwerten der letzten Runden gruppieren. Entropie vor Top-p verwenden, falls ohnehin vorhanden. Eine auf 32 IDs normierte Entropie ist eine eigene Größe mit fehlender Restmasse. Keine Zusammenlegung mit vollständiger Zielentropie.
- Kurze Ketten 1/2/3, zwei Kurzbaumformen, Kopien bis sieben und AR als Rückfall. Erst später auf 15/31 Vorschläge erweitern. T=4/5, 6/7, 8/9 und 16/17 sowie die echten KV-Raster um 65.536 und 131.072 getrennt prüfen. Für jede zugelassene Form Kosten inklusive Graph-Replay bestimmen. Ein starres 32er-Padding würde den Nutzen der Kürzung zerstören.
- Auswerten mit `ΣY/ΣC` und Unsicherheit pro Profil. Neue Modi in einer isolierten Kalibrierung zufällig und ausgeglichen zuweisen. Kein Vergleich nur der ohnehin leichtesten vom Regler gewählten Beispiele. Nur beobachtete Positionen aktualisieren, nie unversuchte Tiefen als Ablehnung zählen. Bei wenig Evidenz kurze eingelernte Referenz, Wechsel erst bei belastbarer Verbesserung einschließlich Wechselkosten. Eine einfache Fallback-Tabelle bleibt verfügbar.

**Möglicher Vorsprung gegenüber der Referenz.** Kurze MTP-Kette mit kostenarmer Fortsetzung, Wiederverwendung der sonst verworfenen Kandidaten und eine feste Viererform sparen einen Draft-Aufruf oder gewinnen eine alternative erste Position. Expertenbündelung und die gepackte Suche aus [E1/I1](NANO_BACKLOG63.md) können denselben Prüfschritt zusätzlich verkürzen. Die Einzeleffekte dürfen erst nach einer gemeinsamen Messung kombiniert bewertet werden.

## 7. Der gesonderte Prefill-Pfad

Weder breitere Verifikation noch längere Draft-Ketten verkürzen den kalten Ziel-Prefill. Eine echte Beschleunigung braucht schnellere dichte Produkte, Experten, GDP, Indexer und Medienverarbeitung. Neue Drafter dürfen ihn nicht unbemerkt verteuern.

| Ziel | Gesamtbudget für 134.073 | Nach bisherigen 18,08 s Bildphasen übrig | Nötige Rate für 127.056 andere Positionen | Allein lineare Arbeit bei 10,293 GOP/Position |
| ---: | ---: | ---: | ---: | ---: |
| 2.000 PP | 67,04 s | 48,96 s | 2.595/s | 26,7 TOP/s |
| 2.500 PP | 53,63 s | 35,55 s | 3.574/s | 36,8 TOP/s |
| 3.000 PP | 44,69 s | 26,61 s | 4.775/s | 49,1 TOP/s |

Gegenüber den bisherigen 135,24 s müssten für die Forschungsziele rund 81,61 bzw. 90,55 s entfallen. Bei Halbierung der Bildphasen auf 9,04 s sinkt die notwendige Restgeschwindigkeit auf ca. 2.850 bzw. 3.564/s. Im reinen Kalttexttest mit 131.072 Positionen gelten 52,43 bzw. 43,69 s. Nur tatsächlich frisch berechnete Positionen in die Raten aufnehmen. Warme Bild- oder Texttreffer separat.

**Reihenfolge.** P0 zuerst. GDP-Projektionen und geroutete Produkte machen im [Formmodell](NANO_HW63.md) zusammen etwa 72,5 % der linearen Rechenoperationen aus. Nach gemessenen Sekunden entscheiden. Auf RDNA 3.5 die [WMMA-Lane-Belegung](https://gpuopen.com/learn/wmma_on_rdna3/) und das tatsächlich kompilierte ISA für die heißen Q8_0- und MXFP4-Wege prüfen. Vektorarbeit pro Matrixinstruktion, wiederholte Konvertierung, Skalen, Registerdruck, LDS und Speicherzugriffe je echte Zeile erfassen. W1/W2 getrennt, Restkacheln und gemeinsame Eingabequantisierung vor einer generellen Erhöhung der Blockbreite. Den tatsächlichen Wechsel bei T=3.276/3.277 und die lange exakte Auswahl aus I2/I3 bewahren. P5 um Bildkodierung, Projektion, Synchronisation und Textstücke zwischen Bildern erweitern. Die 131k-Schwelle betrifft nur das Ende des kalten Bildprompts, danach aber jede weitere lange Ausgabe. Keine Kürzung, Reduzierung der Bildauflösung oder Ersetzung frischer Positionen durch Cache, um die Zielwerte zu erreichen.

### Wann auch das Prefill-Ziel scheitern kann

Ein idealer Faktor zwei auf allen anderen Positionen ergäbe bei 18,08 s Bildzeit und bisher rund 117,16 s für den Rest erst etwa **1.749 PP**. Die restlichen Phasen müssen bei gleichbleibenden Bildkosten um den Faktor **3,30** bzw. **4,40** schneller werden. Selbst bei halbierten Bildzeiten sind es noch rund 2,63 bzw. 3,29. Bei hypothetisch 72,5 % **Zeitanteil** für zwei optimierte Gruppen und dreifachem Durchsatz nur dort ergäbe sich nach Amdahl lediglich ein Gesamtfaktor von 1,94. Die genannten 72,5 % **Operationsanteil** liefern diesen Zeitanteil nicht. Für die Priorisierung die gemessene Zeit je Abschnitt einsetzen. Das macht 2.500–3.000 PP besonders im Bildfall zu einem Forschungsziel über mehrere Kernelgruppen hinweg.

## 8. Freigabemaßstab

Der praktische Sieg ist eine dauerhaft korrekte Aufgabe bei kleinerer Wandzeit. Abnahme nach [BENCHMARK_PROTOCOL](BENCHMARK_PROTOCOL.md) und Z1–Z3. Zuerst serielles Ziel und gespeicherter Test62-Nano-PP-Stand, danach einzelne Kandidaten und Weglassversuche. Mindestens drei alternierende Paare, bei überlappender Streuung mehr. Schwere Ausreißer gesondert untersuchen. Leistung pro Lastklasse mit Median, Spanne, frischen Positionen, tatsächlichen Pfaden, Speicher und Zeit bis zum bestätigten Ergebnis. Für eine 100-TG-Aussage müssen natürliche Sprache, Tool-Sitzungen und Serien getrennt genannt werden. Einzelne erfolgreiche JSON-Fenster sind kein allgemeiner 130k-Nachweis.

**Status.** Quellabgleich und [CPU-Versuche](NANO_LAB63.md) abgeschlossen. Kein Zugriff auf die Ziel-APU oder das reale TensorFold-Gewichtspaket in dieser Runde. Modellparität, Sampler- und Tool-Tests im echten Server, HIP-Benchmarks, Windows-Speicherverlauf, CI und Test63-Auslieferung sind offen.
