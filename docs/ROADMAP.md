# Test60 · Integration und Prüfung

**22.12.2026** · 60a–g sind in der ersten Integration. Zuerst werden der saubere Aufbau auf Test59, die bisherigen CPU-Kontrollen und der native Windows-HIP-Bau geprüft. Danach folgen unabhängige Archivprüfung, Vergleich der bisherigen Pakete und die Messreihe auf der 8060S. Die neuen HIP-Varianten bleiben bis zur Prüfung von Dispatch, Parität und Laufzeit optional.

# Entwicklungsroadmap · Test59 im Feld und Planung für Test60

**22.12.2026** · [Strix-Recherche](STRIX60.md) · [Nano im Agentenlauf](AGENT59.md) · [Prüfstatus](STATUS.md) · [Erste Studio-Serie](FIELD59.md) · [Speicherentscheidung](VRAM59.md) · [Befund vor Test58](FIELD57.md) · [Vergleichsabläufe](../verification/analysis59/EXPERIMENTS.md)

## Stand und nächste Schritte

[Studio-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874264991/artifacts/17473211172) · [Anwendung](BUILD59.md) · [Prüfsummen](PORTABLE.md) · [Elf Originalpakete](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50881448888)

1. **Speicherentscheidung umgesetzt.** Bei bestätigter Auslagerung auf eine ROCm-GPU prüft Test59 den gemeinsamen Bedarf von MTP und DFlash2 gegen das verfügbare VRAM-Budget. Die Host-Prüfung berücksichtigt eine Notreserve und gegebenenfalls eine eigene Eingabetabelle. Nach dem Laden kontrolliert der Server die Schichten, Gewichte und KV-Caches beider Drafter. Bei unerwarteter Platzierung wechselt er auf Einzel-MTP.
2. **Studio-Paket geprüft.** Acht DLLs nativ gebaut und den vollständigen Download unabhängig mit Manifest, Lizenzen und dem Build-Protokoll abgeglichen. Die Testmatrix umfasst synthetische Nano-, Muse- und Flash-Kontrollen.
3. **Erste Serie auf der 8060S ausgewertet.** Beide Drafter sind auf der GPU und liefern bei reinem Text tatsächlich Vorschläge. Bei elf Anfragen mit Bildhistorie ist DFlash2 geparkt. Die 15 Budgetmessungen zeigen keinen Speicherdruck. Die Test58-Prüfung hätte ebenfalls zugelassen.
4. **Langer Agentenlauf mit Nano.** 13 abgeschlossene Antworten bis 187.086 Positionen, 33,97 t/s Decode. Neun weitere Anfragen wurden vor der Generierung mit HTTP 400 abgelehnt. Die zwölf neuen Eingaben nach dem ersten Schritt erreichten 363,21 t/s. Ein isolierter CPU-Test der [Planungsgrenzen](STRIX60.md) bestand 1.032.196 Fälle.

## Test60 · Arbeitsplan vom 22.12.

**Planungsstand.** Test59 bleibt der aktuelle Download. Ziel ist eine kürzere Wartezeit bis zur ersten Ausgabe und bis zur vollständigen, korrekten Antwort im normalen Studio-Betrieb. Alle vier bisherigen Arbeitsfelder bleiben erhalten. Die [Quellen und die lokalen Gegenproben](STRIX60.md) bestimmen die Reihenfolge.

| Schritt | Geplante Arbeit | Entscheidungskriterium |
| --- | --- | --- |
| 60a · Agentenablauf | Die neun HTTP-400-Meldungen mit synthetischen Nachrichtenfolgen reproduzieren. Fehler vor Generierungsbeginn getrennt zählen, erste abweichende Umwandlung identifizieren. | Legale Aufrufe samt Ergebnis, Streaming und Folgefrage bleiben vollständig. Unklare Fortsetzungen werden erklärt, keine doppelte Werkzeugausführung. |
| 60b · Flash-Text | Einzel-MTP als Kontrolle. Dann MTP-Start, zeitlich begrenzte Proben von DFlash2 und direktem Zielpfad sowie getrennte Kosten für Nachführung und Wörterbuch vergleichen. | Bei gleicher Textaufgabe und Temperatur schneller als Test59, auch bei der ersten Antwort. Der zweite Drafter bleibt für vorteilhafte Abschnitte erreichbar. |
| 60c · Nano-Prefill | Projektor und Bildarbeit trennen. Direkten F16-KV-Zugriff im langen Kontext mit 2.048, 1.536, 1.024 und 512 Zeilen prüfen. Profil und Formgrenze einzeln variieren. | Tatsächliche Kernelwahl, korrekte Masken und Positionen, gleiche Top-k-Auswahl. Kalten Start und neue Eingaben bei 128k bis 187k beschleunigen. Keine pauschale Verringerung des Batches. |
| 60d · Nano-Decode und Kopien | MTP-Breiten eins bis drei gegen direkte Ausgabe vergleichen. Überprüfbare Textbereiche in Medienverläufen für exakte Treffer untersuchen. Werkzeugtext mit und ohne Zeilennummern in einer getrennten Suchansicht auswerten. | Treffer je Position, Nettozeit, Folgeantwort und Schleifenschutz. Breite drei lieferte diesmal in 24,25 % aller Runden das dritte Token. Nur eine nachgemessen schnellere Wahl übernehmen. |
| 60e · Flash mit Bildern | Die 126k-Serie, neue Bilder und die Rückkehr zum Textpaar getrennt kontrollieren. MTP-Breiten eins und zwei sowie indirekte Kosten der residenten Gewichte messen. | Kein Verlust bei Wiederverwendung, Bildpositionen, Qualität und vollständiger Antwortzeit. Die zusätzliche Bildverarbeitung separat ausweisen. |
| 60f · Muse | Prefill synchronisiert aufschlüsseln. Bei Änderungen an Dateien zunächst Kopierlängen über sieben nur mitzählen. Mit kurzen und langen Treffern, freiem Text und strukturierten Antworten vergleichen. | Nur bei ausreichendem Potenzial einen abgesicherten Versuch mit bis zu 15 exakten Tokens und 16 Prüfzeilen öffnen. Kein höheres neuronales Limit. Echte lange Muse-Serie noch offen. |
| 60g · HIP und Abnahme | Nach Zeitanteil höchstens den belegten Engpass zuerst optimieren. Kandidaten sind Nano-W1, Indexer und Sparse Attention sowie gemeinsam gelesene K/V-Blöcke bei Muse. | Messbarer Vorteil im Zielablauf, numerische Kontrolle, RAM- und VRAM-Spitzen, sichere Rücknahme, Windows-HIP-Paketprüfung und Vergleich mit Test59. |

60a ist ein eigener Funktionstest. 60b und 60c können parallel beginnen. Die Experimente in 60d bis 60f sind einzeln abschaltbar zu planen. 60g folgt den Messungen. Für Tests mit Originalmodellen gelten die [Versuchsgruppen](BENCHMARK_PROTOCOL.md). Schwankungen von ein bis zwei Prozent ohne stabilen Vorteil im Gesamtverlauf rechtfertigen keinen Wechsel.

## Vergleichsbasis der ersten Serie

1. **Kurzer Flash-Text.** Der Rückgang von 36,25 auf 31,22 t/s gegenüber Test57 hat Vorrang beim nächsten Vergleich. Automatik gegen `Q4R_DUAL56=0` im gleichen Bau testen und `owner=mtp` bestätigen. Mindestens drei abwechselnde Paare je Szenario. `Q4R_VRAM59=0` isoliert nur die Budgetregel. In der ersten Antwort waren 162 von 279 Runden direkte Zielschritte. In beiden Antworten lagen die DFlash2-Runden zusammen bei 19,98 t/s gegenüber 36,49 t/s für MTP. Startphase, reguläre Auswahl, erzwungene Proben, aufgeschobene Nachführung und Kopierquellen getrennt zählen. Wenn Einzel-MTP reproduzierbar gewinnt, MTP als Startpfad mit begrenzten Proben für die Alternativen testen. Eine Übernahme erfordert bessere Antwortzeiten bei gleichbleibender Qualität.
2. **Langer Flash-Verlauf.** Kalten 126k-Prefill mit neun Bildern, Folgeanfragen ohne neues Bild und Nachträge mit einem Bild getrennt messen. 128,389 s liegen nahe bei Test55 und Test57. Bei den zwei Nachträgen entfielen 78 bis 89 % auf Bildarbeit. Zeit bis zum ersten Token im Client und Serverzeit gemeinsam erfassen. Bei langen Antworten die MTP-Breiten eins und zwei bei gleicher Historie vergleichen. Bildpositionen und Ausgabe mit einem frischen Lauf abgleichen.
3. **Nano.** 636,65 t/s mit neun Bildern und 945,63 t/s in Test57 ohne aktiven Projektor sind verschiedene Versuche. Dasselbe Textpräfix ohne Projektor, mit geladenem Projektor ohne Bild und mit Bild vergleichen. Vor jeder Freigabe von Textoptimierungen Profilwahl, tatsächlich ausgeführte Berechnung, Qualität und Stabilität prüfen. Den ursprünglichen Schleifenfall mit Folgefrage und den Nutzen der dritten MTP-Position separat testen.
4. **Muse.** 477,47 t/s im Prefill, 25,53 und 17,72 t/s im Decode. Den Einfluss der Annahmequote bei gleicher Antwortaufgabe wiederholt messen. Erst danach die Breitenwahl oder die teuerste bestätigte Prefill-Phase ändern.

## Zurückgestellt

Gufo #2273, #2274 und #2277 bleiben zurückgestellt. Auch #2290 und #2250 haben für unseren Flash-Next-Verlauf aktuell keine Priorität. Die [Quellenprüfung](VRAM59.md) bleibt zur Nachvollziehbarkeit erhalten. Es gibt keine Änderung der Draft-Länge, der Gewichtsteilung oder der Verifikationskernel aus diesen Vorschlägen. Neue Arbeit daran setzt einen belastbaren Vorteil im eigenen Ablauf voraus.

## Vor einer allgemeinen Freigabe

| Priorität | Stand in Test59 | Was auf der Radeon 8060S noch nachzuweisen ist |
| --- | --- | --- |
| 1 · Nano | Periodenprüfung, Kopierpause und Limit bei aktiver Denkphase, Protokoll und getrennte Vergleichsläufe | Am zurückgespulten Werkzeugergebnis eine inhaltlich brauchbare Antwort und eine erfolgreiche Folgefrage. Begrenzte Schleifen getrennt zählen. Keine unerwünschte Kürzung absichtlich wiederholter Ausgaben. |
| 2 · Flash Next | Zeit pro tatsächlich ausgegebenem Token, direkte Vergleichsschritte und feste Breiten | Bildfolge unverändert verarbeiten. Bei drei oder mehr vergleichbaren Paaren stabiler oder besserer Median für Decode und gesamte Antwortzeit. Den alten Feldwert 30,18 t/s nur als Orientierung verwenden. |
| 3 · Zwei Drafter | VRAM mit LOCAL-Grenze, eigene Host-Reserve und Prüfung der Gewichte und KV-Puffer nach dem Laden | Nach dem beobachteten Wechsel von Text auf Bild-MTP die Rückkehr zum Textpaar nachweisen. Reserven und Spitzen prüfen. Bei unzureichendem Speicher muss die MTP-Rückkehr funktionieren. |
| 4 · Muse | Eigene Breitenproben in Blöcken, kürzere Pausen und frühe Phasenmessung | Kalten Prefill und Decode einzeln verbessern, Qualität erhalten. 476,32 und 21,52 t/s aus einer Test57-Antwort sind Ausgangswerte für die Planung. |
| 5 · Bestandsschutz | Tokenizer, Zustandswiederherstellung, Paket- und Auswahlkontrollen | Lange Verläufe, Abbruch, erneute Anfrage, Bilder, Werkzeuge, Speicher und explizite Einstellungen in Studio prüfen. NPU erst nach echter Ausführung und Vergleich mit der Zielreferenz bewerten. |

## Entscheidungen nach dem Gerätetest

- Bei einer erneuten Nano-Schleife zuerst prüfen, ob der Sampler die Denkphase gemeldet und der Detektor eine exakte Periode gefunden hat. Bei `action=limit` ohne brauchbare Antwort die vorzeitige Beendigung der Denkphase getrennt untersuchen. Ohne Erkennung Phasensignal, abweichende Tokens und Periodenlänge eingrenzen. Kein pauschales Abbrechen sichtbarer Ausgabe.
- Für Flash eine Breitenvorgabe nur übernehmen, wenn sie im wiederholten Vergleich bei gleicher Medienroute gewinnt. Bei unerwartetem Einzelbetrieb im reinen Text zuerst Metadaten, wirksame GPU-Reserve, Platzierung und Laufzeitprüfung abgleichen. Der Wechsel zu MTP bei Bildhistorie ist vorgesehen. Die Host-Notgrenze getrennt auswerten.
- Für Muse nur die nachweislich langsamste Phase weiter optimieren. Die frühere Zusammenführung von Schichtausgaben machte rund 0,42 Prozent des gemessenen Prefills aus. Die synchronisierte Messung dient der Zuordnung.
- Keine allgemeine Leistungszusage vor Qualitätskontrolle mit den Originalmodellen. [Messprotokoll](BENCHMARK_PROTOCOL.md) und die folgenden Feldversuche gehören zusammen.

## Versuchsplan aus der Test57-Serie

### 1 · Nano im großen Chat

- An derselben Stelle nach dem Werkzeugergebnis starten. Die tatsächliche Eingabe, den Sampler und die Ausgabelänge konstant halten. Jeweils mit wiederverwendetem Präfix und kalt vergleichen. Text ohne Projektor, kurzer Bildtest und langer Bildverlauf mit bestätigtem Bild-Decode sind drei verschiedene Fälle.
- Drei Varianten im Diagnoseaufbau vergleichen. A ist Test57 unverändert, B ist MTP mit `Q4R_LOOKUP32=0`, C verwendet nur das Zielmodell mit `--spec-type none` ohne Drafter. Gewählten Pfad pro Anfrage prüfen. `Q4R_REALTIME45 active=0` schließt den älteren Lookup nicht aus. Ein expliziter Seed kann die Routenauswahl ändern. Zuerst offene Seeds wie im Studio-Fall mit Wiederholungen verwenden. Für einen exakten Vergleich die Zielverteilung am selben vorgegebenen Präfix prüfen und die Zufallsziehung im Testaufbau kontrollieren.
- Bei wiederholten längeren Tokenblöcken Periode, Anzahl, Phase, Quelle und Zeit zählen. Keine Promptinhalte oder Tokenfolgen ins öffentliche Protokoll übernehmen. Als Gegenproben bewusste Zitate, Code, Tabellen und wiederholte Werkzeugausgaben verwenden. Hohe Akzeptanz allein darf keinen Abbruch auslösen.
- Wenn die Wiederholung nur mit Lookup auftritt, die erste Abweichung gegenüber dem Zielmodell samt Sampler- und Cachezustand untersuchen. Bleibt sie ohne Lookup bestehen, MTP und reine Zielausgabe trennen. Bei einer Abhängigkeit vom warmen Präfix die Zustandswiederherstellung prüfen. Tritt sie auch im kalten Zielmodell auf, die Denkphase und ein explizites Ausgabelimit separat testen. Eine Lookup-Pause allein garantiert kein Ende. Keine stillen Änderungen am Sampler.
- Die Antwort muss sinnvoll enden oder einen expliziten Abbruch melden. Anschließend erneute Anfrage im selben Slot, Streaming, Antwortqualität und Kontextintegrität prüfen. Den erfolgreichen langen Prefill und den kurzen Bildtest als Regressionen behalten.

### 2 · Flash Next mit Bildhistorie

- Die bestehende Medienroute gegen `Q4R_VISION57=0` vergleichen. Der Schalter bündelt mehrere Änderungen. Für die isolierte Messung die Bildverarbeitung festhalten und nur den Regler variieren. MTP-Breiten eins bis drei, direkte Zielschritte und zulässige Kopiertiefe separat erfassen. Quotient aus geglätteter Zeit und geglätteter Ausgabe gegen den bisherigen Mittelwert der Einzelquotienten testen. Kurze und lange Antworten getrennt auswerten.
- Beide freien Speicherwerte unmittelbar vor der Paarentscheidung, reservierte Anteile und gemessene Spitzen getrennt protokollieren. Die Reserve beibehalten. Erst nach tatsächlicher Zulassung und Vorschlägen beider Köpfe den Textbetrieb, den Wechsel auf Bild-MTP sowie die Rückkehr zum Textpaar bewerten.
- Originale Bilder in identischer Größe und Reihenfolge verwenden. Präfix, neue Bild-Decodes, M-RoPE-Fortschritt und Ergebnis gegen kalten Start prüfen. Die beobachteten Positionswarnungen weiter erfassen.

### 3 · Muse mit DFlash2

- Die eigene Breitensteuerung und Pausen getrennt testen. Anzahl und Dauer direkter Zielrunden, Ausgaben je Runde und Wechselkosten ausweisen. Breiten zwei und drei auf denselben Aufgaben prüfen und die schnelle exakte Kopie bis sieben zulassen. Einen pauschalen Zwang zu Breite drei rechtfertigt die erste Serie nicht.
- Kalten Prefill mit `Q4R_MUSE57_TRACE=1` aufschlüsseln. In einem separaten Diagnoseversuch zusätzlich `Q4R_MUSE57_FENCE=1` setzen. Wartezeit, Abruf, Zusammenführen und Übergabe trennen. Synchronisierte Läufe nicht in den normalen Durchsatz einrechnen.

Für die Leistungsbewertung mindestens drei abwechselnde Paare je Bedingung verwenden. Median und Streuung für Prefill, Decode und gesamte Antwortzeit angeben. Gleiche Modell- und Cacheeinstellungen, identische Eingaben und eine Qualitätsprüfung gehören zum Vergleich. Fehlgeschlagene oder abgebrochene Antworten separat ausweisen. [Messplan](BENCHMARK_PROTOCOL.md)

## Historischer Prüfplan für Test57 vor dem ersten Feldlauf

| Priorität | Stand im Quellcode | Nächster Nachweis |
| --- | --- | --- |
| 1 · Nano | Iterativer Tekken-num3-Splitter, reduzierte Maskenprotokolle | Echter zurückgespulter Verlauf mit Bildern und separater 7.359er Fall mit Originalgewichten. Windows-CPU besteht einschließlich 130.000 kalter Texttokens, Ausgabe und Folgeanfrage. |
| 2 · Windows | Korrektur der GDN-Record-Adressen und des Append-Pfads, gültige Ladeoption | Der isolierte Zielvergleich bei 0 und 0,6 besteht. Auf dem Zielgerät nach Abbruch, Speicherwechsel und Studio-Neustart nachprüfen. |
| 3 · Flash Next | Automatische Text-Paarwahl aus Test56, Bild-MTP mit Textsuche, Einzelbild ohne Zusatzkopie | Kalter Bildvergleich besteht synthetisch. Reale Bilder, Präfix, Speicher, Positionsverlauf und je ein Wechsel in beide Richtungen prüfen. Audio separat. |
| 4 · Muse und Lookup | Fünf Schichtausgaben effizienter sammeln, optionale Synchronisationsmessung, zeitbasierte Einzelbreiten und Pausen für schwache Quellen | Breiten 2 und 3 bei identischem Kontext, exakte Kopien bis 7, Qualität, Zeit je ausgegebenem Token und kalter Prefill. |
| 5 · Auslieferung | [Archiv](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50831610005) und [neun Paketstände](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50832008729) geprüft | Vollständiger Studio-Test auf der 8060S. Frühere Pakete und explizite Rückfalloptionen bewahren. |

## Test55 als Ausgangspunkt für Test57

Die [Geräteserie aus Test55](FIELD55.md) liefert Vergleichswerte, keinen gepaarten Geschwindigkeitsnachweis. Für Test57 zuerst die Stabilität des Modellwechsels und die Antwort nach dem großen Kontext prüfen. Für den Leistungsvergleich dieselbe Stelle und dieselben Einstellungen wählen, Cachetreffer und neue Zeilen trennen und die Ergebnisse von mindestens drei Paaren vergleichen.

| Modell | Bezug aus Test55 | Woran eine Änderung erkennbar ist |
| --- | --- | --- |
| Nano MXFP4 | 7.225 kalte Zeilen in 5,654 s. Nach vier Antworten 16 Regex-Meldungen. | Erfolgreiche Vorbereitung und Antwort im großen Verlauf, anschließend normale und gestreamte Folgeanfragen. Keine still verworfenen Bilder. |
| Flash Next EXL3 | 33,67 t/s bei Bildhistorie, 37,53 t/s bei Text. 82,9 % der Decode-Zeit im Medienpfad. | Gesamtzeit mit neuem Bild, mehrfacher Bildhistorie und zusätzlichem Bild. Sichtbare Moduswechsel, neue Bild-Decodes, Speicher und erhaltenes Präfix. |
| Muse INT4 | Kalter Prefill 473,97 t/s und Decode 22,86 t/s über drei Antworten. | Ziel-Wartezeit, Schichtabruf und Kopierzeit getrennt. Zeit je ausgegebenem Token und tatsächliche Kopierbreite bei gleichem Inhalt. |

Bei einer Abweichung im Bildvergleich den unveränderten Sampler und die kalte Referenz zuerst prüfen. Neue HIP-Pfade erst nach tatsächlichem Dispatch, numerischem Vergleich und gepaarter Messung weiter freigeben. Direkte Bildunterstützung für Nano benötigt einen nachgewiesen kompatiblen Modell- und Projektorpfad.

## Historische Prioritäten nach dem [ersten Test55-Feldlauf](FIELD55.md)

1. **Nano stabilisieren.** `tekken-num3` unter Windows isolieren, Token-IDs mit der Referenz abgleichen und normale sowie gestreamte Folgeanfragen absichern. Bei unverändertem Modell die 7.225- und 7.359-Token-Fälle trennen. Den bisherigen MTP-Weg mit Lookup und die acht HIP-Schalter als Vergleich erhalten.
2. **Flash mit Bildhistorie messen.** Text mit Projektor, erstes Bild, Folgefrage, weiteres Bild und neuer bildfreier Text. Gegen eine frische Referenz prüfen. Kosten für Bildkodierung, Bild-Decodes, Speicher und verlorene Präfixe getrennt ausweisen. In dieser Serie lagen 82,9 % der Decode-Zeit auf dem Medienpfad.
3. **Drafterbreite bei Muse und Flash prüfen.** Je Modell neuronale Breiten zwei und drei abwechseln, exakte Kopien bis sieben unabhängig halten. Bei Muse GPU-Zeit des Zielgraphen von Wartezeit beim Abruf der Schichtdaten trennen.

## Test55 · Umsetzung und Geräteabnahme

[Ursprünglicher Auftrag](TEST55.md) · [Paket und Bedienung](BUILD55.md) · [Fallstatus](STATUS.md) · [Test54 im Feld](FIELD54.md)

**21.12.2026** · 55a bis 55g sind in den experimentellen Windows-Bau integriert. Die nachfolgenden Prüfungen benötigen echte Modelle und Geräte. [Windows-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50805586325) und [Paketvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50810280763) sind gesondert dokumentiert. Die Leistungsfreigabe bleibt offen.

| Bereich | Integriert und kontrolliert | Nächster Gerätenachweis |
| --- | --- | --- |
| 55a | Terminales Replay ohne Bonus, Schutz vor zweiter Rücknahme, Abschlusszähler | Ursprünglicher langer Dialog, Stop und Abbruch bei tatsächlichem MTP, DFlash und Lookup. Zustand danach prüfen. |
| 55b | Nano-F32-Vertrag und Mischgewichte | Typ der echten Matrix, Graphreservierung und 7.359 Tokens, FA und MTP getrennt. Alle acht HIP-Kandidaten auf Dispatch, Logits und Zeit prüfen. |
| 55c | EXL3-Header, doppelte Aliasse, automatische Profile und Vetos | Studio-Neustart, Retry und Modellwechsel. Effektive Argumente und Ausführung getrennt belegen. |
| 55d | Lokale Kopfsuche und automatische Medienprüfung | Text → Bild → Bildhistorie im Feld beobachtet. Rückkehr zu neuem Text, Exaktheit der Wiederaufnahme und Audiopfad offen. Dualprüfung separat. |
| 55e | Vorabentscheidung für Muse und Druckregel für Flash/Nano. Messprogramm mit drei gepaarten Durchläufen. Test53-NPU-Prüfung erhalten | Reale RAM-Spitzen, TTFT und Durchsatz über die Kontextanker. Separate QSA-, PLE-, Kopier-, HIP- und Providerzeiten. |
| 55f | Quellkosten, bestätigte Fortsetzung, Wiederprobe, Ziffern und Positionen | Wörterbuch aus, exakt und vollständig bei gleicher Modellwahl. Freier Text, Code, Zahlen und entfernte Kopien getrennt. |
| 55g | Quellprüfung, Windows-Paket, Regression und Archivvergleich | Unveränderte Parameter, kalte und warme A/B-Paare, keine semantischen Abweichungen. Bei Rückschritt Ursache zuordnen und Einzelweg zurücknehmen. |

## Bisheriger Bau und offene Nachweise

[Entwicklungsstand](STATUS.md) · [Regler und Schalter](TEST48.md) · [Prüfprotokoll](BENCHMARK_PROTOCOL.md) · [Frühere Abnahmeanforderungen](REGRESSION45.md)

**Vorheriger Entwicklungsstand [Test54a und Test54b](TEST54.md)** · Der gemeinsame Windows-Bau übernimmt die Test53-Profile. Die neuen Nano-Pfade bleiben bis zur Geräteabnahme einzeln oder als Gruppe zuschaltbar.

| Bereich | Integriert | Noch zu prüfen |
| --- | --- | --- |
| 54a Decode und Verifikation | [MTP](DECODE54.md), [GDP-Ausgang](GDP54.md), [Router](ROUTER54.md) und [MXFP4](SPARSE54.md) | Tatsächliche Auswahl, Zwischenwerte, MTP-Rollback, vollständige Logits und Zeit je ausgegebenem Token |
| 54a separate Versuche | [Zwei parallele Projektionen](OVERLAP54.md) und [Schattenprüfung des Ausgabekopfs](SCREEN54_SHADOW.md) | Eventkosten, sichere Auswahl unter GGML-Arithmetik. Die volle Ausgabe bleibt aktiv. |
| 54b Prefill | [Direkte Attention und Maskenprüfung](PREFILL54.md), [Experten](EXPERT54.md) und GDP | 7.359 Tokens, lange Präfixe, Ausreißer der Expertenlast, Speichermaximum, echte Cache-Fortsetzung und abwechselnde Zeitmessungen |
| Bestandsschutz | Test53-Profil, Flash-EXL3-Pfade, Muse-DFlash2, Wörterbuch, NPU und Checkpoints | Geräteabnahme der drei Ziele bleibt offen. Frühere Schalter und Rückfälle weiter gegenprüfen. |

Der [Vergleich der sechs Originalpakete](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50772652598) prüft die synthetischen Ausgaben von Muse sowie Nano mit F16 und Q8_0, jeweils mit direkter Erzeugung und bei Nano zusätzlich mit MTP. Die CPU-Fälle mit ausdrücklich angeforderten Prefill-Varianten prüfen auch den Rückfall ohne HIP-Gerät. Die ersten [Studio-Befunde](FIELD54.md) ergänzen die Paketprüfung. Die kontrollierte Geräteabnahme bleibt offen.

## Ausgangsstand Test53

[Test53](TEST53.md) nutzt das vollständige Test52-Inventar. [Modellprofile](PROFILE53.md), [Zweigkosten](BRANCH53.md), [NPU-Steuerung](NPU53.md) und [Prüfungen](../verification/analysis53/README.md) sind getrennt dokumentiert. Der [Vergleich der fünf archivierten Windows-Pakete](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50696824391) belegt identische Greedy-Ausgabe auf den synthetischen Muse- und Nano-Fällen. Die Geräteabnahme bleibt offen.

| Test53 | Softwarestand | Offene Abnahme |
| --- | --- | --- |
| Flash Next | Automatische Trefferklassen, bestätigte längere exakte Kopien und breiter Dualpfad bei expliziter Dualwahl. Beide Q8_0-Drafter einzeln im CPU-Lader geprüft. | Das konkrete EXL3-Ziel mit Inco, MTP und beiden Köpfen gemeinsam prüfen. |
| Muse | Adaptive Modellbreite, Pausen, Trefferklassen und begrenzte Zweigsuche. | Freie Codeausgabe und Kopien innerhalb und außerhalb des Draftfensters mit realem Modell. |
| Nano | Zeitwerte, Pausen, Q8_0-Zeilenauswahl und Positionsmaske unter den jeweiligen Schutzbedingungen. | 7.359-Token-Fall und reale HIP-Ausführung einschließlich Rückfall. |
| Geräteaufteilung | Wiederverwendbare Sitzung und Gewichte. Automatische Aufteilung nach drei vollständigen Vergleichen. Kein vollständiger MatMul im getesteten geteilten Graphen. | Tatsächlicher Vitis-AI-Aufruf, numerische Gleichheit, zeitliche Überlappung und Gesamtdauer einschließlich Vorbereitung und Transfers. |

### Vergleichsbasis

[Test52](TEST52.md) baut auf Test49 auf. Der [Vergleich der vier Originalarchive](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50693003382) prüft Test52 zusätzlich gegen Test45, Test48 und Test49. Der [Prüfplan](CASES52.md) trennt Softwarekontrollen und Geräteabnahme. Test46 und Test47 sind getrennt geprüfte Quellstufen. Test48 und Test49 sind eigenständige portable Windows-Bauten. Test50 ist eine Prüfserie auf dem unveränderten Test49-Paket und ein separater Rechenversuch. [Test51](TEST51.md) verifiziert zwei Sequenzen mit geteiltem Präfix in einem Zielbatch. Der Echtsystemtest bleibt zurückgestellt. Die frühere Test45-Fassung und ihre Rezepte bleiben erhalten. Der [Paketvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50688751942) bestätigt die Gleichheit der synthetischen Muse-Zielausgabe und der Nano-Ausgabe mit und ohne MTP über die drei Originalarchive.

## Erhalt bestehender Funktionen

| Arbeitspaket | Implementiert und geprüft | Noch offen |
| --- | --- | --- |
| Wörterbuch und Vorrangregeln | Test46 stellt die gekoppelte und kurze Suche wieder her. Alle sechs Konfigurationen und die zusätzliche Schatten- und Exaktprüfung liefen mit synthetischem Muse-Server gegen direkte Greedy-Ausgabe. | Gleiche Schalter mit echten Flash- und Nano-Köpfen und im Flash-Dualbetrieb prüfen. |
| Regler | Test46 trennt Pausen, Muse-Tiefenwahl, MTP-Fit und [Nano-Zeitwerte](NANO46.md). Test49 ergänzt die Auswahl nach Trefferklasse. Beide Muse-Tiefenregler mit Sampling und die Modellbeobachtung wurden am synthetischen Server ausgeführt. | MTP-Fit mit vollständiger Historie und Nano-Fortsetzungen auf passenden realen Modellen. Vergleich mit identischer Eingabe, Aufwand pro ausgegebenem Token und tatsächlicher Pause. |
| [Kopiertiefe](DEPTH47.md) | Einzelpfade getrennt zuschaltbar. Der reale Index liefert unter vorgegebener Bestätigung Vorschläge bis sieben. [Dualprüfung mit simulierten Zuständen](DUAL49.md) deckt Tiefen 1 bis 7 ab. | Tatsächlich verifizierte Positionen 4 bis 7 bei Flash und Muse beziehungsweise 4 bis 5 bei Nano. Bei explizitem Flash-Dualbetrieb öffnet Test53 den [breiteren Kopierpfad](DUAL52.md), wenn alle Grenzen es erlauben. Der Nachweis mit allen drei realen Modellen steht aus. |
| Diagnose | Ausgeführte Runden pro Quelle und Breite, alle vier TLAR-Vergleiche im Server, Grenzen bis 200.000 Tokens im Hosttest, Lexikon und Phrasen einschließlich Schattenbetrieb. | Vergleich der Fehlerraten und Suchkosten bei freier Sprache, Programmcode, Werkzeugaufrufen und entfernten Kopien. |
| Verifikation | [Hosttests](../verification/analysis49/README.md) für Auswahl, Rücknahme, Kontrollgrenzen und 1,4 Millionen Stichproben der Auswahlfunktion. | Gesamte Sampling-Kette mit Grammatik, echten Logits, Abbruch, Fortsetzung und Ressourcenmessung. |

### Schutz vor erneutem Verlust

1. Jede neue Stufe setzt auf dem zuletzt geprüften Inventar auf. Neue oder geänderte Dateien einzeln erfassen. Der Staging-Schritt bricht bei fehlenden Eltern, falschen Hashes oder zusätzlichen, nicht inventarisierten Änderungen ab.
2. Die alten Prüfungen unverändert mitführen und bei Änderungen gegen den neuen Code ausführen. Neue Sonderfälle als eigene Tests ergänzen. Ein Startmarker reicht nicht. Eine tatsächlich ausgeführte Route und ihr Ergebnis sind getrennt zu belegen.
3. Je Modell den bisherigen Pfad, das archivierte Test45 und den Kandidaten gegenüberstellen. Keine automatische Übernahme einer experimentellen Variante ohne Funktionsgleichheit und messbaren Vorteil. Die Test45-Kompatibilität im neuen Prozess ist ein zusätzlicher Vergleich.
4. Eine neue Standardentscheidung mit Begründung, deaktivierbarer Alternative und Paketkennung festhalten. Ein fehlender Gerätenachweis bleibt offen, auch wenn Windows-Bau und CPU-Kontrollen grün sind.

## 1 · Vom externen Befund zur eigenen Messung

| Referenz | Umsetzung und Entscheidung |
| --- | --- |
| [NAPKIN](https://github.com/mavizao/napkin), Apache 2.0 | Eigenständige Auswahl anhand der Rundenkosten, Zählervorschläge, erneute Proben sowie ein Flash-Experiment mit zwei residenten Köpfen. Kein externer Quellcode, keine Übernahme fremder Leistungszahlen. |
| [llama.cpp #35200](https://github.com/ggml-org/llama.cpp/pull/35200) | Die extern berichteten 31 von 31 angenommenen Einzelvorschlägen blieben selten. Deshalb folgt das Skipgramm nach den bewährten Quellen und bietet genau ein Token an. Rundenanteil und Suchzeit mitmessen. Suffix-Konsens dient als zusätzliche Kontrolle. Die [Zwei-Zweig-Referenz](BRANCH48.md) prüft den Ablauf mit getrennten Aufrufen. |
| [llama.cpp #35260](https://github.com/ggml-org/llama.cpp/issues/35260) | Bei Muse kann das Wiederholen weit entfernter Textstellen die erzielte DFlash-Akzeptanz beeinflussen. Wir schalten den Kopf bei langen Eingaben nicht pauschal ab. Exakte Kopien erhalten Entfernungsgruppen. Unabhängige Coding-Aufgaben und ausdrücklich verlangte Kopien bei gleicher Kontextlänge vergleichen. |
| [Inco Flash Next](https://huggingface.co/incoai/Qwen3.8-Flash-Next-DFlash2-GGUF) und [Konvertierung](https://huggingface.co/skeggsguy/Qwen3.8-Flash-Next-DFlash2-GGUF) | Eigene Zulassung anhand der tatsächlichen GGUFs, Schichteingänge mit Mittelwert der vier Streams, vollständiger nichtkausaler Block, separater Rücknahmezustand. Die Prüfung des realen Zielmodells ist noch offen. |

## 2 · Abnahme nach Modell

Die folgenden Messungen werden je mit demselben Template, Gewichtssatz, Kontext, KV-Format und Ausgabelimit ausgeführt. Greedy-Gleichheit einschließlich Ablehnungen und Fortsetzungen kommt zuerst. Bei Sampling die Verteilung und die Verifikation getrennt prüfen. Für Zeitmessungen mindestens drei Durchgänge in wechselnder Reihenfolge verwenden. Präfixwiederverwendung und Kaltstart getrennt betrachten.

1. **Flash Next** mit Einzel-MTP, DFlash2 und dem Dualversuch gegen direkte Zielausgabe vergleichen. Bei Kopierfehlern den ersten abweichenden Token, Wiederherstellung und QSA-/PLE-Zustand prüfen. Bildhistorien bleiben auf dem etablierten Pfad. Zusätzlichen Arbeitssatz des zweiten Kopfes und die Kosten der SWA-Sicherung messen.
2. **Muse** mit identischen Ausgabelängen erst frei schreiben, dann Text aus 512, 2.048, 2.049, 8.192 und 32.768 Tokens Entfernung wiederholen lassen. Durchgänge mit ausgeschalteter Suche, exakten Treffern, vollständigem Wörterbuch und Beobachtungslauf vergleichen. Den Prefill-Puffer unabhängig zuschalten.
3. **Nano** zuerst ohne MTP den Fall mit 7.359 Tokens auf der Radeon bei 2.048, 4.096 und anschließend 8.192 prüfen. Erst bei stabiler Basis MTP, Teilannahmen und Präfixwiederverwendung vergleichen. F16 und Q8_0 getrennt behandeln. Die experimentellen Test44-HIP-Varianten bleiben einzeln schaltbar.

## 3 · Weiterführende Experimente

| Versuch | Stand und verbleibende Grenze |
| --- | --- |
| [Test44-Prefill](TEST44.md) | Die bisherigen HIP- und Speicheroptionen bleiben enthalten. Der 7.359-Token-Fehler, tatsächliche Kernelaufrufe und Einsparungen im Arbeitssatz bleiben Geräteaufgaben. |
| [DFlash-Gather](GATHER48.md) | Bytegleich auf dem Host, dort langsamer. Ausgeschaltet lassen. |
| [Radix und Checkpoints](PREFIX48.md) | Begrenzter Index über Anfragen im laufenden Prozess. Die Paketprüfung bestätigt die Wiederherstellung bei 2.048 Tokens. [Test52](DISK52.md) ergänzt eigenständige, vollständige Zustände über Neustarts mit eigener Speichergrenze. Einsparungen und Aufwand für große Modelle bleiben zu messen. |
| [Zwei Vorschläge](BRANCH48.md) | Getrennte Referenzaufrufe bestanden. [Test51](TEST51.md) prüfte die gemeinsame Zielverifikation und Zustandsauswahl außerhalb des Servers in 32 Fällen. [Test52](FORK52.md) verbindet zwei echte exakte Treffer mit der Serversteuerung. Gesamtkosten und Geräteparität bleiben zu messen. |
| [Nano-Maske](MASK49.md) und [Q8-Prefill](Q849.md) | Q8_0 mit tatsächlich ausgeführter kompakter Attention und CPU-Greedy-Parität im Test49-Bau bestätigt. Die Positionsmaske blieb auf CPU korrekt aus. Vor Leistungsfreigabe tatsächliche HIP-Auswahl, numerische Gleichheit, Rückfall und Arbeitssatz kontrollieren. |
| [NPU/GPU](TEST50.md) | Projektion mit getrennten GGML-Graphen auf zwei CPU-Instanzen geprüft. [Test52](GRAPH52.md) integriert einen begrenzten Vitis-AI-Pfad mit vollständiger GPU-Gegenrechnung. [Test53](NPU53.md) spart im geteilten Prüfgraphen die betreffenden Spalten ein. Die Ausführung auf der echten NPU bleibt unbestätigt. |

## Vier Arbeitspakete vor der Geräteabnahme

| Aufgabe | Software und Kontrollen | Noch auf dem Gerät nachzuweisen |
| --- | --- | --- |
| Server und Zweige | [Verifikation](FORK52.md) mit echter Auswahl der zweiten Fortsetzung im synthetischen Muse-Server. Erneute Verifikation im Hauptkontext bleibt zwingend. | Kosten und Trefferhäufigkeit je Modell, Rohlogits und Speicher bei abweichenden Kontextparametern. |
| Persistenz | [Vollzustände](DISK52.md) mit Kaltvergleich, Neustart, Unterbrechung und geänderter Eingabe. [Verdrängung](../verification/analysis52/store.py) separat auf Linux geprüft. | Größe und Kosten der vollständigen Zustände mit realen Gewichten und ROCm. |
| Breite Flash-Kopien | [Dualpfad](DUAL52.md) mit Grenzen aller Kontexte und Hostprüfung der Rücknahme. [Prüfprogramm](../verification/analysis52/trio.py) für beide gleichzeitig geladenen Köpfe vorbereitet. | Beide Köpfe zusammen mit echtem Flash-Ziel, Übernahme von Positionen vier bis sieben, Ablehnung, Fortsetzung und Endzeit. |
| NPU/GPU | [Vitis-AI-Anbindung](ORT52.md) und [Graph](GRAPH52.md) mit Gegenrechnung. Der getrennte CPU-Lauf prüft ONNX und die Ablehnung eines fehlenden NPU-Anbieters. | Unterstützte Datentypen und Geräteausführung mit AMD-Laufzeit, Transferkosten, numerische Gleichheit und Leistung. |

Die [Eingaben und Kontrollen](CASES52.md) sind vorab festgeschrieben. Test53 erprobt drei der vier Bereiche automatisch unter Bedingungen. Die persistente Ablage bleibt ausdrücklich zuzuschalten. Eine Leistungsfreigabe steht bei allen vier Punkten aus. Die [Test52-Prüfungen](../verification/analysis52/README.md) halten die früheren Teststufen aktiv.

## Ausgangsplan Test44 · historisch

Die [native Windows-Integration](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50675455757) und [CPU-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50675455805) sind abgeschlossen. Folgende Ziele und Messwerte dienen dem Vergleich mit älteren Ständen.

## Ziele und Ausgangswerte

Drafter und Wörterbuch sind der Kern unserer eigenen Arbeit. Für die Engine-Integration hat Muse Vorrang, Nano läuft parallel. Flash Next dient als Langzeitvergleich für den gemeinsamen Code und als erster Anwendungsfall für die Beiträge an Rulith. Andere Modellfamilien bleiben außerhalb dieser Runde.

| Bereich | Was wir bereits wissen | Woran wir die nächste Runde beurteilen |
| --- | --- | --- |
| Muse Glimmer 1.5 INT4, DFlash-2 | Test42 A12 mit 8.806 frischen Tokens bei 401,29 Token/s. Fünf Antworten im Mittel bei 23,68 Token/s im Decode. | Kurzes Prefill zunächst in Richtung 550–600 Token/s. Den Originalprompt separat gegen A12 messen. Bei freier Ausgabe die Zeit je bestätigtem Token senken. |
| Nano MXFP4, internes MTP | Test42 A15 mit 7.359 Tokens bei 313,89 Token/s. Drei frühere Abbrüche mit Batch 8.192. | Kurzes Prefill über 1.000 Token/s anstreben. Stabilität bei expliziten großen Batches und die Skalierung bis 200K belegen. |
| Flash Next, Q8_0-KV | 129 Antworten bis 152.666 Tokens Endkontext. 41,91 Token/s über den Lauf. Alle exakten Kopien blieben bei höchstens drei Tokens. | Bei gleicher Modellgrenze die Gesamtdauer mit und ohne Wörterbuch sowie mit erweiterten Kopien messen. Text, Bilder und Wiederaufnahme trennen. |

Die Ziele für kurze Eingaben beziehen sich auf 2.048 Tokens. Die Zahlen von Rulith stammen aus anderen Versuchen. Unser weiterführendes Ziel von 1.000–2.000 Token/s für das Prefill bleibt für Muse ein Forschungsziel. Die [Aufwandsrechnung](TEST44_ANALYSE.md) begründet, weshalb dafür voraussichtlich weniger Rechenarbeit pro Token nötig ist. Die [historischen Gerätedaten](TEST42_RESULTS.md) sind Referenzen für die Versuchsauswahl.

## 1 · Vergleichsbasis herstellen

1. Den [Distributionsstand 6e7df911](https://github.com/rulith-dev/rulith-inference/blob/6e7df9112413385732abebf101c7328094e6166d/bootstrap/UPSTREAM.json) mit dem [Engine-Stand e71cd5c6](https://github.com/rulith-dev/llama.cpp/tree/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944) und dem Windows-ROCm-Pin `10.2.0a20260925` separat festschreiben. Die [bisherige Sperrdatei](../source-lock.json), älteren Bauanleitungen und Pakete erhalten.
2. Unverändertes 0.10.0, Test43 und den späteren kombinierten Kandidaten mit denselben Gewichten und Einstellungen vergleichen. Bei 29 überlappenden Dateien gab es 13 Textkonflikte mit 33 Konfliktstellen und zwei eigenständige Fassungen von `nemochonk.cpp`. Die [Dateiliste](../verification/analysis44/overlap.json) leitet die manuelle Zusammenführung. Auch die 15 textuell konfliktfreien Dateien funktional prüfen.
3. Pro Start Engine-Revision, eigene Build-ID, wirksame Schalter, Modell- und KV-Typ, angeforderte und tatsächliche Batchgrößen ausgeben. Ein gemeinsamer Upstream-Hash reicht zur Paketzuordnung nicht aus. Direkte Gewichtsladung, Studio-Schnittstelle, explizite Einstellungen und Flash-Mediengrenzen erhalten.

**Für den Abschluss dieser Etappe** brauchen wir einen reproduzierbaren Referenzbau, geprüfte Quelldateien und je Modell einen kurzen Referenzlauf. Für jede übernommene Optimierung müssen Messpunkte für den tatsächlich verwendeten Pfad und die Rückfallvariante vorhanden sein.

## 2 · Drafter und Wörterbuch erhalten und messen

Die Modellgrenze steuert den Rechenaufwand des Drafters. Exakte Kopien haben eine eigene Grenze, sofern Ausgabeplätze, Restkontext und Rollback-Fenster ausreichen. Null bleibt eine Sperre. Das Zielmodell prüft jedes vorgeschlagene Token. Der [Test43-Vertrag](TEST43_COPY.md) gilt auch nach dem Wechsel der Engine.

| Versuch | Vergleich bei unverändertem Rest | Entscheidung |
| --- | --- | --- |
| Drafter | Ohne Drafter, feste Tiefen 1, 2 und 3, dann Auto bis 3. Muse mit 4 gesondert untersuchen. Modellpausen gegen vollständige Abschaltung messen. | Zeit je ausgegebenem Token, angenommene Positionen, Rundenkosten, fortgeführter Zustand und Qualität. Wörterbuchtreffer dürfen die Modellstatistik nicht verzerren. |
| Exakte Kopien | Bei Modellgrenze 3 zuerst ohne Wörterbuch, dann nur exakte Treffer bis 3, danach Lexikon und Phrasen einzeln ergänzen. | Latenz der ganzen Antwort und Suchkosten bei freier Sprache, Code, Werkzeugaufrufen und Wiederholungen getrennt ausweisen. |
| Längere Kopien | Bei gleichem Modell und gleicher Drafter-Tiefe gekoppelte Kopien gegen bis zu 7 bei Flash und Muse beziehungsweise 5 bei Nano. | Reservierung und tatsächlich geprüfte Positionen ab 4 protokollieren. Teiltreffer, Abbruch, Übernahme des zusätzlichen Ziel-Tokens, Bildgrenzen und Wiederaufnahme prüfen. |
| Langlauf | Flash mit Text, Bildern und bearbeiteten Präfixen. Checkpoint-Auswahl und erneut ausgewertete Tokens bei gleichem Speicherbudget vergleichen. | Prefill, Bildzeiten, belegter Speicher, gespeicherte Bytes und Wartezeiten getrennt zählen. Den bestehenden QSA-Pfad als Kontrolle bewahren. |

Der [Flash-Lauf](TEST44_FLASH.md) belegt die Nutzung des Wörterbuchs bis Tiefe 3. Für längere Kopien fehlen Gerätedaten. Die vier [TLAR-Varianten](TEST40_TLAR.md) bleiben bis zu einem belastbaren Vergleich im Beobachtungsmodus.

## 3 · Prefill und RAM parallel verbessern

### Muse zuerst

- Den breiten BLAS-Pfad von 0.10.0 gegen MMQ und die lokale Attention separat prüfen. Bei geeigneten Q4_K-Matrizen die FP16-Erweiterung nur vorübergehend halten. Die bestehende Modellquantisierung beibehalten.
- Explizite logische und physische Batchgrößen erhalten. Bei 4.096 oder 8.192 Tokens nur geeignete Matrixprodukte entlang der Tokenachse in Stücke bis 2.048 teilen. Reststücke, letzte Schicht, kleine Verifikationsbreiten und Konflikte mit vorhandenen Kernelvarianten einzeln prüfen.
- Zuerst die globale kausale Maske für eine Textsequenz durch Positionsdaten ersetzen. Die lokale Maske als Kontrolle erhalten. Im A12-Szenario erklären beide dichten Masken rechnerisch 4.192 von 4.784,42 MiB Host-Rechenpuffer. Eine echte Ersparnis erfordert auch eine angepasste Graphreservierung. Speicher für DFlash, Checkpoints, Arbeitssatz und Dateizugriffe getrennt messen. Die Ursache der SSD-Aktivität ist offen.

### Nano parallel

1. Den Absturz unabhängig von Sparse Attention untersuchen. Mit 7.359 Tokens ohne MTP bei 2.048, 4.096 und 8.192 die letzte erfolgreiche GPU-Operation und die fehlerhafte Form bestimmen. Den alten Residualpfad gezielt mit den neuen HC-Kerneln vergleichen. Diagnose mit Synchronisation getrennt messen. Die Test43-Begrenzung ist eine Zwischenlösung.
2. Nach stabiler Referenz die MXFP4-Experten, QKV-Projektionen, Faltung und DeltaProduct-Schritte getrennt testen. Danach MTP, Rücknahme und Fortsetzung wieder einschalten. Eine neue Implementierung darf explizite Batches nicht stillschweigend verkleinern.
3. Für längere Kontexte die [Nano-Versuchsreihe](TEST44_SPARSE.md) durchführen. Die Änderung aus #35176 braucht im Rulith-Zweig einen passenden HIP-Pfad. Den vorhandenen direkten Gather für kurze Prüfungen bewahren. F16 zuerst prüfen, Q8_0 separat qualifizieren.
4. Eine kompakte Maske für Nano muss bereits bei der Indexauswahl korrekt sein. Den Indexer, Top-k, sichtbare Positionen und Attention gemeinsam prüfen. Die dichte Rückfallvariante bleibt für ungeprüfte Fälle verfügbar.

## 4 · Entscheidung über Testpaket und PRs

| Prüfung | Mindestnachweis für die jeweilige Aussage |
| --- | --- |
| Funktion | Greedy-Vergleich ohne Draft, dann mit Draft. Bei numerisch veränderten Kerneln Logits, erste Abweichung und Qualitätswirkung dokumentieren. Sampling separat auf korrekte Verifikation, Ablehnung und Rücknahme testen. |
| Messung | Gleiche Modell- und Kopf-Hashes, Template, Sampling, Ausgabelimit, Slot, KV-Typen und Geräteprofil. Erst Kaltstart, dann warme Läufe und Präfixwiederverwendung. Mindestens drei Wiederholungen in wechselnder Reihenfolge, Median und Streuung. |
| Kontext | Ein Slot bei 262.144 konfigurierten Plätzen. 2.048 frische Tokens, Originalprompts, dann ungefähr 8K, 32K, 100K und 200K tatsächlich belegt. Lange Texte mit und ohne Bilder, exakte Wiederholungen und freie Antworten trennen. |
| Geschwindigkeit | Zeit bis zum ersten Token, Prefill je neuem Token, Decode ab dem zweiten Token, gesamte Antwortzeit und Prozessspeicher melden. Auswahl im Graphen und tatsächlichen HIP-Aufruf belegen. Bei unklarer Parität oder fehlendem Nettogewinn den bewährten Pfad beibehalten. |
| Auslieferung | Windows-x64-HIP neu bauen. Vollständiges portables ZIP mit `hip/` und benachbartem `.kpack/`, Abhängigkeiten, Lizenzhinweisen und Prüfsummen unabhängig prüfen. Kein eingefrorenes DeepSeek-Paket. Studio- und Gerätetests getrennt vom Bau ausweisen. |
| Rückgabe an Rulith | [Beitragsplan](../contrib/rulith/README.md) mit eng begrenzten Änderungen, Vergleichsmessungen, Negativtests und Herkunft. Die fremden Sparse-PRs bleiben als Vorarbeiten gekennzeichnet. |

