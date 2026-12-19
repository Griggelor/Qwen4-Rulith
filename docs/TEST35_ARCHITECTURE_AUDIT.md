# Test35 · Wo Rulith Zeit verliert und wie wir es nachweisen

19. Dezember 2026 · [Paket und Prüfsummen](TEST35.md) · [Testanleitung](TEST35_STUDIO.md) · [Versuchsregister](TEST35_CANDIDATES.md) · [Vergleich der Engines](HIP_ENGINE_REVIEW.md)

**Nach den [ersten Gerätetests](TEST35_RESULTS.md) gilt der [Test36-Plan](TEST36_PLAN.md).** Bei Muse blockiert der Tokenizer bereits das Zielmodell. Bei Nano trennen wir zuerst den Einfluss der Wiederverwendung von Tokenfolgen, der MTP-Tiefe und der physischen Batchgröße. Die folgenden Architekturversuche bleiben für das anschließende Profiling relevant. Das Test35-ZIP bleibt unverändert.

Untersucht wurden der [Test35-Build](https://github.com/Griggelor/Qwen4-Rulith/commit/456b36115764ab6e5eb2b3d5f440772d4a496752), die [gestuften Änderungen](../research/test35/engine.patch) und die [festgelegte Engine](../source-lock.json). Funktionsnamen beziehen sich auf den zusammengesetzten Quellstand. Links in den externen Repositories zeigen auf festgelegte Revisionen. Grundlage der Zahlen sind frühere Test34-Logs, Quellcode und ausdrücklich gekennzeichnete Rechenbeispiele. Neue Gerätewerte für Test35 stehen aus.

## 1. Das Zeitbudget entscheidet

[Nano mit 25.274 frischen Tokens](TEST34_AUTO_ANALYSIS.md) brauchte 86,404 s für den Prompt und 88,616 s für die Ausgabe von 2.449 zeitlich erfassten Tokens. Der Prompt beanspruchte knapp die Hälfte dieser 175,021 s. Für 500 tok/s dürfte er nur 50,548 s benötigen. Wir müssen also **35,856 s** einsparen.

| Rechenfrage | Ergebnis für diesen Prompt |
| --- | --- |
| Wie groß muss eine vollständig entfallende Arbeit mindestens sein? | 41,50 % der gesamten Prefill-Zeit |
| Wie viel Zeit müsste ein einzelner verdoppelter Rechenschritt vorher beanspruchen? | 83,00 % |
| Was kann die frühere Auswahl der Ausgabezeilen in Test35 erreichen? | 12 volle Batches mit je 2.048 Zeilen und null Ausgaben sind ausgeschlossen. Vom letzten Batch mit 698 Zeilen und einer Ausgabe bleiben höchstens 697 vermeidbare Zeilen im letzten Block. Das sind 0,069 % von 25.274 × 40 Blockzeilen. |

Die letzte Zahl beschreibt die Reichweite der Änderung. Rechenzeit pro Block, Expertentyp und Batch unterscheiden sich. Die Layer-Kürzung kann allein keinen großen Geschwindigkeitsgewinn plausibel erklären. Das alte Log meldet außerdem `FORK_GDN_WY tokens=6144 snapshots=1 keep=0`. Damit ist mindestens ein Aufruf des optimierten WY-Kernels bei 2.048 × 3 Zustandsupdates belegt. Ein weiteres Einschalten dieses Pfads wäre kein sinnvoller erster Versuch.

Auch die Ausgabelänge entscheidet. Beispielhaft spart Muse bei 8.192 frischen Tokens mit 500 statt 380 tok/s rund 5,17 s. Ein Anstieg von 30 auf 40 tok/s spart bei 256 zeitlich erfassten Ausgabetokens 2,13 s. Erst bei etwa 621 Ausgabetokens wäre der zweite Hebel gleich groß. Die ursprünglichen 380 und 30 tok/s stammen aus einer Vulkan-Beobachtung ohne abgeglichenes Messprotokoll. Das Beispiel ist keine Prognose für HIP.

## 2. Nano · Wie viel Arbeit erreicht überhaupt eine Matrix?

### N5 · GPU-Arbeitsgruppen für tatsächlich belegte Experten planen

**Quellbefund mit hoher Priorität.** Das vorhandene [Auswahlkriterium für kompakte Arbeitspakete](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq.cuh#L1497) akzeptiert IQ4_NL, IQ3_S oder IQ4_XS und die Formen 2.560 × 640 beziehungsweise umgekehrt. Bei Nano liegen MXFP4 und 768 × 4.096 beziehungsweise 4.096 × 768 vor. Beide Kriterien scheitern. Auch der [alternative MMB-Pfad](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmb.cu#L1835) listet MXFP4 hier nicht. Diese Feststellung gilt für den geprüften Quellstand. Test35 verwendet die zuvor gebauten GGML-Bibliotheken. Ein Gerätetrace muss die Entscheidung der tatsächlichen DLL belegen.

Der [reguläre Pfad](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq.cu#L192) berücksichtigt bereits die mittlere Belegung bei der Wahl der Kachelbreite. Er sortiert Zuordnungen und kann die Aktivierung vor dem Verteilen einmal quantisieren. Im [rechteckigen Raster](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq.cuh#L1553) richtet sich die Zahl möglicher Kacheln pro Experte jedoch weiterhin nach der vollen Zeilenzahl. Die [Abbruchprüfung](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq.cuh#L1036) beendet überzählige Gruppen vor der Matrixarbeit. Genau hier lässt sich der Aufwand isolieren.

Ein voller Batch verteilt 2.048 × 10 = 20.480 Zuordnungen auf 512 Experten, im Mittel 40. Für Kachelbreite J und Expertenbelegung nᵢ gilt pro Ausgabekachel

- Rechteckiges Raster = 512 × aufrunden(2.048 / J)
- Belegte Kacheln = Summe über aufrunden(nᵢ / J)
- Obere Schranke für belegte Kacheln = abrunden((20.480 + 512 × (J − 1)) / J)

| J | Mögliche Gruppen | Belegte Gruppen | Mindestens vorzeitig beendet |
| ---: | ---: | ---: | ---: |
| 32 | 32.768 | 640–1.136 | 96,53 % |
| 48 | 22.016 | 427–928 | 95,78 % |
| 64 | 16.384 | 320–824 | 94,97 % |

Die Schranke gilt auch bei stark ungleichmäßiger Verteilung. J=48 ist die erste [reguläre gfx1151-Konfiguration](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq-config-rdna3-5.cuh#L269) mit Platz für 40 Zeilen, sofern Speicherlimit und tatsächlicher Aufruf passen. Bedingung ist jeweils der nicht aufgeteilte rechteckige MMQ-Pfad ohne Stream-K. **Die Prozentzahlen zählen früh endende Arbeitsgruppen. Sie sagen nichts über den Anteil der verlorenen Zeit.** Tausende sehr billige Abbrüche können neben wenigen teuren Matrixprodukten beinahe verschwinden.

**Entscheidungstest**

1. Je Projektion tatsächlichen Typ, K/M, J, Stream-K, Raster, Zeilenhistogramm, Kurzabbrüche und GPU-Zeit erfassen. Nur Summen exportieren. Die alten 56 MoE-Knoten pro vollem Graphen belegen die Form des Graphen.
2. Dieselben Routingdaten bei 512, 1.024 und 2.048 Zeilen mit gleicher Kachelbreite und Mathematik wiedergeben. Als Gegenprobe nur belegte Kacheln aus [vorhandenen Expertengrenzen](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq.cuh#L1262) ausgeben. Deskriptoraufbau und Streukosten mitmessen. MXFP4-Lader, Scale-Dekodierung, Puffergrenzen und leere Experten separat prüfen. Die bestehende Freigabeliste nicht pauschal erweitern.
3. Ausgabe vor und nach Rücksortierung, Top-10-IDs, erste abweichende Logits, Speicher und Gesamtzeit prüfen. Bei anderer Dispatch-Route, höherer Gesamtzeit oder unklarer Abweichung abbrechen. Gewinnt die Variante, danach Up- und Down-Projektion auf Wiederverwendung desselben Expertenplans prüfen. Die inverse Zeilenabbildung kann je Projektion verschieden sein.

### N6 · Zustandsupdate auf drei Teilschritte zuschneiden

[build_gdp](../research/test33/nemochonk.cpp) erzeugt für 24 Köpfe je 128 Schlüssel- und 64 Wertkomponenten. Das Quadrat im allgemeinen Kernel verdoppelt die Wertbreite. Nur der dritte Teilschritt liefert einen gelesenen Output. Der erste enthält den Zerfall. Die drei Updates bleiben voneinander abhängig. Bei 32 rekurrenten Schichten belegt eine reine FP32-Zustandsebene rechnerisch 48 MiB, rechteckig 24 MiB. Snapshots und Faltungshistorie kommen hinzu.

Ein genauerer Befund betrifft den [Fusionsmatcher für Faltung und Q/K-Normierung](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/gdn-conv.cu#L325). Er erwartet für beide Views die Form 128 × Köpfe × T × 1. Nano liefert 128 × 24 × 1 × T und 128 × 24 × 3 × T. Die direkte Form erfüllt diese Prüfung im Prefill nicht. Das lässt die [WY-Ausführung](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/gated_delta_net.cu#L666) unberührt.

Zuerst Faltung, Normierung, Padding, WY und Ausgabe getrennt messen. Bei hohen Kosten des Vor- und Nachlaufs eine spezialisierte Vorbereitung für die drei Updates testen. Erst bei dominanter Zustandszeit eine 128 × 64-Variante mit korrekten Rücksetzpunkten entwickeln. Vergleiche nach jedem Teilschritt und nach erzwungener Ablehnung jeder Position. Die WY-Variante nutzt teilweise F16. Abweichungen zur FP32-Referenz und zur ausgelieferten Variante getrennt erfassen.

### N7 · Drei Residualströme gemeinsam lesen und schreiben

Im [Nano-Rumpf](../research/test35/engine.patch) bilden zwei kleine Matrixprodukte und eine Addition das neue Dreierbündel. Allein die zwei FP32-Zwischenergebnisse der Attention-Schreibvorgänge entsprechen bei 40 Schichten und 3.072 Komponenten rechnerisch **69,42 GiB logischen Schreibvorgängen** über den ganzen Prompt vor der Kürzung, zuzüglich möglicher Lesevorgänge. Diese Summe ist weder Speicherbedarf zu einem Zeitpunkt noch gemessener DRAM-Verkehr. Der ähnlich benannte [HC-Matcher](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/hc-match.inc#L1) beginnt mit Sigmoid und passt nicht direkt zur beschriebenen Addition.

Erster Versuch ist eine gemeinsame Schreiboperation mit identischer Rechenreihenfolge. Danach die zwei unterschiedlichen normalisierten Eingaben vor dem Mixer gemeinsam aus denselben Streams erzeugen. Das spätere Lesen nach dem Mixer muss die aktualisierten Werte sehen. Referenz bei LoRA, unbekannten Strides oder unerwarteten Typen. Stoppen, falls die Zwischenwerte bereits verschwinden oder die Laufzeit im Rauschen liegt.

## 3. Muse · Wo die Arbeit des Assistenten anfällt

### G0 · Gültigkeit vor Geschwindigkeit

**Befund im Test35-Quellstand.** Bei einem erkannten Muse-DFlash-2-Paar prüft der [Konstruktor](../research/test35/muse35.h) die Architektur. Der [Server](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/tools/server/server-context.cpp#L2243) fängt Fehler aus `common_speculative_init` ab. Im normalen Fall kann er nach der Fehlermeldung `failed to initialize speculative decoding context` ohne Assistenten weiterlaufen. Auch ein Assistent, der den DFlash-2-Pfad gar nicht erreicht, ist kein Beleg für die richtige Paarung. Selbst die Freigabemeldung kann vor einem späteren Fehler erscheinen.

Für G2 brauchen wir im selben Prozess eine erfolgreiche Freigabe, eine Meldung mit `block_rows`, eine abgeschlossene Anfrage mit `drafted>0` und `verifies>0` sowie keine Initialisierungsfehlermeldung. Bei einem fehlenden Signal den Lauf als ungeklärt behandeln. Für den nächsten Build einen bewusst inkompatiblen Assistenten testen. Bei ausdrücklich gewähltem Muse-DFlash-2 soll Studio eine eindeutige Fehlermeldung erhalten. Bei automatischer Auswahl muss ein Rückfall auf reine Textgenerierung sichtbar sein. Reines Muse und andere Modellfamilien dürfen davon nicht betroffen sein.

### M5 · Übergabe der fünf Zwischenwerte auf der GPU

Test35 liest die fünf Eingaben gemeinsam ab. [llama_context::extract_layer_inputs](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/llama-context.cpp#L2554) plant dennoch Transfers in Hostpuffer ein. In `common_speculative_impl_draft_dflash::process` landen die Komponenten über eine Schleife mit `memcpy` in einem neu angeordneten Puffer. Eine logische Kopie von 2.048 × 5 × 6.656 FP32-Werten umfasst **260 MiB**. Der gemeinsame Speicher der APU beseitigt die Synchronisation und die Umordnung nicht automatisch.

**Konkrete Vorlage im aktuellen llama.cpp.** Die bereits in der früher geprüften Upstream-Revision vorhandene Funktion wurde jetzt bis zum Datenpfad verfolgt. [Aktivierung und Rückfall](https://github.com/ggml-org/llama.cpp/blob/66ec941668edabe27c88a0dfcd1c2a4825d6ceea/common/speculative.cpp#L1151), [Prüfung des Backends](https://github.com/ggml-org/llama.cpp/blob/66ec941668edabe27c88a0dfcd1c2a4825d6ceea/src/llama-context.cpp#L1766), [Schreiben nach ursprünglicher Batchzeile](https://github.com/ggml-org/llama.cpp/blob/66ec941668edabe27c88a0dfcd1c2a4825d6ceea/src/llama-graph.cpp#L4774) und [Übergabe der Zeilennummern](https://github.com/ggml-org/llama.cpp/blob/66ec941668edabe27c88a0dfcd1c2a4825d6ceea/common/speculative.cpp#L1277) gehören zusammen. [DFlash-2 lässt diesen Weg zu](https://github.com/ggml-org/llama.cpp/blob/66ec941668edabe27c88a0dfcd1c2a4825d6ceea/common/speculative.cpp#L1703). Das dortige `LLAMA_DFLASH_DEV` ist **kein vorhandener Schalter in Test35**.

Für einen begrenzten Rückport auf demselben Gerät zunächst nur eine Textsequenz, die aufsteigenden Ebenen 2/14/26/38/50 und die bekannte GGUF-Paarung erlauben. Die ursprüngliche Zeilennummer über Teilbatches und Graphwiederverwendung hinweg erhalten. Die Lebensdauer des Puffers bis zum letzten Leser absichern. Bei nicht unterstützter Zuordnung vor der Dekodierung auf den bisherigen Weg zurückgehen. Geräteinterne Kopien, Eingabepuffer, Synchronisation und belegten Speicher messen. Kontrollpunkte sind die fünf Eingangswerte vor der Projektion, die projizierten KV-Werte, die Kandidaten und die nächste Antwort nach einem Abbruch. Dieser Versuch betrifft den Zusatzaufwand von G2. Bei langsamem G0 stattdessen zuerst die dichten Projektionen, lokale und globale Attention getrennt prüfen.

### M6 · Vollständiger Block, kleinerer Ausgabekopf

Drei Größen auseinanderhalten. Die gelernte Blockgröße beträgt 16 einschließlich Anker. Der [aktuelle Drafter](../research/test35/engine.patch) baut für Muse die konfigurierte, begrenzte Maximaltiefe plus einen Anker. Eine kleinere Konfiguration kann den physischen Block bereits verkürzen. Bei konfigurierten 15 Vorschlägen lässt eine kleinere **Laufzeitgrenze** den 16er-Block bestehen. Nach der Auswahl begrenzt `common_speculative_draft` das Ergebnis bei positiver Grenze. `offered` im Muse-Log liegt vor diesem Schritt. Stets `block_rows` am realen Modell ablesen.

Die Idee ist, alle fünf Schichten mit dem vollständigen bidirektionalen Block zu berechnen. Erst nach der letzten positionsübergreifenden Operation werden die Ausgabezeilen ausgewählt. Im [Selector](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/models/dflash.cpp#L549) hängt der erste Vorschlag vom bekannten Anker ab, die weiteren von der eigenen und der vorangehenden Kandidatenmenge. Ein **vorher feststehendes** Verifikationslimit von acht kann daher die Projektion von sieben späteren Zeilen vermeiden. Bei voller Vokabularprojektion sind das 1.414.336 Logitwerte pro Runde. Falls die Auswahl erst alle Kandidaten benötigt, bleibt der vollständige Pfad nötig. Die Ankerzeile zunächst separat erhalten.

**Prüfung.** 32 synthetische Kandidatenfolgen mit Gleichständen und jeweils 15 Präfixlängen bestätigen die Abhängigkeit bei identischen Eingangswerten. Das ist kein numerischer Beleg für eine andere Grafikkartenprojektion. Das heutige [Layout](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/models/dflash.cpp#L563) setzt gleich viele Logit- und Eingabezeilen voraus. Eine eigene gültige Zeilenzahl und Zuordnung im Selector sind erforderlich. Mit identischem Block die Projektionsgrößen um acht und neun Zeilen vergleichen. Top-16 einschließlich Gleichständen, Schwellenabbruch, Fortsetzung, letzte Einzelausgabe, RNG und Verteilung prüfen. Bei anderer Reduktionsreihenfolge können nahe Werte kippen.

Zweiter separater Versuch ist ein kompakter Rückgabepuffer. Der [bestehende Selector](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/models/dflash.cpp#L612) füllt 16 Zeilen auf die versteckte Breite auf. Das sind bei 6.656 FP32-Werten 425.984 Byte. Für 15 Vorschlagspositionen mit je 16 IDs und 256 Scores reichen als Rohdaten 16.320 Byte. Zuerst klären, wie viele Bytes und Wartezeiten tatsächlich am Host ankommen. Bei kleinem Anteil diese Änderung verwerfen. Ein schmaleres Ergebnis verlangt eine eigene Schnittstelle, da `t_h_nextn` derzeit die volle Breite voraussetzt.

### Weitere Absicherung für beide Modelle

| Befund | Konsequenz und kleinster Gegenversuch |
| --- | --- |
| Muse kopiert bei jeder neuen Draft-Runde im Server die bisherige Tokenhistorie. Die Ausnahme ist auf MTP zugeschnitten. | Der [Kopierpfad](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/tools/server/server-context.cpp#L5872) betrifft bei 128K logisch 512 KiB pro Runde. Erst messen. Nur für einen einzelnen, nachweislich historienfreien DFlash-Textpfad den Zugriff vermeiden. Dabei die MTP-spezifische Assertion in `common_speculative_draft` beachten. Mischverfahren und Medien ausschließen. |
| Die [Prüfung zum Entfernen von KV-Zeilen](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/common/common.cpp#L1574) mit zwei Tokens beweist die Wiederherstellung nach dem Überschreiben des ältesten Eintrags nicht. | **Risiko, kein beobachteter Fehler.** Tatsächliche erste Verdrängung ermitteln. Ablehnung unmittelbar davor, dabei und danach erzwingen. KV-Grenzen, nächsten Vorschlag und Logits gegen saubere Wiedergabe nur der bestätigten Tokens vergleichen. Zusätzlich 2.047/2.048/2.049 und zwei Umläufe testen. |
| [Nano-Kombination aus F16-Gather und Streifen](../research/test34/nano.patch) verwendet im fusionierten Zweig Offset null, der andere Zweig übergibt das vollständige Q. Für spätere Streifen stimmen die Bereiche so nicht überein. | **Latenter Quellfehler.** Der reguläre Q8_0-Lauf ist davon ausgenommen. Bei höchstens sechs Zeilen und normalem Speicherlimit ist die Kombination weit außerhalb des üblichen Kontexts. Reproduktion mit Testlimit 4.096, vier verschiedenen Queries, 8.192 Zellen und Top-2.048. Ein lokaler C++-Test mit dem [originalen Header](../research/test34/nano34.h) bestätigt dann Streifenbreite eins und kompakte Auswahl. Mit Standardlimit bleiben 1–6 Zeilen bis 1.048.576 Zellen ungeteilt. Die Ausgabe des erzwungenen Falls ist ungeprüft. Beide Zweige gegen ungeteiltes F16 prüfen. Bis dahin Kombination sperren oder pro Streifen dieselbe Query-Sicht verwenden. |
| Auto-MTP filtert unvollständige und extrem langsame Runden. Die kurze Probe beginnt mit 2, 3, 1 und sammelt je acht gültige Messungen. `acc per pos` teilt durch alle Verifikationen. | Zusätzlich eine vollständige Zeitbilanz führen. Pro Position angeboten, erreicht und akzeptiert getrennt zählen. Kurze Antworten können vor der eigentlichen Auswahl enden. Bei mehreren Slots bleibt die Bedeutung des Tabellenwerts als Startwert oder harte Grenze gesondert zu klären. Der Ein-Slot-Test bleibt davon getrennt. |
| Ein `Q4R_SERVER_WINDOW` kann Anfragen überbrücken. Host-Aufrufzeiten schließen GPU-Arbeit nicht automatisch ein. | Anfragegrenzen und Wartezeit separat messen. GPU-Ereignisse mit Breite, Kontextbereich und Graphschlüssel verbinden. Profilierte Läufe aus dem Geschwindigkeitsvergleich ausschließen. |

## 4. Welche externen Fortschritte ändern unsere Reihenfolge?

| Quelle und überprüfter Stand | Entscheidung für Rulith |
| --- | --- |
| [Crucible v0.49.0](https://github.com/jaedync/crucible-strix-halo/blob/b1efd1da1ebfd97a5bf6c3347786410dd49af594/docs/BENCHMARKS.md#L13) und [Nano-Design](https://github.com/jaedync/crucible-strix-halo/blob/b1efd1da1ebfd97a5bf6c3347786410dd49af594/docs/NEMOCHONK_DESIGN.md#L264) | Der dynamische KV-Pool senkt dort den anfangs reservierten Speicher von 62,4 auf 0,79 GiB. Beim Vergleich mit acht Streams blieb der Durchsatz fast gleich. Für unseren einzelnen Slot zuerst die kombinierte Zustandsberechnung und das Schreiben beider normierter Eingaben prüfen. Paging erst bei belegtem Speicherdruck. Die 4,41-bpw-Mischung und direkte Engine-Messungen sind eigene Referenzen. |
| [GufoChonk](https://github.com/boomskats/gufochonk/blob/928944dd158fa3ca5ac26203b2d3d8476f117d53/README.md) und [Gufo für Windows](https://github.com/jaacMusic/gufo-win/blob/890035dc9a3912c199d653c928aefabdcdb51b2e/docs/WINDOWS.md#L159) | Pro Eingabeform Fusionstreffer und Wiederverwendung erfassen. Bei nachgewiesenen Lücken vor einem Host-Wartepunkt einen früheren Submit isoliert testen. Aufzeichnungen für unterschiedliche Rücksetzlängen nur bei stabilen Puffern und Speichergrenzen halten. Die Windows-Zahlen stammen aus einem anderen Modellpfad. |
| [Muse-GGUF-Ergebnisse vom 19. Dezember](https://github.com/mecattaf/muse-glimmer-gufo-extension/blob/0d2c869a340f5b42c1cb808a8da3defaa659b69a/docs/STRIX-HALO.md#L59) | Im W4A8-Prosetest benötigten zwei Exporte bei fast gleicher Geschwindigkeit des Hauptmodells 60 bzw. 104 Runden. Andere generierte Folgen änderten die Annahmen. Für die Kernelanalyse dieselben vorgegebenen Tokens und Kandidaten wiedergeben. Für den Nutzertest frei generieren und beide Ergebnisse nebeneinander berichten. W4A8 verändert die Arithmetik und bleibt außerhalb dieser Runde. |
| [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/66ec941668edabe27c88a0dfcd1c2a4825d6ceea/common/speculative.cpp#L1151), [Xe-Serve](https://github.com/SergiioB/xe-serve/blob/a0026f512d1200c53f9ab29dde267879382a6f6a/README.md), [Maya](https://github.com/mw00/project-maya/blob/83f43b71fd85cf6a8bfa7590293d7ebe3063ff13/README.md) | Aus llama.cpp die geräteinterne Übergabe mit Fallback untersuchen. Von Xe-Serve die separate Kalibrierung pro Plattform und Verifikationsbreite übernehmen. Intel-Kernel und Maya-spezifische Modellformate haben für das vorhandene Windows-GGUF keine direkte Vergleichsbasis. |

### Wiederholbarer Suchprozess für neue Engines

1. **Nur Änderungen seit dem letzten geprüften Commit lesen.** Kandidaten nach Modell, Hardware, Betriebssystem, Gewichten, Präzision der Aktivierungen, Cache, Batch, belegtem Kontext, Sampling, Ausgabelänge und Testart ordnen. Geänderte Doku und tatsächlich geänderte Kernel unterscheiden. Bei fehlenden Angaben die Idee als Hypothese aufnehmen.
2. **Den entsprechenden Rulith-Pfad finden.** Ist dieselbe Funktion bereits enthalten, wird sie ausgewählt, erreicht der Code die GPU und entfällt dadurch messbare Arbeit? Eine Tabelle mit den Gründen für jede abgelehnte Fusion ist wertvoller als eine Liste weiterer Schalter. Referenzstände und Lizenz vor jeder Übernahme dokumentieren.
3. **Den möglichen Gewinn in Sekunden begrenzen.** Für eine gemessene, nicht überlappende Phase von t Sekunden mit Beschleunigungsfaktor s gilt höchstens t × (1 − 1/s) abzüglich Zusatzkosten. Bei parallelen Phasen zählt die Zeit auf dem kritischen Pfad. Erst die obere Schranke, dann einen kleinen Prototyp messen. Hypothesen ohne Zeitanteil zuerst instrumentieren.
4. **Eine Ursache pro Vergleich ändern.** Warmes Modell mit frischem Prompt getrennt von Prozessstart und Präfixwiederverwendung messen. A/B und B/A abwechseln, mindestens drei unabhängige Paare, bei knappen Ergebnissen weitere Paare. Median der gepaarten Differenzen, Spannweite, Anzahl positiver Paare, Leistungslimit, Speicher und Fehler berichten. Drei Paare dienen der Vorauswahl. Ein Gewinn muss größer als die Streuung sein und die reale Antwortzeit verbessern. Ein p95 setzt deutlich mehr Einzelbeobachtungen voraus.
5. **Konstanten Ablauf und freie Antwort getrennt testen.** Feste Tokens isolieren Kosten bei gleicher Arbeit. Freie Antworten zeigen Akzeptanz, Zeit bis zur ersten sichtbaren Antwort und Gesamtzeit einschließlich Draft und Rücksetzen. Nach jeder Verbesserung die Rangfolge erneut berechnen. Bei Gleichstand die einfachere Variante behalten.

## 5. Entscheidung nach den Test35-Logs

| Beobachtung | Nächster isolierter Versuch | Abbruchbedingung |
| --- | --- | --- |
| Nano N0 stabil, reguläres rechteckiges MXFP4-Raster bestätigt und teuer | N5 mit identischem Routing, zunächst nur eine Projektion | Anderer Pfad oder kein messbarer Nettogewinn |
| Nano N0 stabil, Rechenzeit vor allem in GDP oder Stream-Mischung | N6 oder N7 nach tatsächlich erreichbaren Sekunden | Zustand nach Rücksetzen oder erste Logits weichen unerklärt ab |
| Muse G0 scheitert oder ist bereits langsam | Lader und Vorlage prüfen, danach getrennte Zeit für FFN, lokale und globale Attention | Keine weitere Draft-Änderung bis G0 verlässlich ist |
| Muse G0 läuft, G2 fällt auf das Hauptmodell zurück | Ersten Initialisierungsfehler, Modellpaar und Metadaten isolieren | G2 bleibt ohne Ausführungsbeleg ungewertet |
| G2 erhöht Promptkosten, die Feature-Übergabe ist teuer | M5 bei identischer Blockgröße, erst Kopien, dann ggf. begrenzte Injektion | Rückgewinn kleiner als Synchronisationskosten oder unklare Pufferlebensdauer |
| G2 funktioniert, gleicher Block und kurze Zielprüfung | M6 und feste Verifikationsgrenzen, anschließend lernende Auswahl zunächst nur protokollieren | Weniger akzeptierte Tokens pro Gesamtsekunde oder instabile Antworten |

Beim lernenden Regler die Kosten für Vorschlag, Prüfung, Aufräumen, erneute Graphaufzeichnung und Wiedereinstieg einschließen. Gegen feste Tiefen und die reine Zielausführung auf zurückgehaltenen Aufgaben testen. Für ein kurzes Ende der Ausgabe können vollständige Probezyklen zu teuer sein. Keine automatische neue Strategie bei fest vorgegebenem Sampling-Seed. Projektion, Prüftiefe und Wechsel zur reinen Zielausführung als getrennte Experimente führen.

**Vorgesehene Reihenfolge.** Zuerst die beiden Schutzfälle bei Initialisierung und F16-Streifen abdecken. Danach in einem Diagnosebuild tatsächliche Dispatch-Entscheidungen und Kosten erfassen. Anschließend höchstens eine nachgewiesene Nano- und eine unabhängige Muse-Änderung einzeln und gemeinsam prüfen. Neue HIP-Kernel erfordern einen passenden GGML-Neubau samt Abhängigkeitsprüfung. Die bisherigen DLLs bleiben für den Vergleich erhalten. Flash-Next und Qwen4 bleiben bei Auto-MTP und der Projektorprüfung. DeepSeek bleibt eingefroren.

## 6. Reproduzierbare Auswertung für die Entwicklung

[opportunity.py](../verification/test35/opportunity.py) berechnet die oben genannten strukturellen Grenzen ohne Logdatei. Für einen kontrollierten Vergleich akzeptiert es pro Datei genau eine abgeschlossene kalte Textanfrage mit gleichen Eingabe- und Ausgabelängen über alle Paare. Der Filter ist bewusst streng. Bestehende Mehrfachsitzungen bleiben mit [summarize.py](../verification/test35/summarize.py) auswertbar. Für den Studiotest muss der Nutzer kein Skript starten.

```bash
python verification/test35/opportunity.py
python -m unittest discover -s verification/test35
python verification/test35/opportunity.py --modes muse-plain muse-dflash \
  --pair g0a.log g2a.log --pair g0b.log g2b.log --pair g0c.log g2c.log
```

Der zweite Dateiname je Paar ist immer der Kandidat, unabhängig von der Ausführungsreihenfolge. Positive Differenzen bedeuten eingesparte Millisekunden. Die Summe aus Prompt- und Generierungszeit erfasst Engine-Zeit. Serverwarteschlangen, erste sichtbare Ausgabe und Nutzerlatenz separat erfassen. Die optionale Amortisationsgrenze teilt den zusätzlichen Promptaufwand durch die eingesparte Zeit je Ausgabetoken. Sie setzt lokal konstante Raten voraus. Gleiche Modellidentität, Aufgaben, Kontextbelegung, Qualitätskontrolle, unabhängige Prozesse und vollständige Logerfassung müssen zusätzlich geprüft werden. Keine privaten Rohdaten in Git übernehmen.
