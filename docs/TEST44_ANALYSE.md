# Vor Test44 · Ursachen und nächste Versuche auf gfx1151

20. Dezember 2026 · [Aktuelle Roadmap](ROADMAP.md) · [Flash-Agentenlauf](TEST44_FLASH.md) · [Nano und Sparse Attention](TEST44_SPARSE.md) · [Test43](TEST43.md) · [Gerätedaten A01–A15](TEST42_RESULTS.md) · [Wiederholbare Prüfungen](../verification/analysis44/README.md)

**Empfehlung.** Die pauschale Grenze von 2.048 aus Test43 durch getrennte Entscheidungen für Speicher, Muse-Matrixprodukte und Nano-Residualverbindungen ersetzen. Explizite Batchvorgaben sollen erhalten bleiben. Die beste neue Vergleichsbasis ist [Rulith 0.10.0 vom 19. Dezember](https://github.com/rulith-dev/rulith-inference/releases/tag/v0.10.0). Beide Stände haben dieselbe llama.cpp-Basis und denselben Windows-ROCm-Versionspin. Die Test43-DLLs enthalten die neuen Rulith-Rechenwege noch nicht.

**Stand.** Diese Runde umfasst Archivprüfung, Quellvergleich und synthetische CPU-Versuche. Das Gerät stand für diese Arbeit nicht zur Verfügung. Test43 bleibt unverändert. Es gibt noch keine Test44-Engine und keine Test43-Messung mit den echten Modellen.

## Warum 2.048 gewählt wurde

[Die Begrenzung in Test43](TEST43_MEMORY.md) sollte die dreimal bei Nano beobachtete Fehlerkonstellation vermeiden und den für große Batches reservierten Speicher verringern. 2.048 war ein funktionierender Messpunkt. Er belegt weder eine Hardwaregrenze noch die optimale Breite. Diese Maßnahme überschreibt im betroffenen Profil auch explizite Vorgaben für beide Batchgrößen. Für Muse fehlte der Nachweis, dass dieser Eingriff nötig ist. Die bestehende Kontrolle `Q4R_MEMORY43=0` hebt nur die Batchbegrenzung auf. Sie behebt den Nano-Absturz nicht.

## Was die Messungen trennen

| Beobachtung | Befund | Konsequenz |
| --- | --- | --- |
| Muse, 8.806 frische Tokens | A01 mit 2.048 bei 410,40 Token/s, A02 mit 8.192 bei 396,19, A12 mit 4.096 bei 401,29 | Die Größe allein erklärt die Lücke nicht. In A02 konnte Muse große Blöcke verarbeiten. |
| Nano, 7.359 frische Tokens | A05 und A15 mit 2.048 bei 302,53 und 313,89 Token/s. A06–08 brechen bei eingestellten 8.192 ab. | Den Nano-Fehler gezielt im Graphen isolieren. MTP war zweimal aus. |
| Test42 A12 | 21,944 Sekunden Prefill. Das Zusammenstellen der DFlash-Merkmale nahm 53,562 ms in Anspruch. | Selbst vollständiges Einsparen dieser Hostarbeit entfernt nur 0,24 % der Zeit. Die 20,957 s in `fetch_us` schließen das Warten auf die GPU ein. |
| A12 und A15 | Die protokollierte Eingabevorbereitung des Zielgraphen summiert sich auf 102,097 bzw. 19,543 ms für die vier jeweiligen Prompt-Abschnitte. | Die Hostmasken sind ein klarer Kandidat für Speicherentlastung. Der Durchsatz hängt vor allem von der weiteren Verarbeitung ab. Gerätezugriffe auf die Maske sind hier nicht zeitlich isoliert. |

Der **erste** einzelne Serverdurchlauf über 2.048 Zeilen dauerte in A01 4,772 s (429,16 Token/s) und in A15 6,537 s (313,30 Token/s). Bereits dieser erste Abschnitt ist langsam. `Q4R_SERVER_WINDOW` umfasst Serverarbeit und kann wegen asynchroner Übergaben andere Grenzen als die Zeit bis zum ersten Token haben. Ein längerer Gesamtprompt allein erklärt die Abweichung von Ruliths kurzen Benchmarks nicht. Modellhash, Leistungsprofil, Sampling, Cache, Hintergrundlast und Antwortinhalt sind zwischen den Systemen nicht abgeglichen.

## 1. RAM und SSD

### Der größte bekannte Reservierungsposten

Die [Scheduler-Dokumentation](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/docs/development/backend-scheduler.md#graph-input-ring-buffer) erklärt den zweiten Satz Eingaben. Die GPU kann direkt aus dem vom Host beschriebenen Speicher lesen. Damit die CPU den nächsten Auftrag vorbereitet, ohne noch gelesene Daten zu überschreiben, hält der [Scheduler](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-backend.cpp#L2123-L2149) standardmäßig zwei Speicherplätze vor. Die Protokolle bestätigen `sched copies = 2`. Das ist unabhängig von der Anzahl der Studio-Slots.

Test43 plant in `llama_context::sched_reserve` mit vollem KV-Zustand und bis zu `min(n_ctx, n_ubatch)` Abfragen. [Der Maskenaufbau](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/llama-graph.cpp#L32-L50) verwendet bei Flash Attention F16. Muse verwendet eine globale Maske und eine zweite für lokale Aufmerksamkeit. Der [lokale Cache](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/llama-kv-cache-iswa.cpp#L73-L80) fasst hier 2.048 plus die physische Batchgröße. Nano verwendet im Hauptpfad eine globale Maske. Rechenansatz für den reservierten Platz bei 262.144 Kontextplätzen und einem Slot ist `2 Ringplätze × 2 Byte × physische Zeilen × Summe der Maskenbreiten`.

| Ziel | Physische Zeilen | Host-Rechenpuffer laut Log | Masken rechnerisch | Anteil | Positionsdaten im Entwurf |
| --- | ---: | ---: | ---: | ---: | ---: |
| Muse A01 | 2.048 | 2.375,71 MiB | 2.080 MiB | 87,55 % | 2,06 MiB |
| Muse A12 | 4.096 | 4.784,42 MiB | 4.192 MiB | 87,62 % | 2,11 MiB |
| Muse A02 | 8.192 | 9.396,84 MiB | 8.512 MiB | 90,58 % | 2,20 MiB |
| Nano A15 | 2.048 | 2.227,13 MiB | 2.048 MiB | 91,96 % | 2,02 MiB |
| Nano A06–08 | 8.192 | 8.604,52 MiB | 8.192 MiB | 95,21 % | 2,06 MiB |

Die letzte Spalte zählt zwei gepufferte Sätze von 32-Bit-Positionen für Schlüssel und Abfragen je Maske. Sie beschreibt ausschließlich die Nutzdaten dieser Alternative. Die Rechnung ist keine Messung des Arbeitssatzes oder der eingesparten RAM-Menge. Im laufenden Graphen kann die tatsächlich sichtbare Cachebreite viel kleiner sein. Speicher für Gewichte, Ausgaben, Merkmale, Cache und Checkpoints ist gesondert zu betrachten.

### Konkreter Ersatz

Ein Vektor pro Cache speichert die tatsächliche Position jeder sichtbaren Zelle, mit −1 für leer oder fremd. Ein zweiter Vektor speichert die Abfragepositionen. Für kausalen Text ist ein Schlüssel genau dann sichtbar, wenn seine Position nicht negativ und höchstens die Abfrageposition ist. Im lokalen Standardfenster muss die Differenz zusätzlich kleiner als 2.048 sein. Die physische Zellnummer als Position zu verwenden wäre nach Wiederverwendung oder Umlauf falsch.

**CPU-Versuch bestanden.** [Der Versuch](../verification/analysis44/compare.py) kompiliert die echte Test43-Maskenschleife und Fensterfunktion mit vereinfachten Eingabeobjekten. [Die unabhängige Positionsregel](../verification/analysis44/compare.cpp) stimmte in 611 Fällen bei 496.024.336 Vergleichen auf die beiden F16-Muster für Null und negative Unendlichkeit überein. Enthalten sind unter anderem 588, 2.048, 4.096, 7.359 und 8.192 Zeilen, ein Fall mit voller Kontextbreite und 17 Abfragen, Lücken, fremde Zellen, versetzte Ansichten und Fenstergrenzen. Es wurden weder Attention-Ausgaben noch GPU-Synchronisation geprüft.

**Umsetzungsvorschlag.** Die Positionen als reguläre gepufferte Graph-Eingaben führen. Im ersten Versuch nur den globalen Muse-Textpfad ersetzen. Die lokale Maske kann als kleine Referenz bleiben. Im HIP-Kernel ganze Kacheln nur bei nachweislich einheitlicher Sichtbarkeit überspringen, an den Rändern exakt maskieren. Danach lokale Aufmerksamkeit und Nano getrennt angehen. Bei Nano müssen auch Indexer, Top-k-Auswahl und der Gather-Pfad die Sichtbarkeit behandeln. Ein endgültiger Filter nach einer fehlerhaften Auswahl kann einen verdrängten gültigen Treffer nicht zurückholen. Die dichte Rückfallvariante darf bei der Reservierung nicht weiterhin den vollen Puffer erzwingen. Dafür getrennte, bedarfsgerecht angelegte Graphen vorsehen. Bei mehreren Sequenzen, Bildpositionen, ALiBi, anderen Fensterregeln oder ungeeigneten Backends bleibt der bisherige Pfad. Synchronisation und die Erneuerung der Graph-IDs erhalten. `GGML_SCHED_UMA_RING=1` ohne Warten kann stille Fehler durch Überschreiben produzieren.

### Weitere Speicherquellen

- Die fünf Muse-Taps benötigen zusätzlich 130 KiB je logischer Zeile, bei 4.096 also 520 MiB. Der Drafter leiht sich die Zeiger bis zur Verarbeitung aller Teilbatches. Begrenztes Streaming braucht Besitzübergabe und einen Freigabepunkt nach dem letzten Leser, einschließlich Abbruch und Wiederaufnahme. Eine doppelte Pufferung über zweimal 2.048 Zeilen kostet genauso viel wie einmal 4.096.
- Test43s 768 MiB für Checkpoints sind ein weicher Zielwert im Slot. Der Prompt-Cache kann die Zustände nochmals halten. Beim Speichern können ein Schreibauftrag und ein wartender Auftrag gleichzeitig Speicher beanspruchen. Für eine nächste Messung eindeutige Nutzdaten, Kopien und offene Schreibbytes getrennt erfassen. Unveränderliche gemeinsame Puffer erst nach dem letzten Leser freigeben.
- AMD führt [gfx1151 mit dynamischem und reserviertem Speicher](https://rocm.docs.amd.com/en/latest/reference/gpu-specs.html). [HIP-Hostspeicher](https://rocm.docs.amd.com/projects/HIP/en/latest/reference/hip_runtime_api/modules/memory_management.html) kann der GPU direkt zugänglich sein. Ein in die GPU-Zuteilung passendes Modell schließt zusätzliche Hostpuffer nicht aus. Ein kumulierter Prozess-I/O-Zähler beweist keine SSD-Auslagerung. Für die Zuordnung [WPR und WPA](https://learn.microsoft.com/en-us/windows-hardware/test/wpt/list-of-wpa-graphs) verwenden und im Zeitfenster des Prefills harte Seitenfehler, Auslagerungsdatei, Gewichte, Kernelbibliotheken und gespeicherte Sitzungen unterscheiden.

## 2. Muse zuerst

### Die große Rechenarbeit

[Ruliths Muse-Änderung](https://github.com/rulith-dev/llama.cpp/commit/b4d394af562473a288824be1b3c0113eac6f197d) betrifft gerade die Matrizen, die den Großteil der Arbeit ausmachen. Von modellierten 52,42 Milliarden Operationen pro Token bei 8.806 Tokens entfallen 41,47 Milliarden auf die drei FFN-Produkte Gate, Up und Down. Ein gemeinsames Packen für Gate und Up spart Arbeit am Eingang. Beide Gewichtsmatrizen werden weiterhin vollständig verarbeitet.

[Der Modellgraph](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/src/llama-model.cpp#L3760-L3783) markiert bei Muse mit 52 Schichten und 6.656 Einbettungsdimensionen geeignete Q4_K-Produkte standardmäßig ab 512 bis 2.048 Zeilen. Der [HIP-Dispatcher](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/ggml-cuda.cu#L2418-L2479) wählt für die großen FFN-Projektionen, Q und Attention-Gate einen BLAS-Pfad mit vorübergehender Erweiterung auf FP16. Schmale Projektionen haben eigene Ausnahmen. Explizites `GLIM_BLAS=1` senkt die Untergrenze im Upstream auf 256. `GLIM_BLAS=0` stellt dort den Vergleichspfad her. Diese Schalter kommen erst mit der neuen Implementierung. Die Gewichtsdatei kann im bisherigen Format bleiben. Die Rechenpräzision ändert sich, daher sind Logit- und Qualitätsprüfungen notwendig.

| Messung des Rulith-Projekts auf Strix Halo | Bisher | 0.10.0 | Relative Änderung |
| --- | ---: | ---: | ---: |
| 2.048 Tokens, ruhige Maschine | 463 | 597 Token/s | +28,9 % |
| 2.048 Tokens, Hintergrundlast | 441 | 560 Token/s | +27,0 % |
| 120K Kontext | 338 | 407 Token/s | +20,4 % |

Die Angaben stammen von [Rulith](https://github.com/rulith-dev/rulith-inference/releases/tag/v0.10.0). Das Projekt berichtet zusätzlich über Tests mit realen Aktivierungen gegen F32, Textwahrscheinlichkeit und langen Fragen. Die Werte sind keine Vorhersage für unseren 8.806-Token-Prompt. Lokale Läufe müssen kalten Start und warme Kernel getrennt erfassen. Der in Test43 enthaltene [MMB-Code](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmb.cu#L1795-L1803) weist auf mögliche Verzögerungen beim erstmaligen Laden einzelner BLAS-Kernel hin.

### Breite und Speicher getrennt entscheiden

1. **Die Vorgabe für den logischen Batch beibehalten.** Im neuen [Rulith-Server](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/tools/server/server.cpp#L161-L178) wird bei diesem Muse-Modell der physische Standard von 512 nur ohne explizite Microbatch-Vorgabe auf das Minimum aus logischer Batchgröße und 2.048 angehoben, falls der logische Batch größer als 512 ist. Die in Test43 gesetzte globale Doppelgrenze war zu weitreichend. Unser erster Versuch soll die physische Vorgabe ebenfalls erhalten und nur die betroffenen Matrixprodukte intern aufteilen.
2. **Nur die Ausgabezeilen des betreffenden Produkts kacheln.** Für eine Eingabe aus 4.096 oder 8.192 Tokens die unabhängige Tokenachse des Matrixprodukts in zwei oder vier Stücke zu 2.048 teilen. Die Reduktionsachse bleibt vollständig. Beim ersten Durchlauf das Gewicht möglichst nur einmal pro Matrix erweitern und für alle Teilprodukte im selben Stream halten. Restbreiten separat auswählen. Für A12 decken vier solche Stücke und ein 588er-Rest potenziell 8.780 von 8.806 Zeilen ab. Das ist Formabdeckung vor der Auswahl der einzelnen Knoten. Die letzten 26 Zeilen, die Beschneidung der letzten Schicht und kleine Prüfbreiten bleiben gesondert. K/V-Positionen, Attention, Checkpoints sowie Antwortbudget bleiben beim ursprünglichen Auftrag.
3. **Eine Route pro Knoten.** Der frühe Test40/42-Paarpfad darf die markierten breiten Produkte nicht abfangen. Der breite BLAS-Pfad konkurriert mit dem Panel-Versuch. Beide einzeln gegen dieselbe Kontrolle messen. Das neue [Fenster für lokale Attention](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/fattn-common.cuh#L1152-L1165) bestimmt Grenzen aus der vorhandenen dichten Maske. Es kann Arbeit einsparen, benötigt aber weiterhin diese Maske. Die spätere kompakte Variante braucht einen eigenen Nachweis derselben Grenzen.
4. **Keine dauerhafte zweite FFN-Kopie als Standard.** [Der optionale residente Weg](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/ggml-cuda.cu#L2282-L2359) hält erweiterte Gewichte vor. Bei voller Abdeckung würde das zusätzlich 38,62 GiB für 52 × 3 × 6.656 × 19.968 FP16-Werte belegen. Laut Upstream lag der Zusatzgewinn bei wenigen Prozent. Bei unserem Speicherziel ist zuerst der temporäre Weg sinnvoll.

### Hardwaregrenze und Decode

AMD nennt für eine [8060S-Konfiguration](https://www.amd.com/de/products/processors/desktops/ryzen/ryzen-ai-halo/ryzen-ai-max-plus-395.html) 40 CUs, 256 GB/s und bis zu 60 TFLOPS FP16. Im [Matrixrechner von AMD](https://github.com/ROCm/amd_matrix_instruction_calculator/blob/94b1f16bf3a2c7089f0f3ec0b3eb303396a18776/matrix_calculator.py#L2301-L2434) haben die betrachteten RDNA3-WMMA-Operationen mit FP16 und I8 je 32 Takte, I4 × I4 hat 16. [GPUOpen erklärt das Layout der Operanden](https://gpuopen.com/learn/wmma_on_rdna3/). Ein INT4-Gewichtsformat allein liefert keine I4-Aktivierungen. Eine exakte Zerlegung von I8 in zwei Vier-Bit-Anteile benötigt zwei Produkte. Ein anderes GGUF ist für die beiden neuen Wege keine Voraussetzung.

Das [Rechenmodell](TEST41_ARCHITEKTUR.md) setzt für 1.000 Token/s bei diesem Prompt bereits rund 52,4 TOPS an, etwa 88 % des idealisierten 59,392-TOPS-Beispiels. Damit bliebe wenig Zeit für Umwandlungen, Speicherzugriffe und den Drafter. **Zuerst die extern gezeigten 560–597 Token/s bei 2.048 reproduzieren** und den langen echten Auftrag zusätzlich messen. Für 1.000 und darüber bei kaltem Muse-Prefill braucht es voraussichtlich weniger Rechenarbeit. Als gesondertes Qualitätsprojekt bleiben selektive W4A4-Aktivierungen mit Ausreißerbehandlung oder eine inhaltlich geprüfte Promptreduktion. Eine Wiederaufnahme mit erhaltenem Präfix spart Rechenarbeit, gehört aber in eine eigene Messreihe.

Für die Ausgabe nennt Rulith 13,5 Token/s ohne Draft und mit Draft je nach Inhalt 36 bei Code, 45 bei Prosa und 80 bei einem Tool-Aufruf. Die neue breite Prefill-Rechnung erklärt diese Unterschiede nicht. A12 brachte 2.944 zeitlich gezählte Tokens in 1.294 Runden, also 2,275 pro Runde bei 96,08 ms. Für 40 Token/s wären 3,84 Tokens je gleich teurer Runde oder höchstens 56,88 ms bei gleichem Ertrag nötig. Mit drei Modellvorschlägen plus Anker läge 3,84 fast am Maximum. Daher die Laufzeit je Runde und die Zahl übernommener Tokens gemeinsam verfolgen.

**Nächster Versuch.** Auto bis drei als Kontrolle behalten. Nur nach mehreren bestätigten guten Runden eine längere DFlash-Prüfung mit Rückfall gegen die bisherige Breite vergleichen. Die vierte bis siebte Wörterbuchposition separat zählen. Für freie Antworten die Zeit der Zielprüfung, Drafter, Zustandsfortführung und tatsächlich angenommenen Tokens je Breite gegenüberstellen. Die [Test43-Pause](TEST43_PAUSE.md) spart den Vorschlagslauf, führt den Draft-Zustand weiter und braucht den Vergleich ganz ohne Drafter. Das sinnvollste Kriterium ist die gesamte Zeit pro ausgegebenem Token bei vergleichbarer Qualität.

## 3. Nano parallel

### Den Absturz eingrenzen

A06 bis A08 zeigen bei 8.192 eingestellten Zeilen und 7.359 Prompt-Tokens denselben Abbruch. A07 und A08 melden vor dem Fehler zudem `Q4R_CROP35 active=1 rows=7359 kept=1 family=nano`. Das belegt beim Graphaufbau eine tatsächliche Breite von 7.359. Die Beschneidung erfolgt erst in der letzten Schicht. Die ersten Schichten sehen die volle Breite. Die Zeile sagt nichts über die bereits abgeschlossenen GPU-Operationen.

[Der bisherige Aufbau](../research/test33/nemochonk.cpp) verarbeitet drei Residualströme als flache Matrix. Für eine Zeilenanzahl T entstehen die folgenden Kandidaten für `(m,n,k)` bei transponiertem A und normalem B.

| Operation | Form | Spalten bei T = 2.048 | Spalten bei T = 7.359 |
| --- | --- | ---: | ---: |
| Gewichtetes Lesen | (1, 3.072 × T, 3) | 6.291.456 | 22.606.848 |
| Mischen der drei Kanäle | (3, 3.072 × T, 3) | 6.291.456 | 22.606.848 |
| Einspeisen des Updates | (3, 3.072 × T, 1) | 6.291.456 | 22.606.848 |

Die [Konvertierung](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/conversion/nemochonk.py#L152-L170) berechnet die Gewichte in FP32 und hält die Mischmatrix explizit in FP32. Bei F32 und regulärem Layout verfehlen K = 1 und 3 mehrere optimierte Wege. [MMVF](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmvf.cu#L834-L848) verwirft ungerade K, auch beim transponierten Vektor. [MMF](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmf.cu#L133-L154) und [MMB](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmb.cu#L1784-L1796) verlangen passende Vielfache, der schmale F32-Kernel K teilbar durch vier. Damit passt die Spur zu SGEMM. Die Gewichte des Nutzers wurden nicht für jede einzelne Matrix auf Typ und Layout geprüft.

[Die Katalogprüfung](../verification/analysis44/archive.py) zeigt identische HIP- und rocBLAS-Laufzeitdateien sowie identische FP32-TN-Kataloge in den Test40- und Test43-Paketen. Der gerätespezifische Katalog enthält eine 32 × 32-Kachel und der Ausweichkatalog vier 128 × 64-Kandidaten. Daraus folgt weder die tatsächlich gewählte Lösung noch eine bestimmte maximal zulässige Zeilenzahl. Die Bibliotheksdateien allein belegen keinen Dispatch. [HIP-Fehler 9](https://rocm.docs.amd.com/projects/HIP/en/latest/reference/error_codes.html#hiperrorinvalidconfiguration) bezeichnet eine ungültige Konfiguration. Der auslösende Kernel bleibt unbewiesen.

### Warum der neue Weg aussichtsreich ist

[Die erste Rulith-Änderung](https://github.com/rulith-dev/llama.cpp/commit/6d5bc3cf45ad68688f97a47b7bb13a7ea225edeb) setzt auf die Form 3.072 × 3 × T mit gewichteten Lese- und Schreiboperationen. [Der neue HIP-Code](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/dsv4-hc.cu#L320-L388) verwendet beim passenden großen Schreibvorgang ein Raster von 12 × T mit 256 Threads pro Gruppe. Die drei Residualwerte werden gemeinsam gelesen. [Auch die Normierung lässt sich verbinden](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/ggml-cuda.cu#L7057-L7085). Damit lässt sich die riskante Matrixform entfernen, ohne den ganzen Prompt kleiner zu machen.

Der [CPU-Vergleich](../verification/analysis44/residual.cpp) modelliert Lesen, Mischen und Schreiben unabhängig. Für diagonale und für voll besetzte Matrizen stimmten bei gleicher Reihenfolge jeweils 201.913.344 Ausgabekomponenten überein. Wenn zuerst der Update-Term berechnet wird und die Residualterme danach per FMA hinzukommen, weichen etwa 25,6 % bzw. 46,8 % der Ergebnisse um kleine Beträge ab. Die größte absolute Differenz war 2,38 × 10⁻⁷ bei diesen beschränkten synthetischen Eingaben. Das ist ein Rundungsbeispiel. Die tatsächliche rocBLAS-Reihenfolge und die Wirkung über alle Schichten sind offen. Alte und neue Anordnung müssen beim Beschneiden exakt dieselben Token aus allen drei Strömen und dem zusätzlichen Experteneingang behalten.

[Ruliths zweite Nano-Änderung](https://github.com/rulith-dev/llama.cpp/commit/e8eeddc5b4a2e6b818de507dff57c6f5bf88966b) umfasst auch MXFP4-Experten, gepackte QKV-Projektionen, Faltung und rekurrente DeltaProduct-Schritte. Der Quellstand vor diesem Commit enthält bereits die neue Anordnung. Rulith nennt im Commit **754 → 1.432 Token/s**. Die Meldung isoliert den Effekt der Anordnung nicht und liefert keinen direkten Vergleich zu unseren 314 Token/s. Entsprechend nach dem isolierten Test zuerst die Expertenvarianten und die rekurrenten Pfade einzeln prüfen. Die [Release-Messung](https://github.com/rulith-dev/rulith-inference/releases/tag/v0.10.0) nennt 1.412–1.432 Token/s für 2.048 sowie 33 → 49 Token/s mit MTP. Das ist die stärkste externe Evidenz für einen Prefill oberhalb von 1.000 auf dieser Hardwarefamilie.

### Entscheidender Gegenversuch

1. Im Diagnosebau pro Matrixprodukt nur Knotennummer, Typ, Form, Strides, Stream und vorgesehenen Pfad protokollieren. [rocBLAS](https://rocm.docs.amd.com/projects/rocBLAS/en/latest/how-to/logging-in-rocblas.html) unterstützt Bench-Logging mit `ROCBLAS_LAYER=2` sowie zusätzliche Backend-Informationen. [HIP](https://rocm.docs.amd.com/projects/HIP/en/latest/how-to/debugging.html) unterstützt `AMD_SERIALIZE_KERNEL=3`. Die entsprechenden Schalternamen sind in den ausgelieferten Bibliotheken vorhanden. Diagnoseläufe getrennt von Geschwindigkeitsmessungen halten.
2. Dieselben 7.359 Eingabetokens ohne MTP bei 2.048, 4.096 und 8.192 prüfen. Vor Konvertierung, unmittelbar vor BLAS und nach dem Aufruf Fehlerstatus und Synchronisation auf dem betroffenen Stream erfassen. Bei einem Fehler vor BLAS die vorhergehenden Operationen eingrenzen. Sonst die protokollierte Form inklusive führender Dimensionen isoliert reproduzieren. [nemo-ceiling](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/tools/nemo-ceiling.cpp#L392-L414) enthält andere Matrixformen und braucht diesen zusätzlichen Fall.
3. Nur die Residualvariante wechseln. Die Upstream-Kontrollen sind `NEMO_STREAMS_GEMM=1`, `NEMO_HC_UNFUSED=1` und der neue Standard. Erst bei gleichem Restpfad, reproduzierbarem altem Fehler und erfolgreicher Gegenprobe lässt sich ein belastbarer Zusammenhang herstellen. Bei weiterem Fehler die konkrete Operation untersuchen und ausschließlich diese aufteilen.
4. Danach MTP mit 1–3 Vorschlägen, die separaten Kopien bis fünf, Wiederherstellung des rekurrenten Zustands, Kontextfortsetzung, Abbruch, Cache-Wiederverwendung, Top-k-Auswahl und die Logits des Zielmodells prüfen. Die Freigabe großer Batches bleibt ein Geräteergebnis.

## 4. Integration ohne Verlust der bisherigen Arbeit

Die [Test43-Basis](../source-lock.json) nutzt Rulith 0.9.0. Das [Manifest von 0.10.0](https://github.com/rulith-dev/rulith-inference/blob/6e7df9112413385732abebf101c7328094e6166d/bootstrap/UPSTREAM.json) zeigt denselben llama.cpp-Vorfahren `19ab5a5e`. Das [Buildrezept](https://github.com/rulith-dev/rulith-inference/blob/6e7df9112413385732abebf101c7328094e6166d/bootstrap/bootstrap.py) verwendet denselben ROCm-Pin `10.2.0a20260925`. [Der Fork-Vergleich](https://github.com/rulith-dev/llama.cpp/compare/a789d30647934854d4c35743a88fe3278cea4937...e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944) umfasst 15 Commits und 76 geänderte Dateien.

**Lokaler Probelauf mit Git 2.56.1.** 29 der 91 Test43-Quelldateien liegen in dieser Menge. Der [Drei-Wege-Vergleich](../verification/analysis44/integration.py) ergab nach Hashprüfung und Angleichung der Zeilenenden 15 textuell konfliktfreie Dateien, 13 Dateien mit 33 Konfliktstellen sowie die beidseits neu angelegte `src/models/nemochonk.cpp`. Betroffen sind unter anderem Graphaufbau, Spekulation, Server, MMQ und GDP. Ein konfliktfreier Textvergleich prüft keine Laufzeitsemantik.

**Empfohlene Reihenfolge für die Entwicklung**

1. 0.10.0 als unveränderte Referenz mit denselben Gewichten, SDK und Studio-Bedingungen prüfen. Den bestehenden Test43-Zweig als zweiten Vergleich erhalten. Für Änderungen in GGML ist ein neuer HIP-Bau erforderlich.
2. Muse-BLAS und lokale Attention separat gegen den bisherigen MMQ-Pfad messen. Den gezielten Nano-Gegenversuch parallel vorbereiten. Eigene Profilwahl, Eingabeprüfung, DFlash-2, MTP-Rollback, direkte Gewichtsladung und Wörterbuch beibehalten. Die neuen HIP-Wege dürfen nicht gleichzeitig mit konkurrierenden eigenen Varianten dieselbe Operation übernehmen.
3. Kompakte globale Masken zunächst für Muse hinter einem Schalter erproben. Bei Nano die Abhängigkeiten des Indexers zuerst schließen. Pro Variantenpaar Reservierung nach dem Laden, maximale Prozessbelegung, GPU-Belegung, harte Seitenfehler, Dateizugriffe, Prefill und Decode prüfen. Den vollständigen Kontext von 262.144 beibehalten.
4. Für den Leistungsvergleich je Variante mindestens drei Durchläufe in wechselnder Reihenfolge. Gleiche Tokenfolge, einmal 2.048 und einmal der jeweilige Originalprompt. Erst kalte Eingaben, dann Präfix und Änderungen. Zuerst Greedy ohne Draft zum Abgleich, dann Auto bis drei, freie Texte und Wiederholungen getrennt. Flash Next bleibt Q8_0-Kontrolle einschließlich Bildgrenzen und langer Kopien. [Protokoll](BENCHMARK_PROTOCOL.md).

**Status** · Quellabgleich, Archivkontrolle, die beiden synthetischen Vergleiche und 42 bisherige Auswertungstests bestanden. Windows-Bau eines kombinierten Kandidaten, GPU-Dispatch, reale Parität und Geschwindigkeitsgewinn sind offen. Die vorgeschlagenen Änderungen sind in Test43 nicht aktiv.
