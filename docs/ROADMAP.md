# Gesamtroadmap · Nano auf der Radeon 8060S

**25.12.2026 · Test74 im Feld ausgewertet, Test75 geplant** · [Start](START_HERE.md) · [Test74](TEST74.md) · [Crucible im Detail](CRUCIBLE75.md) · [Offline-Prüfung](../verification/analysis75/README.md) · [Messprotokoll](BENCHMARK_PROTOCOL.md)

## Nächste Entscheidungen

**[Test74 Fast](FIELD74.md) ist im Feld belegt.** Test75 bekommt einzeln vergleichbare Versuche für kurze Zielprüfungen, die W2-Gewichtszugriffe und die vollen Prefill-Blöcke. Der bekannte Windows-Einbruch von Gufo belegt keine entsprechende Ursache in Rulith. Die 49 Aufgaben aus [COVERAGE73](COVERAGE73.md) bleiben erhalten. Die folgende Reihenfolge ersetzt die Prioritäten im historischen Teil.

[Letzte eigene Messung](FIELD74.md) mit einem Slot und Nano UD-Q4_K_XL. 32,99 Folgetokens/s im langen Kontext und 1.031,48 frische Positionen/s im Mischfall. Die nächsten Orientierungspunkte sind 35 und 1.100. Bei festem Ertrag fehlen 3,32 ms je Prüfung bzw. 6,84 s auf den ganzen Prompt. Langfristig 50–70 Folgetokens/s im langen Verlauf anstreben. Die getrennten Forschungsziele P6 behalten. Erster Erfolg ist eine reproduzierbare Verbesserung bei unverändert korrekten Ergebnissen.

### Was in die nächste Runde gehört

| Reihenfolge | Aufgabe | Ergebnis, das die nächste Entscheidung trägt |
|---|---|---|
| 1 · A1, R0, Z2 | [Test74](TEST74.md) Fast und Base, danach nur bei Bedarf Markers und Timing | 35 Wiederholungen im Zielzeitfenster belegt. Gleiche Last und vollständige Aufgaben im Paar prüfen. Query, Marker und Auslesen getrennt bewerten. Die Wirkung bleibt offen |
| 2 · A2, A3, E0 | [Windows-Wartepfade](CRUCIBLE75.md#windows-hip) und Belegungsdaten ergänzen | Die ersten beiden Prüfungen nach Breitenwechsel separat erfassen. Graphaufbau, Capture und Replay unterscheiden. Im Fast-Lauf nur günstige Zähler. In der Diagnose tatsächliche Poll-/DMA-Wege, Ausweichgründe, W1/W2 getrennt, Gruppen nach Q8-Rundung und Trefferzahl. Keine pauschale Queue-Vorgabe |
| 3 · G1, E1, E2 | Bestehende QKV-Kontrolle und [späte W2-Ladung](CRUCIBLE75.md#decode) bei 2–4 Zeilen getrennt prüfen | QKV72 einzeln gegen aktuelle Projektion, W1 unverändert als Kontrolle. W2 zuerst im isolierten HIP-Versuch, nur bei bitgleichen Ergebnissen und messbarem Gewinn in ein abschaltbares Profil. Bei fehlenden Einsparungen keine Umsortierung des Modells |
| 4 · P0–P2, E0 | [2.048er-Prefill](CRUCIBLE75.md#prefill) nach Tiefe vermessen, 48/96 gegen 96/192 testen | Check mit langen und kurzen Listen, dann Vergleich ohne Marker. Je nach dominantem Anteil genau einen Kandidaten aus gemeinsamer Gewichtedekodierung, Integer-Dot4 bei leeren Gruppen oder BF16-QKV-Registeranordnung auswählen |
| 5 · I0–I4 | Index-, Top-K-, Gather- und Attention-Zeit samt effektiven Spalten erheben | Steigt die Auswahlzeit im mittleren Kontext, Registervariante bis 32.768 isolieren. Bei Steigung erst jenseits davon lange Zeilen und die vorhandene Teilung prüfen. Kein pauschales Ersetzen des Indexwegs |
| 6 · A0, L4, Z3 | [Folgeanfragen](CRUCIBLE75.md#folgeanfragen-und-vorschläge) mit Werkzeugen, Denkspur und Bildern, Cache an/aus, Abbruch und Neustart | Verlorene alte Positionen und Zeit bis zum ersten sichtbaren Ergebnis. Die vorhandene Token-Wiederverwendung prüfen, bevor eigene Markierungen erwogen werden |
| 7 · R1, L2, Z1–Z3 | Offene Test73-Entscheidungen und Integration | Sechs Änderungen bei COPY73 und keine eigene Umwahl bei MTP73 im langen Lauf. Auslösende Fälle gezielt prüfen und Ertrag gegen Wechselkosten rechnen. Gewonnene Einzelvarianten gemeinsam nachprüfen und den Rückweg bis zum alten Paket testen |

**Umfang.** Messbarkeit, Kontrollen, der W2-Einzelversuch und Folgeturn-Regressionen können unabhängig vorbereitet werden. Prefill-Kandidaten nach belegtem Engpass auswählen. Eine verworfene Variante bleibt als dokumentierter Befund erhalten. Weder der Start der Offline-Arbeiten noch die Auswertung setzt sechs manuelle Nutzerläufe voraus. Die vollständige Paarserie ist die Hürde für die Übernahme als Standard. Geplante Test75-Schalter sind noch nicht verfügbar.

**Messpriorität aus Test74.** 126,67 s von 178,85 s im langen Decode entfallen auf Zielaufrufe mit 2–4 Zeilen. Die Mediane bewegen sich gegenüber Test71 um weniger als 0,3 ms. In 194 von 198 geeigneten Folgen kostet der erste Aufruf nach dem Breitenwechsel mehr als der dritte. Die [Modellrechnung](FIELD74.md) für diese Folgen ergibt nur 33,50/s. Stabile Aufrufe bleiben deshalb der Haupthebel. Beim Prefill sind 45/48 volle Blöcke schneller, ihr Zeitanteil bleibt bei 73 %.

### Was die Entscheidung ändern würde

- **G2, G3, P4 und M0.** Frühes Routing, ausstehende Arbeitswellen und spekulative Vorbereitung nur nach Beleg für ungenutzte Kapazität, sichere Pufferlebensdauer und tatsächliche Parallelität. Keine gegenseitig wartenden GDP-Arbeitsgruppen ohne Fortschrittsgarantie. Erst Füllanteil und Zustandssicherung prüfen.
- **P3, P5, P6 und M1.** Bildgrenzen, BF16 mit FP32-Summen, Kontext, Offload und Speicherschutz erhalten. 4.096 nur als eigener Vergleich bei ausreichender Reserve. Kein pauschales 16K, keine zusätzliche Modellkopie und keine veränderte Bildarithmetik. Langkontext, kalten Text und Mischfälle getrennt bewerten.
- **D0–D5 und H0–H1.** Beim kompakten Entwurf zuerst den Kopf und den synchronen Abruf aufschlüsseln. Vollständiges Zielprodukt und wirksame Sampler bleiben Referenz. Auswahl über Schranken nur nach unabhängigem Nachweis je Format. Dichte CPU-Ranglisten und JIT nach dem geringen Feldnutzen zurückstellen.
- **L1, L3 und R2–R5.** Lange Treffer, Mischvorschläge, Abbruch und Korrekturen erhalten. Veraltete oder nie wiedergetroffene Übergänge getrennt zählen. Ertrag nach Zielzeit bewerten. Größere Bäume und längere Vorschläge erst bei nachgewiesenem Zusatznutzen.
- **F0–F3.** DFlash2 benötigt weiterhin passende Gewichte, Tokenizer, Historie, Ressourcen und Rücknahme. Reasoning und Werkzeuglast gesondert vergleichen. Kein automatischer Wechsel aus Fremdbenchmarks.

### Übergabe und spätere Beiträge

Ein eigenständig entpackbares Studio-Paket mit `hip` und benachbartem `.kpack`, erst nach nativem Build, bestandenen Kontrollen und dokumentierten offenen Geräteprüfungen. Nano-spezifische Pfade dürfen Flash Next, andere Modelle, Vision, Nutzeroptionen, Direct Read und vorhandene Slots nicht verändern. Test74 als Rückweg behalten. Bei späteren Rulith-Beiträgen Messlogik, Korrektheit, Windows-Verhalten, Experimente an Kerneln sowie Wörterbuch und MTP jeweils mit eigener Referenz trennen. Keine externen PRs vor gemeinsamer Entscheidung. OwnGufo bleibt separat.

## Stand vor der Crucible-Analyse

**25.12.2026 · Test74** · [Start](START_HERE.md) · [Versuchsaufbau](TEST74.md) · [49 bestehende Aufgaben](COVERAGE73.md) · [Messprotokoll](BENCHMARK_PROTOCOL.md)

### Ursprünglicher Test74-Plan

1. **A1 und R0.** Test74 Fast durchgehend messen. Erst den tatsächlich ausgeführten Pfad und abgeschlossene Aufgaben nachweisen. Eine passende Host-Zuordnung verhindert die Verwechslung kurzer Promptreste mit Decode. Bei fehlenden Treffern zuerst Wiederverwendung, tatsächliche GDP-Fusion, Zeilen und geerbte Einstellungen klären.
2. **Windows HIP.** Test74-Base gegen Fast. Erst dann die Kosten der Instrumentierung mit Base gegen Markers sowie Markers gegen Timing trennen. Der [Feldprüfer](../verification/test74/field74.py) vergleicht nur passende Paare. Bei mehr Fehlern, schlechterer Qualität oder fehlendem reproduzierbarem Gewinn die Abfrage nicht als Standard übernehmen.
3. **Leistung.** Orientierungswerte bleiben 35 Folgetokens/s im längeren Verlauf und 1.100 frische Positionen/s im Mischfall. Die Abweichung zu [Test71](FIELD71.md) separat ausweisen. Anschließend die [offenen Geräteprüfungen aus Test73](TEST73.md) für G1, R1 und L2 mit jeweils einer geänderten Einstellung abschließen.
4. **Spätere Beiträge.** Für Rulith Wirkung und Tests für jede Änderung einzeln dokumentieren. Zuerst reproduzierbare Messung und Korrektheit, dann gegebenenfalls das Windows-Verhalten, anschließend QKV, Wörterbuch und MTP jeweils mit eigener Vergleichsbasis. Entgegenstehende Ergebnisse erhalten. Kein externer PR vor der gemeinsamen Entscheidung. OwnGufo getrennt fortsetzen.

## Grundlage aus Test73

Der folgende Messplan dokumentiert den Ausgangspunkt. Test74 setzt den Versuch im aufrufenden Thread um. Für Studio im adaptiven Modus gilt der automatische Seed aus dem [aktuellen Protokoll](BENCHMARK_PROTOCOL.md). Eine feste Zufallsfolge gehört in einen separaten Paritätstest mit nachgewiesenem Pfad. Die Startanleitung des Vorgängers ist [auf test73-strix](https://github.com/Griggelor/Qwen4-Rulith/blob/test73-strix/docs/START_HERE.md) erhalten.

### HIP unter Windows · 24.12.2026

**Ausgangslage.** In [Strata #11268](https://github.com/Niko1221/Strata/pull/11268) folgt die Statusabfrage im Hilfsthread direkt auf den erfolgreichen Graphstart. Der [Rulith-Basiscode](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/ggml-cuda.cu#L8313-L8317) startet den Graphen direkt. Einen identischen 2-ms-Timer auf der 8060S haben wir nicht nachgewiesen. Das Warten auf die Expertenrouten in Gufo 0.45 ist ein eigener Vorgang.

- [Test71](FIELD71.md) enthält im langen Abschnitt 4.181 Folgeschritte bei 2.177 Prüfungen in 129,215 s. Ein einmaliger Wegfall von 2 ms je Prüfung würde rechnerisch 32,36 auf 33,49 Tokens/s heben. Für 50 Tokens/s wären bei gleichem Ertrag rund 20,94 ms je Prüfung nötig. Kein gemessener Gewinn.
- Bei 31 von 31 zuordenbaren Zielmessungen mit vergleichbaren Nachbarn lag das Host-Zeitfenster über dem Median der ungemessenen Aufrufe, der Median des Abstands beträgt 3,10 ms. Gleiche Anfrage und Zeilenzahl, höchstens 30 Runden Abstand und mindestens fünf Kontrollen. [Auswertung und Alternativfenster](https://github.com/Griggelor/OwnGufo/blob/8c47bfb6c4d3a67ac13ee9fa40d4557b3c52f33e/integrations/stock-studio/ROADMAP.md#nachrechnung-aus-dem-test71-feldlauf). Auswahl, Aufwärmen und [synchrones Auslesen](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/ggml-cuda.cu#L3196-L3217) können die Differenz beeinflussen.

**Messplan.** Vor dem Versuch den tatsächlich gebauten Replay-Pfad im gepatchten Stand prüfen. Erst ohne GPU-Zeitstempel und ohne synchrones Rücklesen messen. In separaten Diagnosevarianten die Kosten für Marker, Auslesen und Protokollierung trennen. Im selben Build auf Windows HIP die unveränderte Ausführung gegen genau eine optionale `hipStreamQuery` auf demselben Stream unmittelbar nach erfolgreichem Graph-Replay des Zielmodells vergleichen. Kein zusätzliches blockierendes Warten. Erfolg und `hipErrorNotReady` getrennt zählen, andere Fehler melden. Erfassung, direkter Start ohne Graph und Ausweichpfade müssen unbeeinflusst bleiben. Replays, wirksame Abfragen und die nächste Synchronisation oder Kopie ausweisen.

**Übernahme nur nach Geräteprüfung.** Mindestens drei wechselnde Paare mit gleichem Prompt, Seed, Präfixzustand, Kontext, Sampler, Draftverfahren und Leistungsprofil. Kalte und warme Durchläufe trennen. Median und Streuung für Zeit je Prüfung, Folgetokens/s und Gesamtdauer vergleichen. Akzeptanz, Ausgabelänge, gleiche Tokenfolge im Paritätstest, Bildreihenfolge und Werkzeugergebnis, Host-CPU, Speicher und Abbruch prüfen. Ohne tatsächlichen Replay oder messbaren Vorteil keine Aktivierung als Standard.

### Bestehende Geräteprüfungen für Test73

1. **Fast im Feld beobachten.** Der Test72-Gerätelauf fehlt. Das neue Archiv liefert Test72 Fast als Vergleich im selben Build. [Startparameter](START_HERE.md), tatsächlichen Direct-Read-Modus, Slot-Rückkehr, Bilder, Werkzeuge und das vollständige Log prüfen. Als Orientierung bleiben 35 Folgetokens/s im langen Kontext und 1.100 neue Positionen/s im Mischfall. Keine Hochrechnung aus den CPU-Proben.
2. **G1 einzeln entscheiden.** GDP73 begrenzt das Ausrollen der Schleife. [Statische Auswertung](../verification/test73/gfx1151.md) und [Check](BENCHMARK_PROTOCOL.md) auseinanderhalten. Bei Parität zunächst Test73-QKV72 gegen Fast. Geräteeinsatz in den häufigen Formen 2–4, Treffer je Form, Graphaufnahme, Replay und konsistente Gesamtdauer belegen. Bei fehlendem Vorteil die schnellere bestätigte Kontrolle beibehalten.
3. **R1 und L2 getrennt beurteilen.** [Windows](../verification/test73/probe73.md) erreicht 30 reguläre Kopiervergleiche und drei Umwahlen in einer eigens konstruierten Aufgabe. Prüfen, ob die geringere Zahl von Fünferproben die Reaktion bei steigender Qualität verzögert. Erst Test73-Copy72, dann bei beobachteter Umwahl Test73-MTP72. 24 Paarvergleiche ohne Wechsel in der Mischserie belegen keine Beschleunigung. Fehlende Abdeckung von fehlendem Vorteil unterscheiden.
4. **Weiter nach Anteil und Nachweis.** E0–E2 und P2 mit den vorhandenen Belegungsdaten für beide Expertenprodukte und das optionale Gitter entscheiden. Bei dominantem Zielaufruf danach G2 isoliert mit Ereignissen und Pufferlebensdauer. Vor D1/H0 zuerst den Kopfanteil und die Reserve prüfen. Für I2/I3 fehlen die Grenzformen ab 131.073, für größere Blöcke die Speicher- und Bildnachweise. Keine Abnahme ohne korrekte Folgeausgabe.

## Archiv der Entscheidungen zu Test72

**24.12.2026 · Test72 für den ersten Geräteversuch** · [Paket](PORTABLE.md) · [Änderungen](TEST72.md) · [Stand der 49 Arbeitspakete](COVERAGE72.md) · [Test71 als Referenz](FIELD71.md)

1. **Erster Fast-Lauf.** [Kurzer Chat und Bildverlauf](START_HERE.md) im selben Prozess. Serverkennung, geerbte Optionen, Ladeparameter, richtige Bildfolge, Werkzeugergebnis und Slot-Rückkehr prüfen. Schrittzähler und ausgeschlossene Fenster der beiden Auswerter abgleichen.
2. **Geräteparität vor Übernahme.** GDP72 bei 2–4 Zeilen gegen GDP70 und Einzelprodukte. Kontrollformen 1/5/6. W1/W2 getrennt, Restblock und 2.048er-Gitter einschließlich aller Listeneinträge. Check ohne Graphen. Aufnahme und Replay anschließend mit gleichen Präfixen und Folgezuständen prüfen.
3. **Einzelkosten vor Kombination.** Kürzere Zielzeit und Nettozeit je korrekter Aufgabe ermitteln. Die extra Belegungsprüfung in Check beeinflusst die Zeit. Für den Leistungsvergleich Fast ohne Check verwenden. Vergleichsregeln und Rückwege stehen im [Prüfprotokoll](BENCHMARK_PROTOCOL.md). 35 Folgetokens/s im langen Kontext und 1.100 neue Positionen/s im Mischfall bleiben Orientierungspunkte.
4. **Entscheidung nach Befund.** Teure Doppelzeilen bei fehlendem Gewinn deaktivieren. Bei ungenügender Datenbasis für 2/3/5 oder die Breitenwahl zunächst die Probenabdeckung messen. G2, D1/H0, 4.096er-Blöcke und echte Parallelität erst nach den unten beschriebenen Nachweisen. Ein Kandidat mit abweichenden Ergebnissen bleibt gesperrt.

## Ausgangsplan von Test72 vor der Umsetzung

| Aufgabe | Test71 Fast | Nächste Entscheidung |
|---|---|---|
| Prefill mit neun Bildern | 113.322 neue Positionen in 111,010 s, 1.020,83/s. Alle 48 vollen Blöcke schneller als in Test69 | 81,195 s in Vollblöcken. Expertenbelegung und tiefe Präfixe zuerst untersuchen. Bild- und Restzeiten gesondert absichern. |
| Ausgabe im langen Verlauf | 4.181 Schritte in 129,215 s, 32,36/s. 59,35 ms und 1,921 Schritte je Prüfung | 77,17 % Zielzeit. Zuerst gemeinsame QKV-Projektion und Experten für die häufigen Formen, parallel Ertrag der Vorschlagswahl. |
| Kurzer Kontext | 38,64/s, 211 von 220 langen Kopiervorschlägen übernommen | Fünferketten samt Bonus erhalten. Kontrollfälle mit Textänderung, Schleife und Abbruch hinzufügen. |
| Langer Verlauf mit Werkzeugen | 376 Kopiertokens, darunter 22 aus gemischten Ketten. Zehn serverseitig freigegebene Aufrufe | Kurze Fünferkopien kosten 35,06 ms pro Schritt, Zweierkopien 28,00 ms. Selektionsverzerrung mit kontrollierten Entscheidungen prüfen. Werkzeugwirkung gesondert feststellen. |

**Größenordnung.** Für 2.000 neue Positionen/s im Mischfall stehen 56,661 s zur Verfügung. Bleiben die übrigen Kosten gleich, dürfen die 48 vollen Blöcke nur 26,846 s bzw. 559 ms je Block beanspruchen. Der Mittelwert liegt bei 1.692 ms. Für 50 bzw. 70 Folgetokens/s im langen Verlauf müssten bei gleichem Ertrag die Kosten je Prüfung einschließlich Nebenarbeit auf 38,41 bzw. 27,44 ms sinken. Selbst ein kostenloser Vorlauf ergäbe nur 38,47/s. Ein einzelner kleinerer GPU-Kernel kann diese Lücke kaum schließen.

**Rechenbeispiel für die Planung.** 2,25 Schritte je Prüfung bei 45 ms ergeben 50/s. Gegenüber Test71 wären das etwa 17 % mehr Ertrag und 24 % weniger Zeit je Prüfung. Das ist eine mögliche Aufteilung des Ziels. Als erste Orientierung für Test72 dienen 35/s im langen Verlauf und 1.100/s im Mischfall. Die Übernahme einzelner Änderungen richtet sich nach reproduzierbarem Nettogewinn und Korrektheit. Die Orientierungswerte sind keine Prognose.

## Test72 · Reihenfolge der Optimierung

### 1. Messgrundlage und Referenz sichern · A0–A3, R0, Z1/Z2

- Vom dokumentierten Test71-Stand abzweigen. Die [Test71-Binärdateien](PORTABLE.md) als Rückweg erhalten. Eine Test72-Referenz im gleichen Build muss die Test71-Fast-Pfade nachweislich erreichen. Der Ordner `Test71-Base` wählt das Profil von Test70 und ist dafür ungeeignet.
- Die [Sitzungsprüfung](../verification/analysis71/session.py) mit vollständigen Einzelrunden als Diagnose weiterführen. Den Nenner jeder Tabelle, Zahl der Kalibrierungen, ausgeschlossene Antworten und nicht zugeordnete Graphen ausgeben. Kalibrierung, Check, Schattenmessung und unbeeinflusste Zeitläufe getrennt kennzeichnen. Keine Gleichsetzung von Stopptoken, verifiziertem Schritt und versandtem Token.
- Zielzeilen 1–6, Trefferlänge, Quelle, Tiefe, direkte Ausführung, Graphaufnahme, Replay und Rückfall gemeinsam protokollieren. Stichproben über die Präfixtiefe verteilen. Pro Pfad Zähler für Zulassung, tatsächlich eingereihte und zeitlich zugeordnete Arbeit. Keine Inhalte, Token-IDs oder zusätzlichen Synchronisationen im normalen Fast-Lauf. Die doppelte Übergabe von `--load-mode` und die wirksame Direct-Read-Auswahl im Starter untersuchen.

### 2. Häufigste Zielrechnung beschleunigen · G1, E0–E2, I1/I4

2.046 der 2.177 langen Prüfungen haben zwei bis vier Zielzeilen. Ihre Zeitfenster ergeben zusammen 90,08 s. In der Stichprobe entfallen 44,88 % der Zielgraphzeit auf dichte Produkte und 28,01 % auf Experten. Zuerst auf diesen Formen messen.

- **G1.** Die [GDP70-Projektion](../verification/test70/hip70.py) verarbeitet bereits alle Tokens einer kleinen Gruppe. Im erzeugten gfx1151-Code prüfen, welche Gewichts- und Aktivierungsladevorgänge tatsächlich wiederholt werden. Als ersten Kandidaten je Wave32 zwei benachbarte Q8_0-Ausgabezeilen mit gemeinsamer Q8_1-Aktivierung und getrennten Akkumulatoren testen. 2.112 statt 4.224 Gruppen bei vier Waves. Bandgrenzen 3.072, 12.288 und 16.896 erhalten. Reduktionsreihenfolge, Skalen, Strides und vollständige Ergebniszeilen beibehalten.
- **Gegenprobe.** Gleiche Eingabe gegen GDP70 und drei getrennte Projektionen. Kontrollformen 1/5/6, explizite Vorgaben, unpassende Strides und Parallelmodus. Register, Auslagerungen, aktive Waves, Zeit für das gesamte QKV-Intervall und für den ganzen Schritt messen. Bei Registerdruck oder fehlendem Nettogewinn zum bisherigen Weg zurück. `3072/3072` kann die ganze Fusion enthalten.
- **Experten.** Für W1 und W2 getrennt Zahl verschiedener Experten, Mehrfachtreffer, tatsächlich belegte Gruppen und Datenwiederverwendung ausweisen. Die bisherige Paarung gegen die vorherige und native Implementierung prüfen. Nur bei nachgewiesener Unterauslastung die Gruppierung nach Trefferzahl ändern. Die sechs Zeilen langer Kopien gesondert vermessen. Eine Erweiterung über vier Zeilen braucht einen eigenen Nachweis für Slotgrenzen, Gruppengröße, temporären Speicher und Rücknahme.
- **Nächster großer Versuch.** Falls die günstigen Änderungen den Zielaufruf kaum verkürzen, G2 mit frühem Router und Latent-down isoliert am GPU-Graphen erproben. Eigene Eingangskopie, Ereignisabhängigkeiten, Pufferlebensdauer, Abbruch, Aufnahme und Replay vor dem ersten Zeitvergleich prüfen. Parallelität nur bei nachweislich kürzerer Wartezeit übernehmen.

### 3. Die passende Kopierlänge auswählen · L1/L2, R1/R2/R5

- Lange Treffer ab acht übereinstimmenden Tokens, sichere Fortsetzungsfenster, Konsenssuche und die bestehende Rücknahme erhalten. Die 34 gespeicherten Korrekturen wurden im Feld nie wieder benötigt. Die Lebensdauer von 96 Tokens und die lokale Bindung bleiben vorerst bestehen. Zunächst getrennt zählen, wie oft eine exakte Fehlstelle vor Ablauf, nach Ablauf oder an einer Barriere erneut auftritt. Keine ungeprüfte Übernahme über Medien-, Rollen- oder Auftragsgrenzen.
- Der [bestehende Regler](../verification/test70/yield70.inc) kürzt bereits auf zwei. Bei Treffern mit vier bis sieben Tokens zusätzlich die Dreieroption prüfen. Zwei und drei Vorschläge ergeben drei bzw. vier Zielzeilen und passen in die schnellen GPU-Pfade. Fünf Vorschläge ergeben sechs Zielzeilen. In den 77 schwachen Fünferrunden lieferten Position vier und fünf nur zehn weitere Tokens. Der Ertrag der starken Fünferangebote bleibt separat.
- Je Kontextband und Trefferklasse die Kosten der gesamten Runde durch die erwarteten Schritte teilen. Schritte ergeben sich aus eins plus der Summe der Wahrscheinlichkeiten, die jeweilige Präfixposition zu erreichen. Nur tatsächlich angebotene Positionen bewerten. Bei wenigen Beobachtungen zur Test71-Entscheidung zurückkehren, mit begrenzten Vergleichsproben und Mindestvorteil gegen häufiges Umschalten. Fünferangebote, Kürzung und den zulässigen MTP-Ausweichweg getrennt messen. Der bisherige Verifizierer bleibt allein zuständig.
- Kontrollläufe mit Wörterbuch aus, Test71-Regel und neuer Regel auf denselben Aufgaben automatisieren. Die Häufigkeit des Mischwegs (35 Runden) rechtfertigt einen gezielten Versuch nach einem bestätigbaren MTP-Präfix. Erst bei steigender Ausbeute und sinkender Gesamtdauer ausweiten. Korrekturtabelle, Konsens und gemischte Präfixe niemals doppelt zählen.

### 4. MTP und Entwurfskopf · D0–D3, H0, L2/L3

- Reine MTP-Runden verbrauchen im langen Abschnitt 109,53 s inklusive Zielprüfung. Breite zwei ist dort mit 30,42 ms je Schritt günstiger als eins (32,11) und drei (31,35). Im kurzen Chat liegt eins vorne. Feste Breiten 1/2/3 für kontrollierte Referenzen, danach die automatische Wahl je Kontextband gegen dieselben Aufgaben prüfen. Der Zeitregler bleibt bei adaptiven Messungen im zulässigen automatischen Seed-Modus.
- Alle 3.901 Draft-Zeilen waren kompakt. Keine weitere SIMD-Optimierung dichter Zeilen in dieser Runde. Das volle Kopfprodukt getrennt vom Warten und Abruf messen. D1/H0 zuerst als isolierten Schattenversuch gegen den vollständigen Q8_0-Kopf bewerten. Aufbau, Speicher, Filterabdeckung, Nachrechnung, tatsächliche Datenbewegung und Amortisation dokumentieren. Keine zusätzlichen RNG-Ziehungen im Schatten. Keine approximative Zielauswahl. Der vollständige Zielpfad und die korrekte Vorschlagsverteilung einschließlich Ablehnung bleiben verbindlich.
- L3 erst nach messbarem Aufwand der Zustandsnachführung priorisieren. Die vertagten Hidden-Abrufe allein kosten im gesamten Lauf unter einer Millisekunde. Bei jeder Änderung alle akzeptierten Präfixlängen, Rewind, Medien und Folgeschritte gegen vollständige Neuberechnung prüfen.

### 5. Volle Prefill-Blöcke und Tiefe · P0–P5, I0–I4, E0

- P1/P2 sind in vollen Blöcken nachgewiesen. Zuerst die beiden Wege einzeln gegen ihre bisherigen Referenzen schalten. In sechs Vollblockstichproben entfallen im Mittel 472 ms auf die Expertengruppe und 180 ms auf direkte QKV-Ausgabe. Für P2 die Zahl voller und kurzer Kacheln, belegte Zeilen und die Zeit am Ende jeder W1/W2-Liste erfassen. Bei nachgewiesener ungleicher Auslastung 48/96 Gruppen gegen beispielsweise 96/192 testen. Mehr Gruppen können Leerlauf erhöhen. Maßgeblich ist die volle Blockzeit samt Nachführung.
- P1 bei 2.048 und Resten wie 1.905 isolieren. Speicherzugriffe und Register der direkten Ausgabe prüfen. Nach Tiefe 0/32k/64k/96k die Anteile von Attention, Index, GDN, Experten und Übergaben erfassen. Bei +21,45 % von erstem zu letztem Medianband den verursachenden Anteil bestimmen. I2 braucht einen eigenen Übergangstest bei 131.071/131.072/131.073 Spalten.
- P3 mit zwei gleichen Textresten ohne Präfixtreffer separat kalibrieren. Erst nach geprüften Puffergrenzen und Speicherreserve 4.096/4.096 mit 2.048/2.048 vergleichen. Alle Positionen und Checkpoints prüfen. P4 nur bei belegter freier Kapazität. Für den Standardlauf bleibt 2.048/2.048 gesetzt.
- P5 mit neun Bildern und zwei zusätzlichen Bildbatches nachstellen. IM2COL-Gerätewahl, Flash-Attention-Hinweis des Projektors, Bildreihenfolge und Antwortinhalt prüfen. BF16 mit FP32-Akkumulation und sichtbare Sicherung erhalten.

## Prüfung und Auslieferung von Test72

1. **Interne Schleife.** Historische CPU- und Windows-HTTP-Tests, neue Grenzfälle für kurze Treffer und alle Ablehnungspositionen. Gezielte Störungen bei Tokenfolge, Quellzählung, Medienwechsel, Abbruch und Wiederanlauf. Build, Abhängigkeiten, gfx1151-Code, Paketrekonstruktion und Start aus frisch entpacktem Archiv prüfen.
2. **Geräteprüfung.** Bitvergleich der zu ersetzenden Ergebnisse mit abgeschalteten Graphen. Danach Aufnahme und Replay bei identischen Präfixen samt Folgezustand, Sampling und gültigem Rückfall prüfen. Grenzen, unvollständige Messungen und Abweichungen sperren die betroffene Freigabe. Keine Zeitwertung aus diesem Modus.
3. **Erster Zielversuch.** Ein vollständiges Studio-Paket, ein Fast-Log. Kurze bekannte Passage und leichte Abwandlung, danach langer Werkzeugverlauf mit neun Bildern, wiederverwendetem Präfix und zwei weiteren Bildern. Möglichst einen weiteren Turn nach Laden des gespeicherten Slots. Für Werkzeugtests isolierte Daten, externe Wirkung durch Rücklesen verifizieren. Fehler, Schleifen und doppelte Wirkung sofort getrennt ausweisen.
4. **Leistungsabnahme.** Pro Gewinner mindestens drei alternierende Paare A/B, B/A, A/B im selben Build mit identischem Inhalt, Cache, Profil und Geometrie bis auf den Prüffaktor. Eingaben lokal vergleichen. Kalibrierung, Schattenarbeit und zusätzliche Synchronisation aus Zeitmessungen herausnehmen. Median, Spanne, Ersttokenzeit, Ausgaberate, Zeit bis zur korrekten Aufgabe und Speicher prüfen. Bei überlappender Streuung nachmessen. Erst Einzelgewinner kombinieren und deren Wechselwirkungen erneut prüfen. Keine Qualitätsverluste, stillen Ausweichpfade oder geänderten Quantisierungen.
5. **Getrennte Lastfälle.** Kalt genau 131.072 neue Textpositionen ohne Resume und mindestens 512 Ausgabetokens, warm pp2048/tg128 bei festen Tiefen für den [Gufo-Vergleich](GUFO69.md), Bildverlauf, Rewind und Flash-Next mit und ohne Bilder. Keine Übertragung von Greedy-Werten auf probabilistische Studio-Läufe. Erhalten bleiben Direct Read, automatische Bildumschaltung und die vorhandenen Flash-Next-Pfade.

## Nach Test72 und Gesamtstand

Die [49 Aufgaben](COVERAGE71.md) bleiben bei 13 integriert, 14 experimentell, 15 mit CPU- oder Offline-Nachweis und sieben offen. Der Feldlauf belegt Ausführung, die numerische und kausale Abnahme fehlt. Die sieben offenen Punkte sind P4, P6, G3, L3, F3, M1 und Z3.

- G3 und M1 erst bei belegten Kosten für Füllzeilen oder tatsächlichem Speicherdruck. M0 zurückgestellt, die Wörterbuchsuche brauchte zusammen nur 7,31 ms. D4/JIT bleibt Beobachter mit fünf exklusiven Treffern aus 466 Prognosen. D5/H1 erst nach messbarem Bedarf und belastbaren Schranken für die Zielauswahl.
- R3 für wiederkehrende Formate weiter beobachten. R4 erst nach belegtem Nutzen der linearen Kette und sicherer Zustandsverwaltung. F0–F3 für Nano benötigen echte kompatible Gewichte, Vollhistorie, sichere Rücknahme und getrennte Abnahme. Muse bleibt zurückgestellt.
- L4 und Z3 erfordern vollständige Werkzeugwirkung, Lade- und Neustarttests sowie die Gesamtmatrix. P6 bleibt Forschungsziel mit 2.500–3.000 Promptpositionen/s und 100–130 Ausgabetokens/s. Nächste gemeinsame Marke sind 2.000 und 50, danach 70 im selben qualifizierten Lauf.

## Archiv · Test71 vor dem Feldlauf

**Test71 · 24.12.2026** · **[Test71-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51607251054/artifacts/17777181926)** · [Start in Studio](START_HERE.md) · [Prüfprotokoll](TEST71.md) · [Stand aller 49 Aufgaben](COVERAGE71.md) · [Abnahmekriterien](NANO_BACKLOG63.md) · [Messbasis Test69](FIELD69.md) · [Gufo und JIT](GUFO69.md)

**Nächster Versuch auf der Radeon** ist ein vollständiger Fast-Lauf mit Batch und Microbatch 2.048. Nano UD-Q4_K_XL, separater Q8_0-Kopf, positiver Temperaturwert, automatischer Seed und der bisherige Bildprojektor bleiben erhalten. Ein durchgehendes Log genügt für die erste Diagnose. Test71 setzt auf dem geprüften Test70-Paket auf. Die letzte verfügbare Feldmessung stammt aus Test69. Für Test70 und Test71 liegen bisher keine vergleichbaren Radeon-Zeiten vor.

## Test71 und die nächsten Entscheidungen

| Arbeitsbereich | Neue Umsetzung | Was das Feldlog entscheiden soll |
|---|---|---|
| 1 · P1 | [Direkte FP32-Ausgabe](../verification/test71/prefill71.md) des gemeinsamen BF16-QKV-Produkts einschließlich Restblöcken | Bei 2.048 und 1.905 zuerst `P171` oder die Ablehnung in `P170` prüfen. Danach volle Blockzeiten je Tiefe und QKV-Stichproben zuordnen. |
| 2 · P2 | [Wiederverwendete Arbeitsgruppen](../verification/test71/experts71.md) für alle Routen. W1 aktiviert nur belegte Zeilen | `P271` mit der Dauer des ganzen Blocks vergleichen. Bei ungleich belegten Experten auf lange letzte Kacheln und ausbleibende Überlappung achten. |
| 3 · E1/E2 | [Paarweise W1/W2-Ausgabe](../verification/test71/decode71.md) bei zwei bis vier Tokens | `DECODE71` getrennt nach Breite und Richtung prüfen. Erst bei dominanter restlicher Zielzeit G2 im GPU-Graphen weiterverfolgen. |
| 4 · L1/R5 | [Bestätigte Korrekturen](../verification/test71/copy71.md) unterbinden wiederholte Fehlkopien. Die synthetische Störung fällt von 36 auf 12 direkte Prüfungen | Lange korrekte Treffer und Umleitungen im kurzen Chat prüfen. Im Werkzeugverlauf bestätigte direkte und gemischte Tokens zusammen mit der Zeit je Schritt betrachten. |
| 5 · D0/D2 | [Exakte SIMD-Vorauswahl](../verification/test71/rank71.md) für dichte Draft-Zeilen. Kompakte Zeilen bleiben im bisherigen Pfad | `DIST70/71` je Weg auswerten. Bei überwiegend kompakten Zeilen bringt die schnellere CPU-Vorauswahl wenig. Kopfprodukt D1/H0 getrennt messen. |
| 6 · D4/R1 | Zusätzlicher bestätigter Übergang pro geeigneter Verifikation. Ein möglicher Kandidat braucht keinen Solver | `PAIR71` und `JIT69` gemeinsam betrachten. Die CPU-Probe liefert mehr bewertbare Vorhersagen und null Zusatztreffer. Aktive Vorschläge bleiben zurückgestellt. |
| 7 · A1/A3/L2 | [Zeit vor, während und nach dem Zielaufruf](../verification/test71/measurement.md) sowie vollständige Verteilung der akzeptierten Längen | Anteile nur bei vollständiger Zuordnung verwenden. Breite und Quelle nach Zeit je bestätigtem Schritt bewerten. Tatsächlich ausgegebene Tokens separat zählen. |
| 8 · Z1/Z2 | Gerätevergleich im selben Paket, neuer [Einzelbericht](../verification/test71/field71.py) und [Serienvergleich](../verification/test71/series71.py) | Fast zur Diagnose. Bei Bedarf Check für Bitgleichheit ohne Zeitwertung. Danach erst alternierende Messpaare mit gleicher Geometrie und Streuung. |

**Stand der 49 Arbeitspakete** bleibt bei 13 integriert, 14 im Versuch, 15 mit CPU- oder Offline-Nachweis und 7 offen. Kein neuer Pfad wird ohne beobachtete Ausführung, numerische Referenz und belastbare Messpaare zum qualifizierten Standard. Die offenen Hauptaufgaben sind P4, P6, G3, L3, F3, M1 und Z3.

## Ziele und letzte Feldmessung

| Messfall | Stand Test69 | Ziel und Entscheidung |
|---|---|---|
| Großer Prompt mit neun Bildern | 113.322 neue Positionen in 115,376 s, 982,20/s | 2.000/s im selben Mischfall entsprechen 56,661 s. 48 volle Textblöcke allein dauern schon 85,074 s. Sie zuerst verkürzen. |
| Ausgabe im langen Verlauf | 31,01/s, 60,10 ms und 1,864 Schritte pro Prüfung | Zunächst 50/s, danach 70/s. Bei jetzigem Ertrag im langen Verlauf sind 37,27 bzw. 26,62 ms je Prüfung nötig. Zeit und Ertrag immer gemeinsam ausweisen. |
| Kurzer Textchat | 37,62/s, 188 Wörterbuch-Tokens bei 629 Folgeschritten | Hohe Trefferqualität langer Kopien erhalten. Ausbau nur bei sinkender Zeit pro Folgeschritt und fehlerfreier Rücknahme. |
| Gesamtverlauf | 31,96/s, 442 bestätigte Wörterbuch-Tokens, zehn verarbeitete Bilder | Stabilität, Folgeantwort und Qualität separat prüfen. Die reine Trefferquote und ein gemischter Mittelwert reichen für die Freigabe nicht aus. |

## Reihenfolge nach dem ersten Log

1. Fehler bei Bildzuordnung, Zielwerten, Rücknahme, Werkzeugaufrufen oder Folgeantwort gehen vor Leistung. Keine stillen CPU-Ausweichpfade oder geänderten Quantisierungen zur Beschönigung.
2. Fehlende Starts über die Zulassungsbedingungen klären. Graphaufnahme und Replay getrennt auswerten. Fehlt bei voller Auslastung ein Zeitgewinn, die verbleibenden Anteile von Attention, Indexer, Experten und Nachführung isolieren.
3. Das Ziel von 2.000 Promptpositionen/s erfordert im gleichen großen Prompt höchstens 56,661 s. Bleiben die übrigen 30,302 s gleich, dürfen die 48 vollen Blöcke zusammen nur rund 26,36 s benötigen. Das entspricht etwa 549 ms pro Block. Ein schnellerer Restblock allein reicht dafür nicht.
4. Bei der Ausgabe zuerst die Kosten von Draft, Zielaufruf und Nachprüfung sowie den Ertrag je Runde abgleichen. Gegen Fehlkopien und für breitere Entwürfe gelten dieselben Kriterien. Bei 3.060 Schritten in 1.642 Runden erfordern 50/s höchstens 37,27 ms und 70/s höchstens 26,62 ms inklusive der übrigen Generierungsarbeit.
5. Breitere Prefills, Überlappung P4, frühes Routing G2 und Zustandsänderungen erst nach Speicher- und Zeitnachweis. Die nächste Gesamtprüfung umfasst kalte 131.072 Textpositionen, den separaten großen Bildfall, Cache, Rewind, Flash-Next, Direct Read und Studio.

## Test70 · Vorheriger Versuchsplan

**Test70 · 24.12.2026** · [Test70-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51599502077/artifacts/17773727265) · [Start in Studio](START_HERE.md) · [Acht Änderungen und Prüfungen](TEST70.md) · [Stand aller 49 Aufgaben](COVERAGE70.md) · [Abnahmekriterien](NANO_BACKLOG63.md) · [Messbasis Test69](FIELD69.md) · [Gufo und JIT](GUFO69.md)

**Zuerst ein vollständiger Fast-Lauf mit 2.048/2.048.** Unverändert Nano UD-Q4_K_XL, separater Q8_0-Kopf, Bildprojektor, positive Temperatur und ein Slot. Die ersten Vergleiche gelten dem 6.001er-Text, den 48 vollen Blöcken im großen Prompt und dem Ertrag der Zielprüfung im langen Verlauf. Die Zahlen in der Zieltabelle stammen aus Test69. Test70 hat noch keine Gerätemessung.

### Was für Test70 vorgesehen war

| Bereich | In Test70 umgesetzt | Entscheidung aus dem nächsten Log |
|---|---|---|
| 1 · Ausführung und Messung | [Neue Auswertung](../verification/test70/field70.py) für Pfadwahl, Aufnahme, Replay, passende Zeitintervalle, Block- und Prüfdauer | Bei fehlendem Start den Ablehnungsgrund bearbeiten. Nur vollständig zugeordnete Zeitstichproben nach Phase vergleichen. |
| 2 · QKV im Prefill, P1 | [Fusion im MMB-Pfad](../verification/test70/GPU70.md) mit denselben BF16-Operanden und FP32-Summen, MMQ-Prüfung bleibt erhalten | Bei 2.048 zuerst die tatsächliche Wahl prüfen. Wenn die Fusion läuft und der Block kaum schneller wird, Experten- und Attention-Zeit nach Tiefe untersuchen. |
| 3 · Experten, P2 | 16-Bit-Startpositionen und gemeinsame Kachelwahl für bis zu 4.096 Zeilen bei explizit passender Konfiguration | Breite 2.048 als Referenz. Erst mit sicherer Reserve breiter testen. Auf Überlauf, Checkpointgrenzen und Folgeantwort prüfen. Automatische Verbreiterung und 5.632 bleiben offen. |
| 4 · Medien und Restblöcke, A0/P3/P5 | [Inhalt, Präfix und Projektor](../verification/test70/media70.inc) getrennt. Referenz und Versuch am gleichen Textrest im CPU-Server beobachtet | Text bei geladenem Projektor, neun Bilder und ein weiteres Bild prüfen. Für ein Messpaar gleiche Geometrie im selben Prozess ohne Präfixtreffer wiederholen. |
| 5 · Zielmodell, G1 | Gemeinsames Gitter für drei GDP-Produkte bei 2–4 Zeilen | Zeit der ganzen Zielprüfung und Ertrag vergleichen. Bei weiter hohem Anteil W1/W2 je Breite und anschließend frühen Router G2 untersuchen. |
| 6 · MTP-Sampling, D0/D2 | [Probabilistische Vorschläge](../verification/test70/d2/README.md) für Strix und Retune mit Prüfbetrieb und vollständigem Rückfallpfad | Über gespeicherte Verteilungen und tatsächlich nachgeholte Abrufe entscheiden. Bleibt das Kopfprodukt dominant, D1/H0 prüfen. Zielkopf separat behandeln. |
| 7 · Wörterbuch und MTP-Breite, L1/L2/R5 | [Lange Fortsetzungen und Kosten je bestätigtem Schritt](../verification/test70/yield70.md). Schwache kurze Vorschläge dürfen kürzer ausfallen | Im kurzen Verlauf direkte und gemischte Treffer trennen. Im langen Verlauf Zeit und Ertrag je Prüfung gemeinsam bewerten. Feste Breiten 1–3 als Kontrolle nutzen. |
| 8 · Beobachtung, D4/R1/R2 | [Embedding nach dem Laden prüfen](../verification/test70/host70.py), beobachtbare Folgepaare und Zusatztreffer erfassen | Erst bei belegter Abdeckung und Zusatznutzen über aktive Vorschläge entscheiden. Der Beobachter ändert keine Ziehung. |

**Reihenfolge nach dem ersten Log.** Bei Rechenfehler, falscher Bildzuordnung, fehlerhafter Rücknahme oder geänderter Werkzeugwirkung zuerst den betroffenen Weg abstellen und isolieren. Danach fehlende Pfade untersuchen. Für einen Leistungsvorteil pro Änderung den gleichen Fall mit wechselnder Reihenfolge mindestens dreimal paaren und die Streuung angeben. Für numerische Prüfungen Check verwenden und die Laufzeiten aus der Wertung nehmen. Base im gleichen Archiv dient als Profilvergleich. Für den binär identischen Ausgangspunkt bleibt das [Original Test69](https://github.com/Griggelor/Qwen4-Rulith/tree/test69-strix) verfügbar.

## Prüfplan aus der Test69-Analyse · Begründung und verbleibende Abnahme

### 1. Tatsächlich gewählten Pfad belegen · A0–A3, P0, Z1

- Pro Form und Phase Zahl der geeigneten, eingereihten und ausgeführten Aufrufe sowie den ersten konkreten Ablehnungsgrund erfassen. Graphaufzeichnung und Wiedergabe trennen. P1 schon vor den frühen Prüfungen beobachten. Für D2 den wirklichen Samplingmodus, für JIT den Grund der Embedding-Ablehnung und die nutzbaren Textpaare ausgeben. Geerbte Einstellungen nur als wirksame, freigegebene Profilwerte melden.
- Geladenen Projektor, Medien im wiederverwendeten Präfix, neu eintreffende Medien und reine Textsegmente getrennt führen. Die erste reine Textanfrage muss auch mit Projektor als Text gezählt werden. P3 und die JIT-Beobachtung nur freigeben, wenn echte Bild-, Cache-, Rollen- und Checkpointgrenzen sicher bleiben. Keine pauschale Entfernung der Schutzprüfungen.
- Präfixtiefe, vorbereitete und tatsächlich ausgeführte Zeilen, Wartezeit beim Abholen von NextN, GPU-Zeit und Diagnoseaufwand getrennt erfassen. Zeitfenster nicht doppelt addieren. Die abgeschlossene [Blockanalyse](FIELD69.md) und den [Paarvergleich](../verification/analysis69/paired.py) als Regressionstest übernehmen.

### 2. Volle Blöcke im Prefill beschleunigen · P1–P4, E0, I1–I4

1. **Bestehende 2.048 Zeilen.** MMB gegen den kombinierten QKV-Pfad P1 pro geeigneter Form vergleichen. Zuerst klären, ob MMB die 512/1.024/2.048-Zeilen-Fälle vor P1 übernimmt. Kein globaler MMB-Ausschluss. GPU-Ergebnisse gegen die passende Referenz und Zeit des ganzen Blocks einschließlich Konvertierung prüfen.
2. **Experten.** P2 ist für volle Blöcke im Dispatch sichtbar. Die Summe aller vollen Blöcke blieb gegenüber Test65 fast gleich. W1, W2, Routenliste, letzte Arbeitswelle, Registerdruck und Wiederverwendung residenter Gewichte einzeln messen. Bei belegtem Leerlauf gemeinsame und geroutete Arbeit überlappen. Gewinne bei Restblöcken separat berichten.
3. **Präfixtiefe.** Volle Blöcke bei 0/32k/64k/96k/131k vergleichen. Der Median steigt im Feld von 1,624 auf 1,963 s. Index, Attention, Transfers und Synchronisation auseinanderhalten. I2 separat oberhalb 131.072 tatsächlich anliegender KV-Spalten mit identischer ID-Menge und Folgeausgabe prüfen.
4. **Größere Blöcke.** Nach bestätigter 2.048-Referenz den [Offline-Plan](../verification/test69/wide69.py) für 4.096 Zeilen erproben. Bei zehn Routen reichen 15 Bit für die Startposition nicht mehr. Das neue 16-Bit-Startfeld, beide Verbraucher und die Speicherplanung sind auf CPU geprüft. Auf dem Gerät noch Speicherreserve, Checkpointannahme und -ablehnung, Abbruch, Bildgrenzen und nächste Antwort testen. 5.632 bleibt auf das letzte Segment nach erfolgreicher 4.096-Prüfung begrenzt.

### 3. Zielmodell pro Verifikation günstiger machen · G1/G2, E1/E2, I1, H1

- Zielmodellfenster binden 78,4 % der Ausgabezeit. In den GPU-Stichproben des Zielmodells entfallen 43,1 % auf dichte Produkte und 29,7 % auf Experten. Die Fälle mit 2–4 Zeilen haben Vorrang. Ein, fünf und sechs Zeilen als Kontrolle und für Kopien einbeziehen.
- Dichte 3.072er-Produkte, gemeinsame Q8_1-Eingabe und serielles gegen paralleles GDP prüfen. Danach frühe Routerarbeit und Latent-down bei gesicherter Pufferlebensdauer. Verbleibende Lücken vor größerem Umbau vermessen.
- Für W1/W2 Expertenüberschneidung, Skalen, Nullgruppen, Vorladen, Gewichtsdekodierung und Registerkosten nach Breite vergleichen. Die gepaarten Ladevorgänge gegen die vorherige Implementierung messen. Für jede Variante Zeit der gesamten Prüfung, Zustandsfortschreibung und Rücknahme ausweisen. Der volle Zielkopf bleibt Referenz.

### 4. Ertrag je Runde steigern · L1–L3, R0–R2, R5, D0–D3, H0

- **Auswahl nach Kosten.** Lange Treffer ab acht gleichen Tokens vorsichtig über fünf Vorschläge hinaus testen. Zusätzliche Verifikationszeilen, Fehlversuche, Folgearbeit und mögliche Ausstiege aus schnellen Kernelpfaden einpreisen. Kurze Treffer mit vier bis sieben Tokens bei geringer bedingter Annahme verkürzen oder auslassen. Dreiersuche mit zwei Belegen erhalten. Direkte Kopie, gemischtes Suffix und MTP getrennt abrechnen.
- **MTP-Breite.** Verteilungen 1/2/3 und feste Kontrollen bei vergleichbarer Tiefe messen. Auswahl nach erwarteter Gesamtzeit geteilt durch erwartete bestätigte Schritte einschließlich Basisschritt. In Test69 sinken die Kosten pro Prüfung im langen Verlauf um 13,0 %, der Ertrag aber gleichzeitig um 11,9 %. Weder eine feste Dreierbreite noch der lokale Kostenregler sind damit als Gewinner belegt.
- **D2 für das reale Profil.** Kompakte Kandidaten mit korrekter Vorschlagsverteilung nach allen aktiven Filtern und Strafen, gültiger Restmasse, Masken, Grammatik, RNG-Zustand und Ablehnungskorrektur implementieren. Bei nicht darstellbarer Verteilung früh auf die vollständige Zeile zurückgehen. Gegen die volle Kette samt Folgezustand prüfen. Keine Änderung des Samplingprofils zur Umgehung der Sperre. Transfers und Rechenzeit am Kopf separat messen.
- **Kopfkosten.** Der Kopf dominiert die Entwurfsstichproben, das komplette Draft-Fenster beansprucht aber nur 14,1 % der Ausgabe. D1/H0 als Vorauswahl für Vorschläge und L3 zur Zustandsnachführung nach D2 prüfen. Der Ziel-Sampler braucht einen eigenen Gleichheitsnachweis. Ein schnellerer Entwurf allein reicht bei gleicher Ausbeute nicht für 50/s.

### 5. Nachgelagerte Forschung und Freigabe · D4, R1–R5, F0–F3, M0/M1, P5/P6, Z1–Z3

- **JIT und Gufo.** Beim bereits geladenen Modell Embedding-Typ, Form und Verfügbarkeit über alle Teile prüfen. Erst dann eine reine Beobachtung mit Abdeckung, zusätzlichen Treffern gegenüber MTP und Wörterbuch sowie Zeitaufwand im kurzen und langen Chat. Test69 hat keine reale Vorhersage geliefert. Aktives JIT, Baumverifikation, DFlash-2, KV-Freigabe und Mehrbenutzerplanung bleiben nachgeordnet. Den externen [Gufo-Vergleich](GUFO69.md) nur unter gleichen Messbedingungen führen.
- **Bilder.** UD-Q4_K_XL, BF16 mit FP32-Akkumulation, Flash-Next und Direct Read erhalten. Zehn erfolgreiche GPU-Batches und kein CPU-Rettungslauf. F32-IM2COL beim Projektor, tatsächliche Gerätewahl und Graphwiederverwendung je Bild klären. Bildqualität und Reihenfolge mit neun Bildern und einem nachgereichten Bild prüfen.
- **Ein Testpaket, ein aussagekräftiges Fast-Log.** Die erste Diagnose braucht keine Reihe von Varianten auf dem Nutzergerät. Kontrollprofil aus demselben Paket bei Abweichungen. Für die Freigabe numerische Prüfungen zeitlich trennen, jeweils eine Änderung isolieren, mindestens drei wechselnde Messpaare mit gleicher Eingabe, Modellkonfiguration und Präfixtiefe. Median, Streuung, Ersttokenzeit, Gesamtdauer, Speicher, Werkzeugvalidierung ohne doppelte Wirkung und Folgeantwort prüfen. Bei fehlender Parität oder fehlendem Nettovorteil den bewährten Pfad erhalten.
- **Vergleichsfälle.** Kurzer Text mit geladenem Projektor und Folgerunde, langer Werkzeugverlauf mit 9+1 Bildern, warmer pp2048/tg128 nach Präfixtiefe und kalter 131.072-Textlauf getrennt. Das weiterführende P6-Ziel von 2.500–3.000 Promptpositionen/s und 100–130 Ausgabetokens/s bleibt Forschung. Die erste gemeinsame Marke bleibt 2.000 und 50, danach 70 im selben Lauf.

## Test69 · Ursprünglicher Versuchsplan vor dem Feldlauf

[Start](START_HERE.md) · [Gufo, Benchmarks und Paper](GUFO69.md) · [Abnahmekriterien](NANO_BACKLOG63.md) · [Abgleich aller 49 Aufgaben](COVERAGE69.md) · [Test69 und Prüfungen](TEST69.md)

**Zuerst die Kosten der Grundrechnung und den Ertrag der Entwürfe getrennt messen.** Die neuen Benchmarks zeigen einen erheblichen Fortschritt auch bei autoregressiver Ausgabe. Für die Radeon bleibt das gemeinsame Ziel 2.000 neue Promptpositionen/s und zunächst 50, später 70 Ausgabetokens/s. Präfixmessungen und vollständige Kaltläufe separat bewerten.

1. **P0, P2, E2 und A1.** Fast mit kurzen und langen Texten, einer Folgerunde, dem Werkzeugverlauf und 9+1 Bildern. Tatsächliche Formen der gepackten Expertenliste und der gepaarten Ladevorgänge samt Sperren prüfen. Danach bei Bedarf die bitweisen Vergleiche desselben Programms. Die Prüfzeiten getrennt führen.
2. **D2, L1–L3 und R0–R2.** Den kompakten und den vollen MTP-Pfad nachweisen. Die Abdeckung und die zusätzlichen Treffer des Beobachters mit seinen Kosten vergleichen. Das Wörterbuch nach direkter, gemischter und durch zwei Belege gestützter Übernahme auswerten. Bei geringen Zusatztreffern keinen aktiven JIT-Zweig einführen. Die kompakte Übergabe der Zielverteilung braucht eigene Nachweise für Masken, Strafen, Grammatik, Restmasse und Zufallszustand.
3. **P1–P4.** Nächster größerer Prefill-Versuch mit residenten Experten, 4.096 Zeilen und separaten Speichergrenzen. Den [Offline-Planer](../verification/test69/wide69.py) erst nach Messung der zulässigen Formen und Prüfung aller Zwischenspeicher auf das Gerät übertragen. 5.632 nur für das letzte Segment. Einen abgewiesenen Checkpoint, Abbruch, Bildgrenzen und Folgeantwort prüfen. Bei belegten Leerlaufzeiten gemeinsame und geroutete Experten überlappen.
4. **G1/G2, H0 und R5.** Lücken zwischen Aufrufen und Breiten 1–4 messen. Vorladen bei nachgewiesenen Speicherpausen, dann Gewichtsaustausch und frühere Routerarbeit einzeln prüfen. Eine probabilistische Vorauswahl nur als Vorschlag testen. Mehrbenutzerplanung folgt nach dem Einzelplatz. Live-DFlash-2 bleibt separat.
5. **Z3.** Kontrollierte Vergleichsfolge mit gleicher Eingabe, Modellkonfiguration und Präfixtiefe. Zuerst eine Ursache pro Vergleich ändern. Einen Versuch erst nach Geräteausführung, Parität, Speicherprüfung, Folgeantwort und wiederholbarem Vorteil freigeben.

## Test68 · Bisherige Reihenfolge

[Start](START_HERE.md) · [Neue Änderungen und Prüfungen](TEST68.md) · [Abgleich aller 49 Aufgaben](COVERAGE68.md) · [Abnahmekriterien](NANO_BACKLOG63.md)

Mit Test68 sind 13 Aufgaben ganz oder teilweise integriert, 13 im Versuch, 15 mit CPU- oder Offline-Nachweis und 8 offen. Die Änderungen verbessern vor allem P1–P3, L1, R0–R2 und die Messbarkeit. Kein Punkt wechselt allein durch einen erfolgreichen Build in die Geräteabnahme.

1. Im Fast-Lauf P1 und P2 je Form, die Expertengruppen, GDP, vollständigen Kopf und Indexpfade prüfen. Ausgelassene Formen samt Gründen dokumentieren. Kalibrierung, Cache, Bilder, Werkzeuge und frischen Text separat auswerten. Der erste Lauf liefert Diagnosewerte. Numerische Vergleiche über denselben Starter nach Bedarf separat ausführen.
2. Für den kurzen Chat und die Werkzeughistorie neben der Annahme auch Kosten je überprüftem Schritt und die gesamte Antwortzeit betrachten. Der zusätzliche Index benötigt Aufbauzeit. Dessen Nutzen ist am Modell offen. Vermutete Regressionen anhand der tatsächlich erreichten Wörterbuchenden, ihrer Herkunft und verworfener Angebote eingrenzen.
3. P3 nur für exakt wiederkehrende Restlängen bewerten. Gleiche Modell- und Cachebedingungen, identische Grenzen und Folgerunden prüfen. Für die gemeinsame Zielmessung 131.072 frische Textpositionen und mindestens 512 Ausgabetokens sowie einen separaten 9+1-Bildfall vorsehen. Zielwerte bleiben 2.000 Promptpositionen/s und zunächst 50 Ausgabetokens/s, später 70.
4. Nach tatsächlicher Ausführung und Parität jeweils einen Faktor isolieren. Abhängig vom größten gemessenen Anteil die Überlappung am Ende der Expertenarbeit (P4), die kompakte Kandidatenübergabe (D2) oder den Abbau der Hidden-Nachführung (L3) priorisieren. Live-DFlash-2, Zustandsbreite und Speicherfreigabe bleiben eigene nächste Schritte. Eine allgemeine Freigabe erfordert reproduzierbare Vergleichsläufe.

## Frühere Stände

# Test67 · Abnahme auf der Radeon

[Abgleich zu Test67](COVERAGE67.md) · [Radeon-Profile und Messablauf](RADEON67.md)

13 Aufgaben sind ganz oder teilweise im regulären Test67 integriert, 13 auf Anforderung verfügbar, 15 haben CPU- oder Offline-Nachweise und 8 sind offen. Die neuen Studio-Profile erlauben den direkten Versuch auf gfx1151. Die Abnahme erfordert weiterhin Messungen auf dem Gerät.

[Start](START_HERE.md) · [Acht Arbeitsbereiche](TEST67.md) · [49 Arbeitspakete](NANO_BACKLOG63.md) · [Kerneldetails](../verification/test67/DEVICE67.md)

1. Test66 gegen das unveränderte Standardprofil von Test67 prüfen. Beim kurzen Chat und im Werkzeugverlauf direkte Kopien und Mischketten getrennt nach tatsächlich übernommenen Tokens und Zeit je Folgetoken bewerten. Im selben Aufbau 9+1 Bilder und die Folgerunde prüfen.
2. Für E1/E2, P1/P2, D1/H0, G1 und I2/I3 tatsächliche GPU-Ausführung und Parität nachweisen. Beim QKV-Raster Belegung, beim Index Speicherzugriffe und bei W2 kurze Blöcke prüfen. Die Diagnosezeit getrennt erfassen.
3. P3 aus gemessenen Kosten kalibrieren. Erst Textgrenzen und Folgeantwort prüfen, dann den vollständigen Prefill einschließlich MTP-Nachführung gegen gleich große Test66-Läufe messen. Kontext- und Bildgrenzen bleiben unverändert.
4. Über Freigaben nur anhand alternierender Läufe entscheiden. D2, G2, übergreifende Kostensteuerung und echte F0–F2 bleiben von diesen Nachweisen abhängig. Frühere Abschnitte halten den früheren Stand fest.

# Test66 · Geräteprüfung mit aktivem Wörterbuch

[Start](START_HERE.md) · [Test66](TEST66.md) · [Feldmessung Test65](FIELD65.md) · [Alle Arbeitspakete](NANO_BACKLOG63.md)

| Priorität | Stand | Nächster Nachweis |
|---|---|---|
| L1–L2, R0–R1, D0 | Textindex über Prompt, Werkzeuge, Denken und Ausgabe. Exakte Verifikation getrennt von MTP. | Kurzer Chat, langer Verlauf und Medien einzeln. Angebot, Annahme, Ablehnungspositionen und Zeit je Folgetoken gegen Test65 und Schattenlauf. |
| D1–D5, H0–H1 | Adaptive Modellbreiten 1–3, Kopien bis 5. Zeitstichproben des Kopfes sind dem Entwurf oder Ziel zugeordnet. | Feste Breiten bei gleicher Eingabe abwechseln. Neue Q8_0-Kernel erst nach Ausführungsnachweis und Paritätsvergleich. |
| A0–A3, P0–P6, Z1 | Getrennte Messung der NextN-Wartezeit und Ausgabeprüfung. BF16-Bildpfad bleibt erhalten. | Im selben Lauf 131.072 frische Textpositionen, 512 oder mehr Folgetokens und separater Bildfall mit neun plus eins. |
| I0–I4, E0–E2, G1–G3 | INDEX und GATHER bleiben im bisherigen Profil. | Geräteparität, Expertengruppen und GDP separat nach Zeitanteil prüfen. |
| L3–L4, R2–R5, F0–F3, M0–M1, Z2–Z3 | Gemischte Ketten, Baumvorschläge und DFlash2 bleiben Forschungsaufgaben. | Echte Gewichte, Rückrollnachweis, Speicherbedarf und fehlerfreie Werkzeugwirkungen vor Freigabe. |

Ziele bleiben 2.000 Promptpositionen/s und 50, später 70 Ausgabetokens/s im selben Lauf. Mindestens drei abwechselnde Paare mit identischen Eingaben für Kausalaussagen. Frühere Abschnitte dokumentieren den jeweiligen Stand.

# Test65 · Erste Geräteprüfung

[Start](START_HERE.md) · [BF16-Prüfprotokoll](TEST65.md) · [Backlog](NANO_BACKLOG63.md)

1. P5 und Z1 mit dem bisherigen 9+1-Verlauf prüfen. BF16-Übergabe, Gültigkeit vor dem Ziel, CPU-Wiederholungen, Bildantwort und freie Speichermenge getrennt auswerten.
2. Bei Erfolg Test64 und Test65 unter gleichen Bedingungen vergleichen. Die separate Attention auf temporären Speicherbedarf und Laufzeit prüfen. Bei Abweichungen die erste betroffene Operation mit einer FP32-Kontrolle vergleichen.
3. Die übrigen Arbeitspakete für Text-Prefill, Decode und MTP bleiben in der folgenden Reihenfolge erhalten.

# Roadmap · Test64 auf Strix Halo

[Start](START_HERE.md) · [Prüfstand](STATUS.md) · [Test64 im Detail](TEST64.md) · [Abnahmekriterien der 49 Arbeitspakete](NANO_BACKLOG63.md) · [Ausgangsstand](COVERAGE63R6.md)

**Ein kombinierter Studio-Lauf hat Vorrang.** Die Testnummer ist 64. Frühere Revisionskennungen in Logs, der Name des gemeinsamen Launchers und die Bezeichnungen der Forschungsaufgaben bleiben zur Vergleichbarkeit erhalten.

| Reihenfolge | In Test64 integriert | Entscheidung nach dem Gerätelauf |
|---|---|---|
| 1 · P5, Z1 | F32-Schutz, CPU-Rettung und einmalige Rückkehr auf die GPU | Zehn gültige Übergaben und korrekte Bildantwort überprüfen. Bei Wiederholung den Zeitverlust pro Bild ausweisen. Reale SGEMM-Parität mit den Grenzwerten 65.520 und 66.650 getrennt prüfen. |
| 2 · A0 bis A3, P0, P6 | Anfrage vom gerenderten Prompt bis zur Kontextprüfung zuordnen. Zeit und Position je Textblock, Übernahme und Diagnostik trennen. | Beim 751.174-Fall Größen vor und nach der Slotverarbeitung vergleichen. Danach kalte 2.048er-Blöcke bei fünf Tiefen, 131.072 Textpositionen und den 134.073er-Bildfall getrennt messen. |
| 3 · D0, R0, L2, Z1 | Begrenzte Kopieroptimierung beim separaten Q8_0-Kopf. Beobachtete Breiten und Überschneidungen erfassen. | Feste Breiten 0 bis 3 mit demselben realen Kopf, Slot und Verlauf gegen serielle Ausgabe testen. Jeder Ablehnungspunkt, Warmstart und Bildwechsel zählen. Erst mit paarweisen Daten die adaptive Wahl erweitern. |
| 4 · E0, I4, P1 bis P3 | Zuordnung der Produktformen, Expertenhistogramme, Gather-Entscheidungen und Kosten der Restblöcke | Nach gemessener Zeit priorisieren. Ein Hotspot benötigt eine separate Gerätekontrolle mit identischen Eingaben. Reste nur innerhalb sicherer Textgrenzen umverteilen. |
| 5 · L1, R1 bis R3 | Bestätigte Ausgabe in einem anfragegebundenen Index und kurze Zyklen zählen | Treffer nach Quelltyp, Kosten und Grenztreue prüfen. Aktive Mischketten benötigen die tatsächliche Vorschlagsverteilung je Position, Wiederherstellung und Prüfung durch das Ziel. |

**Weiter offen.** Geräteparität für INDEX63 und GATHER63, tatsächliche Engpässe im Q8_0-Kopf, Expertengruppen und GDP, verifizierte DFlash2-Gewichte, zusätzlicher Speicherbedarf und fehlerfreie Werkzeugwirkungen. Die [vollständige Liste](COVERAGE63R6.md) bleibt erhalten. Der kombinierte Lauf dient zum Erkennen von Problemen. Eine Zuordnung der Zeitgewinne setzt mindestens drei abwechselnde Paare mit identischen Eingaben und getrennten Schaltern voraus. Ziele im selben Lauf bleiben 2.000 PP und 50, später 70 TG. Flash Next und Direct Read als Kontrollen beibehalten.

## Chronologie bis Test63

### Test63 auf Strix Halo

[Start](START_HERE.md) · [Aktueller Prüfstand](STATUS.md) · [Feldpaket](PORTABLE.md) · [Schalter und Grenzen](BUILD63.md) · [Stand aller 49 Arbeitspakete](NANO_BACKLOG63.md)

**R6 · [Windows-Paket geprüft](TEST63R6.md) · [Arbeitsstand aller 49 Aufgaben](COVERAGE63R6.md).** HIP-Änderung für genau eine Matrix, [Textintervalle](PREFILL63R6.md), [MTP-Kosten](DECODE63R6.md) und zusätzliche Referenzen für I3, Kopf, Experten, GDP, Kandidaten und DFlash2. Der lokale Überlauftest trifft das Muster von 4.096 ungültigen Werten. Die reale R6-GPU-Abnahme steht aus.

**R5 · [Bildchat auf gfx1151 erfolgreich](FIELD63R5.md).** Neun Bilder im Verlauf und das Zusatzbild korrekt übergeben, Inhalt des Zusatzbilds laut Nutzer richtig erkannt. Die CPU übernahm Bild 3 bis 9. 113.322 neue Positionen in 243,70 s, davon 134,58 s CPU-Projektion. 31,09 Tokens/s für sechs lange Antworten. R5 bleibt der Rückfallstand.

**R4 · [Feldbefund](FIELD63R4.md).** PP62 ausgeführt. Bild 1 auf ROCm fehlerhaft, auf CPU erfolgreich. Bild 2 erfolgreich. Die CPU liefert bei Bild 3 eine volle NaN-Zeile. Die drei CPU-Berechnungen kosten zusammen 66,229 s. Keine TG-Messung.

**R3 · Feldbefund.** [R3 auf der Radeon 8060S](FIELD63R3.md) stoppt beim ersten Bild, Projektorzeile 3 an Position 41.548. Bis 41.544 sind alle 20 neuen Textblöcke und Übergaben gesund. Der Schutz verhindert Ausgabe und Speicherung. Ohne Projektor fünf erfolgreiche Antworten, 724,87 Tokens/s kalter Prefill bei 108.132 Tokens und 33,27 Tokens/s gewichtete Generation mit MTP.

**R2-Feldtest pausiert.** Firefox blockiert den Download mit einer Malwarewarnung. Bitte weder freigeben noch starten. [Defender und ClamAV](FIREFOX63R2.md) fanden keine Bedrohung. Die Browserwarnung klären und den regulären Download mit aktivem Schutz verifizieren. Die bereits vorliegenden [R2-Messungen](FIELD63R2.md) zeigen zwei unabhängige Arbeitsaufträge.

**Priorität 1 · R6 auf der Radeon prüfen (P0/A0/A1).**

1. Im [einzelnen Feldlauf](START_HERE.md) den neuen SGEMM-Marker, Operanden, MMB-Eignung und BLAS-Override auswerten. Den ersten ungültigen Patch getrennt vom ersten großen endlichen Wert prüfen.
2. Auf der Radeon die in der Windows-CPU-Prüfung bestandene Form mit K = 6.144, M = 2.048 und 3.328 Patches nachstellen. Grenzwerte um 65.520 und 66.650 gegen eine echte F32-Referenz prüfen. MMB-Split und BLAS-Rechentyp als Hypothesen trennen. Nur die betroffene Operation ändern. Keine globale Abschaltung oder Sättigung von Bildwerten.
3. Erfolg erfordert endliche Ausgaben, F32-Abgleich, neun Bilder und Zusatzbild ohne Wiederholung, korrekte MTP-Übergaben und Bildantworten. Der simulierte CPU-Zweitversuch und der kontrollierte Abbruch bei zwei ungültigen Projektionen sind geprüft. R5 als Referenz, ein Komplettpaket. CPU-Schutz und Zahlenprüfungen behalten.

**Anschließender Optimierungslauf.** P0 misst kalten Text-Prefill, Bildzeiten, Diagnosekosten und warme Fortsetzungen getrennt. PP62, INDEX63 und GATHER63 sind im R5-Prozess belegt. Pro Anfrage die tatsächlich abgedeckten Blöcke ermitteln. Von den verbleibenden 94,72 s entfallen 94,663 s auf 106.305 Textpositionen. Die mittlere Textgeschwindigkeit beträgt 1.123 Positionen/s. A1/R0 starten bei 69,15 ms und 2,15 Folgetokens je MTP-Runde. Zuerst dichte Matrizen und Experten im Vierzeilengraphen sowie den Kopf im Einzeilengraphen nach Runde und Rolle zuordnen. Dann Breite und Ausführung gegen die serielle Referenz prüfen. Identische Eingaben paaren, Diagnosekosten ausweisen und die unten definierten Kalt- und Warmfälle trennen.

**Priorität 2 · Eingabegröße.** Die Folgeanfrage mit 751.174 Einträgen und nur 7.941 gemeinsamen Präfixpositionen wurde vor der Generierung abgewiesen. Zählung vor und nach Template, Medien und Werkzeugen abgleichen. Kontextfehler von numerischem Fehler und Nutzerabbruch getrennt protokollieren. Keine automatische Kürzung im Enginepfad einführen.

**[OmegaLoop und bedingtes Nachdraften](OMEGALOOP63.md).** In 503 kurzen R1-Runden erreichten nur 17 das Ende der Dreierkette mit drei Annahmen. Selbst ein perfekter vierter Vorschlag ohne Mehrkosten ergäbe bei festgehaltenen Präfixen lediglich 24,58 Tokens/s. Nach der Breitenmessung in L2/R2/R5 die Kosten einer Fortsetzung gegen eine frühe gemeinsame Zielprüfung abwägen. Die volle Zielprüfung bleibt verbindlich. Kein Hochrechnen des Greedy-Faktors auf Nano oder den 130k-Prefill.

**Separater MTP-Kopf.** Im R5-Feldstart war die adaptive Breite inaktiv. R6 enthält einen separat gesperrten Q8_0-Versuch. Bei unveränderten R5-Präfixen muss die Zweierkette im langen Verlauf unter 64,04 ms pro Runde kommen, um die Dreierkette zu schlagen. MTP-Verifikation, abgelehnte Vorschläge, Wiederherstellung und Bildverläufe gegen die serielle Referenz mit genau diesem Kopf prüfen, bevor die Zulassung erweitert wird. IM2COL im Projektor separat messen.

**[Gufo 0.44 als Vergleich für warme Fortsetzungen](GUFO63.md).** 49,1 Tokens/s bei 1.665 Ausgabetokens und 115.480 Promptpositionen, nur 31 frisch. Neben der Annahmequote vor allem Zeit und bestätigte Tokens je Prüfung auswerten. Bei der Test62-MTP-Ausbeute wären für diese Rate etwa 39,27 ms pro Runde nötig. Sechs Kontextablehnungen gesondert untersuchen. Kaltstart und Bildvollständigkeit bleiben eigene Prüfpunkte.

**[R1-Feldbefund vom 23.12.2026](FIELD63R1.md).** Der R2-Schutz fängt ungültige Nano-Vorschläge vor dem Ziehen ab. Die Fortsetzung setzt ein gesundes Ziel voraus. Rohwerte und sortierte Kandidaten unterscheiden. Den ersten Indexer-Aufruf bei 115.200 Zellen, die fortgeschriebenen Zustände und das separate Modell getrennt untersuchen. Für kurze Antworten Kosten der festen Dreierbreite bei 240/1.509 angenommenen Vorschlägen gegen reine Zielausgabe messen. Draft-Kopf mit 3,77–3,82 ms von rund 4,65 ms und vierzeilige Expertenprojektionen mit 12,52 ms in GPU-Stichproben priorisieren. Die Breiten 0/1/2/3 paarweise prüfen, ehe die Steuerung für den separaten Kopf erweitert wird.

## Reihenfolge nach dem Feldlauf

1. **Funktion und Diagnose.** Die Optionsmeldungen, tatsächliche Backend-Aufrufe, Vorschlagsbreiten, Annahmen, Speicherphasen, PP, TG und Auffälligkeiten aus demselben Prozess abgleichen. Schleifen, Auslagerung und fehlerhafte Werkzeugwirkung haben Vorrang. Ein einzelner kombinierter Lauf erlaubt keine Zuordnung eines Zeitgewinns zu einem bestimmten Schalter.
2. **Geräteparität und Messlücken.** I1 und I4 auf gfx1151 mit der Referenz vergleichen. Bei F16 benötigt I1 laut [statischer Prüfung](../verification/analysis63/INDEX_ISA.md) 43 Vektorregister mehr. Scores, geordnete IDs, Attention und Folgeausgaben prüfen. A1/A2/R0/P0 benötigen noch zeitlich zugeordnete PP- und TG-Gerätedaten, konkrete Speicherreserven und eine TTFT vom Client. Der im Paket gewählte GPU-Timer erfasst kurze Graphen. Der große Prefill ist über Planung, Dispatch und Requestzeit sichtbar.
3. **Erst nach Kostennachweis.** E1/E2 und G1–G3 für Experten und GDP oder I2/I3 und P1–P5 für Suche und Prefill nach den tatsächlichen Engpässen auswählen. Der P3-Planer ist ein CPU-Versuch. D1/H0 mit realen Aktivierungen gegen den vollständigen Kopf prüfen. Die reduzierte Vorauswahl hat im synthetischen Test ein Maximum verfehlt.
4. **Vorschläge und Zustandsschutz.** Für eine aktive Mischkette zunächst positionsabhängiges q, eindeutige IDs, Segmentgrenzen, Grammatik, RNG sowie Rücknahme von KV, GDP und Konvolution nachweisen. R2 vergleicht derzeit nur mögliche Textfortsetzungen. R4/R5 bleiben CPU-Modelle. Für DFlash2 liegt der Metadatencheck vor. Gewichte, Tokenizer, Abgriffe und Zustandsführung fehlen.
5. **Qualifikation.** Die Entwicklungsprüfung muss relevante Faktoren einzeln isolieren, Messaufwand bestimmen und unter gleichen Bedingungen gegen die Referenz und Gufo testen. Dazu gehören mindestens drei abwechselnde Paare, Cache und Rewind, Bildverständnis, getrennte Werkzeugtests mit unabhängiger Rückleseprüfung sowie Flash Next und Direct Read. Der Diagnosekandidat ist keine automatische Freigabe.

**Bisherige Evidenz.** [Test62](FIELD62.md) erreichte mit neun Bildern im PP-Versuch 991,39 PP und 31,05 TG. Der getrennte MTP-Versuch erreichte 618,89 PP und 33,54 TG. Ein Einzellauf je Variante begründet den Vergleich. Für Test63 gibt es noch keinen qualifizierten Gerätewert. Die [synthetische Vorauswahl](../verification/test63/head/README.md) mit 1.536 Spalten verfehlte das Maximum. Sie ersetzt keine Zielprüfung. [TensorFold](../verification/test63/f0/README.md) bleibt separat.

**Abnahme.** 131.072 frische Textpositionen, 512 oder mehr generierte Tokens, keine Wiederverwendung. 134.073 Positionen einschließlich neun Bildern separat. Zielstufen im selben Lauf 2.000 PP und 50, später 70 TG. Forschung 2.500–3.000 PP und 100–130 TG. Bei 2,139 Folgetokens pro Runde erfordern 100 bzw. 130 TG rund 21,39 bzw. 16,45 ms statt 68,90 ms. Höherer Ertrag kann das Zeitbudget pro Runde vergrößern. Beide Größen messen. Gegen [Gufo](https://github.com/Griggelor/OwnGufo/tree/studio/integrations/stock-studio) nur unter gleichen Bedingungen vergleichen.

Flash Next und die bisherige EXL3-Ladestrecke bleiben Kontrollfälle. [Separater Flash-Plan](FLASH_PP63.md). Muse ist zurückgestellt.

## Archiv der Planung bis Test62

[Start](START_HERE.md) · [Umsetzung](BUILD62.md) · [Prüfergebnisse](../verification/test62/engine/README.md) · [Status](STATUS.md) · [Plan vor dem Bau](PLAN62.md) · [Vergleich mit anderen Engines](STRIX62.md)

**Test62 am 23.12.2026** · [Drei vollständige Pakete](PORTABLE.md) und [erste Feldmessung mit neun Bildern](FIELD62.md). Nano-PP erreicht 991,39 statt 643,31 PP, die separate adaptive Variante 33,54 statt 32,21 TG. Ein Lauf pro Variante. Keine Zusammenlegung der Bestwerte. Zwischenziel sind 2.000 PP und 50–70 TG im selben 130k-Lauf mit korrektem Ergebnis. Forschungsziel sind 2.500–3.000 PP und 100–130 TG.

Gufo ist nach **[OwnGufo](https://github.com/Griggelor/OwnGufo/tree/studio/integrations/stock-studio)** umgezogen. [Windows-Pakete](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/PORTABLE.md) · [Roadmap](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/ROADMAP.md) · [Prüfstand](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/STATUS.md).

## Ursprünglicher Untersuchungsplan · Nano auf gfx1151

**Verbindliche Reihenfolge für die nächste Runde** im [Backlog mit 49 Arbeitspaketen](NANO_BACKLOG63.md). [Tiefenanalyse](NANO_TRACE63.md) und [ausgeführte Rechenprüfungen](NANO_PROOFS63.md). Der Quellvergleich wurde nach dem dritten Commit von Gufo #2350 erneuert. Für 50 TG müssen bei unveränderter Ausbeute von Nano-PP 26,12 ms der 68,90 ms pro Runde entfallen. Selbst kostenloses Vorschlagen ergäbe rechnerisch nur 41,56 TG.

1. **Messbasis auf Test62-Nano-PP.** A0–A2 mit R0, D0 und I0 beginnen. A3 kann starten, sobald A0 die Vergleichsfälle festlegt. Die [Feldwerte](FIELD62.md) dienen als Rechenkontrolle. Für den Leistungsvergleich gelten [131.072 frische Textpositionen und mindestens 512 Ausgabetokens](BENCHMARK_PROTOCOL.md) im selben Lauf. Den Bildchat mit 134.073 Positionen und warme Folgeaufträge separat messen.
2. **D1–D3 und E0/E1 bzw. G1.** Vollständige Logits beim Vorschlagen vermeiden. Parallel die teuerste gemessene Stelle der vierzeiligen Zielprüfung angehen. I1 für vier Suchköpfe in einer Kachel und I2 für mehr als 131.072 Zellen isolieren.
3. **P0–P6.** Für 2.000 PP im Bildchat müssen bei unveränderten Bildkosten 127.056 weitere Positionen in 48,96 s verarbeitet werden. Dichte Produkte und Expertendurchsätze vor pauschaler Batch-Erhöhung. I3 für die späte Suche gesondert bewerten.
4. **L1–L4, R2 und Z1–Z3.** Sichere Texttreffer nach Bildern, Kostenregel für die Breite und persistente Tool-Ergebnisse im Mock. Nach Einzelversuchen die tatsächlich freizugebende Kombination mit dem vollständigen Chat und separat gegen Gufo prüfen.

**Erster Versuch mit zwei Vorschlagsquellen (R2).** L1 zählt zunächst sichere Texttreffer. Sobald D0 die Samplerkorrektur für den konkreten Zweig bestätigt, R0 die Quellen erfasst und A2 die Speicherreserve belegt, kann R2 mit diesen Treffern beginnen. Nach einem oder zwei MTP-Tokens nur den Rest der Kette aus bestätigtem Text ergänzen. Höchstens drei Vorschläge, vier Zielzeilen, vollständige Zielprüfung. Zunächst ohne Recycling (R1) gegen feste MTP-Breiten 1–3 und reine Kopie messen. [Ablehnung, Rücknahme und Tool-Rücklesen](NANO_BACKLOG63.md) müssen stimmen. Über die Übernahme entscheiden bestätigte Folgetokens pro Millisekunde und die Zeit bis zum korrekten Ergebnis.

### Neue Prioritäten für Nano · 23.12.2026

[Basalt, TensorFold, Gufo und vier Forschungsarbeiten](NANO_MULTISTEP63.md) · [CPU-Gegenproben](NANO_LAB63.md) · [15 zusätzliche Pakete](NANO_BACKLOG63.md#7-mehrere-quellen-und-gemeinsame-verifikation)

- **Direkt einplanen.** R0 in die Messung. R2 nutzt nach einem oder zwei MTP-Tokens einen passenden Textrest bei unveränderter Viererprüfung. R1 nimmt später verworfene Kandidaten als Vorschläge hinzu. Neuer 1-/2-Bit-Kopf H0 nur für den Draft im Vergleich zu D1. Zielprüfung, Experten und lange Suche bleiben parallel wichtig.
- **An den Gewinn koppeln.** R3 für wiederkehrende Struktur und R4 für eine alternative Prüfzeile. R5 wählt aus den nachgewiesenen Formen nach Ertrag pro Millisekunde. M0 prüft zuerst kostengünstige CPU-Vorbereitung. Fenster bis 32 Zeilen erst nach Prüfung der Rücknahme und Reserve.
- **Eigener Versuch.** F0–F3 für TensorFold-Nano. Fünf normalisierte Ausgaben, vollständiger 16er-Draftblock und begrenzte Historie bei unverändertem Zielkontext. Vor einer Kombination mit MTP die gesamte Nachführung und den zusätzlichen Prefill berechnen. H1 erst bei sicherem Ausschluss. M1 nur bei nachgewiesener Nichtresidenz und freien physischen Seiten.
- **Zielbeleg.** Vier Zeilen in 42,5 ms begrenzen auf 94,1 TG. Bei acht in angenommenen 60 ms erfordern 100 TG bereits sechs bestätigte Tokens im Mittel. Im kalten Bildchat müssen 134.073 Positionen einschließlich aller Bild- und Draftkosten in 53,63 bzw. 44,69 s durchlaufen. Sprache, Tools, Kopien und warme Treffer einzeln ausweisen.

Die folgende Übersicht ordnet die früheren Studien ein. Bei abweichender Reihenfolge hat der Backlog Vorrang.

**Priorität ab 23.12.2026 ist NemoChonk Nano.** [Analyse bis zu den HIP-Kerneln](NANO_HW63.md) mit Nachrechnung der Feldwerte, Gufo, Loom, Strata und Referenzpfaden. [Muse](MUSE_HW63.md) bleibt für später dokumentiert. [Flash Next](FLASH_PP63.md) bleibt Nebenpfad. Diese Runde umfasst Analyse und Dokumentation. Test62 bleibt unverändert.

Der aussagekräftigste Vergleich bei etwa 90k zeigt 65,70 gegen 41,04 ms pro Runde bei fast gleichem Ertrag. Das ergibt 35,13 gegen 55,74 TG. Der beobachtete Abstand von rund 50 Tok/s bei anderen Lasten ist kein pauschaler 130k-Wert. Bei 134.073 frischen Positionen mit neun Bildern fehlen Nano-PP noch 68,20 s bis 2.000 PP. [Gufo #2350](https://github.com/gufo-org/gufo/pull/2350) liefert konkrete Prefill-Ideen. [#2366](https://github.com/gufo-org/gufo/pull/2366) verbessert primär die Ausgabe der Qwen-Familie. Beide sind offene Entwürfe.

| Reihenfolge | Nächste Entscheidung | Nachweis |
| --- | --- | --- |
| 63A · zuerst | Auf Nano-PP die lange Runde in Ziel, Draft, Rücknahme, Kopien und Sampling aufteilen. Bei PP dichte Projektionen und Kopf aus `other_us` lösen. | HIP und Wandzeit je Form, 2/3/4 Verify-Zeilen, feste Breite und Samplingkontrolle. Takte, Speicher und tatsächlicher Dispatch. Erst danach den größten Zeitanteil auswählen |
| 63B · Decode | Direkten K/V-Zugriff gegen materialisierte F32-Zeilen vergleichen. Kleine MXFP4- und Q8-Produkte prüfen. | Bei den Übergängen 4/5 und 6/7 ändern sich GDP- bzw. Attention-Bedingungen. Keine pauschale Erhöhung auf sieben Vorschläge. Rücknahme, Masken und Tokenfolge absichern |
| 63C · Prefill | Bei zulässigem Speicher 2.048, 3.072, 3.276, 3.277, 4.096 Zeilen vergleichen. GDP-Projektion, Experten, Router und Rekurrenz getrennt bewerten. | Ab 3.277 wechselt die normale kompakte Kachel von 64 auf 128. W1/W2-Kopplung, Auslastung und Restkosten belegen. Kein blinder Wechsel auf 4.096 |
| 63D/E · Langkontext und Abnahme | Indexer, Top-k und Strides nur nach Messanteil ändern. Ziel im selben langen Lauf erreichen. | 131.072 frisch und 134.073 mit Bildern separat, Wiederholungen, vollständiges Präfix, Tools im Mock mit Rücklesen, keine Schleifen und kein Spill |
| Flash Next · +50 % PP | EXL3 mit 8.920 Textpositionen und 126.247 frischen Positionen mit neun Bildern. Expertenpipeline, dichte Produkte, GDN und Attention vor Kopfoptimierung. | Gegen Test60 rund 1.676 bzw. 1.473 PP. #2366 zeigt keinen PP-Sprung. [G64-Speichersperre](https://github.com/Griggelor/OwnGufo/blob/a01b574c7c865c01589392ffe25c15171b1daf8b/integrations/stock-studio/FIELD64.md#7-flash-next-systemstillstand) bleibt bestehen |

## Test63 · Technische Vorarbeiten

### Nano in Rulith beschleunigen

**Machbarkeit am 23.12.2026.** Gemeinsame Rechenverfahren lassen sich übernehmen. Ein direkter Austausch des Backends würde die gemessenen Rulith-Pfade für Cache, Bilder, Werkzeuge, Rollback und Sampling umgehen. Geplant sind einzelne, abschaltbare Änderungen an Rulith. Test62 bleibt die Referenz. [Gufo-Integration und Feldmessung](https://github.com/Griggelor/OwnGufo/blob/3534ca684dbe9b28393442b54c65ea1919638699/integrations/stock-studio/FIELD64.md#lemonade-mit-mtp) bleiben in OwnGufo. Bei Änderungen im Nano-Pfad Flash Next mit EXL3, Direct-Read und die eigenständigen Muse-Versuche schützen.

**Messbare Lücke.** Bei [zwei Agentenantworten mit rund 90k Promptpositionen](https://github.com/Griggelor/OwnGufo/blob/3534ca684dbe9b28393442b54c65ea1919638699/integrations/stock-studio/FIELD62.md#vergleich-zweier-langer-antworten-bei-rund-90k) lagen die Ausbeuten bei 2,308 Folgetokens pro Runde für Rulith Test61 und 2,288 für Gufo. Die Zeit pro Runde lag bei 65,70 bzw. 41,04 ms, die Ausgabe bei 35,13 bzw. 55,74 Tokens/s. Gufo brauchte in diesen Beobachtungen 37,5 % weniger Zeit pro Runde. Rulith misst Generierungszeit, Gufo näherungsweise HTTP-Dauer abzüglich TTFT. Aufgaben, Modellartefakte, MTP-Kopf, Sampling und Kontext sind nicht exakt angeglichen. Der Befund priorisiert die Kosten der Runde. Er identifiziert keinen einzelnen verantwortlichen Kernel.

**Zeitbudget bei unveränderter Ausbeute.** Die [adaptive Test62-Serie](FIELD62.md#weshalb-der-mtp-gewinn-klein-bleibt) lieferte 2.773 Folgetokens in 1.438 Runden zu 57,49 ms. Die beiden Ziele verlangen 38,57 bzw. 27,55 ms pro Runde. Wenn die in einzelnen Fenstern mit `decode_us` gemessenen 68–76 % repräsentativ wären und ausschließlich dieser Anteil schneller würde, müsste seine Zeit für 50 Tokens/s um 43–48 % und für 70 um 69–77 % sinken. Das ist eine Szenariorechnung. Die GPU-Anteile mehrerer möglicherweise überlappender Arbeitsschritte im selben Lauf messen.

| Reihenfolge | Umsetzung und Referenz | Abbruch oder Entscheidung |
| --- | --- | --- |
| 1. Kontrolllauf | Nano-PP als einziger Ausgangspunkt. Die wirksamen Samplingwerte je Anfrage, Quantisierung und Draftkopf festhalten. Das [Referenzprofil](FIELD62.md#nano-sampling-im-studio-vergleich) separat gegen Test62 prüfen. Nach festem Vergleich mit kopierfreien Vorschlägen das adaptive MTP einzeln dazunehmen. | Keine stillen Änderungen von Sampling oder Profil. Unterschiede im Checkpoint, MTP und Prompt markieren. |
| 2. Kleine Zielgraphen | Test62 zeigte in 34 kleinen Zielgraphen `compact=8 fused=0`. Zuerst klären, was `Q4R_NANO_FUSED34` im konkreten Build verhindert. Ablehnungsgrund und tatsächlichen HIP-Aufruf zählen. Für 2, 3 und 4 Zeilen ausgewählte IDs direkt in der Attention gegen F16-K/V nutzen. [Gufo-Beispiel](https://github.com/Griggelor/OwnGufo/blob/9886d5d175e40cac27d8c199f3ec2a4427e64595/src/models/nemochonk_nano/hip/nemochonk_kernels.hip#L2706-L2794) und [alternative Kernelwahl](https://github.com/Griggelor/OwnGufo/blob/9886d5d175e40cac27d8c199f3ec2a4427e64595/src/models/nemochonk_nano/hip/nemochonk_kernels.hip#L4275-L4290). | Die rechnerischen 128 MiB F32-Zwischenergebnisse bei vier Zeilen sind kein gemessener Speicherverkehr. Kontrollieren, dass die sichtbaren IDs und Masken stimmen, auch bei ungültigen oder lückenhaften Positionen. Bei schlechterer Gesamtlatenz oder abweichender Verifikation alten Pfad erhalten. |
| 3. Gemeinsame Grundkosten | MXFP4-Matrizen auf den tatsächlichen Tensorformen prüfen. Jeweils getrennt messen, ob [auf 2–4 Zeilen spezialisierte Expertenkernel](https://github.com/Griggelor/OwnGufo/blob/9886d5d175e40cac27d8c199f3ec2a4427e64595/docs/internal/models/nemochonk-nano/EXPERIMENTS.md#L59) und [zusammengefasste GDP-Schritte](https://github.com/Griggelor/OwnGufo/blob/9886d5d175e40cac27d8c199f3ec2a4427e64595/src/models/nemochonk_nano/nemochonk_engine.cpp#L1969-L2036) Lese- und Startkosten senken. Für den Prefill [gruppierte Experten und Wiederverwendung von Zwischenwerten](https://github.com/Griggelor/OwnGufo/blob/9886d5d175e40cac27d8c199f3ec2a4427e64595/src/models/nemochonk_nano/nemochonk_engine.cpp#L1783-L1815) prüfen. | Profil vor Portierung. Rekurrenzzustand nach akzeptierten und verworfenen Vorschlägen gegen die serielle Referenz prüfen. Keine Vermutung, dass mehrere benachbarte Tokens dieselben Experten wählen. [Gufo hat diese Variante verworfen](https://github.com/Griggelor/OwnGufo/blob/9886d5d175e40cac27d8c199f3ec2a4427e64595/docs/internal/models/nemochonk-nano/EXPERIMENTS.md#L30). |
| 4. Lange Kontexte | Ab 65.536 im [Gufo-Aufrufer](https://github.com/Griggelor/OwnGufo/blob/9886d5d175e40cac27d8c199f3ec2a4427e64595/src/models/nemochonk_nano/nemochonk_engine.cpp#L1455-L1486) die gefilterte Auswahl getrennt für Prefill und Decode prüfen. In Rulith über die echte Kausal- und Medienmaske absichern. Bei zu vielen Kandidaten vollständig nachberechnen. | [Gufo berichtet](https://github.com/Griggelor/OwnGufo/blob/9886d5d175e40cac27d8c199f3ec2a4427e64595/docs/internal/models/nemochonk-nano/EXPERIMENTS.md#L90) bei 262.144 Positionen nur rund 3 % mehr PP für diesen Einzelschritt. Bei 134.073 frischen Positionen müssen wir für 2.000 PP insgesamt von 135,24 auf 67,04 s kommen. Grundkosten schon im frühen Textabschnitt messen. |
| 5. Sampling auf der GPU | [Gekoppelte Tokenauswahl](https://github.com/Griggelor/OwnGufo/blob/9886d5d175e40cac27d8c199f3ec2a4427e64595/src/models/nemochonk_nano/nemochonk_runner.cpp#L158-L183) als eigener Versuch nach der Verifikation. Das bisherige Profil mit Top-k 20, Top-p 0,95 und Präsenzstrafe 1,5 schließt diesen speziellen Gufo-Pfad aus. | Gleiche Zielverteilung, paarweise MTP an/aus, Seeds und Rollback prüfen. Das Verfahren kann die konkrete Seed-Folge ändern. Für inkompatible Sampler, Vorgaben, Grammatiken und Logprobs aktuellen Pfad beibehalten, bis Parität belegt ist. |

Abnahme gemäß [Messprotokoll](BENCHMARK_PROTOCOL.md). Den kalten 131.072-Test, einen warmen Folgeauftrag und den realen Bildchat getrennt ausweisen. Zeit bis zur verifizierten Werkzeugwirkung und Wiederholungsschleifen prüfen. Ein höherer Kurzchat-Spitzenwert qualifiziert keinen neuen Standard. **NOT_RUN** für diesen Portierungsversuch und seine Wirkung auf der 8060S.

### Kontrollplan für Test63

**Kriterien für die Auswahl.** Exakt gezählte Eingabelänge, keine verdeckte Kürzung im Vergleichslauf, korrekte Werkzeugwirkung nach Rücklesen und gleiche oder bessere Zeit bis zum bestätigten Ergebnis. Beim Chat-Wörterbuch zwei Varianten einzeln gegen Gufos vorhandene Suche messen. Die erste ergänzt kürzere Treffer, die zweite durchsucht auch den Verlauf vor den jüngsten 16.384 Tokens. Einen eigenen Gufo-Bau nur für belegte Lücken in der Engine prüfen. Die folgenden Test63-Arbeiten bleiben der getrennt bewertbare Rulith-Pfad.

**Bisheriger Nano-Schwerpunkt.** Den Gewinn beim langen Aufbau sichern und die Zeit im Zielmodell senken. Für die beobachteten 134.073 Positionen fehlen noch 68,20 s bis 2.000 PP. Bei der beobachteten Ausbeute der adaptiven Variante muss die Runde für 50 TG von 57,49 auf 38,57 ms fallen. Eine breitere Suche nach Draft-Längen ist derzeit nachrangig. Kein neues Paket oder Wechsel des Standards beschlossen.

| Priorität | Versuch und Einfluss | Entscheidung |
| --- | --- | --- |
| 63A · Messbasis | Studio und PP wiederholt paaren. Gesonderte HIP-Messungen für Indexer, Top-k, Attention, Experten, GDP, Projektionen und MTP bei 16k, 64k und 131k. Prefill und 2–4 Zeilen getrennt. Zeitmessung ohne Diagnose wiederholen. | Vorab drei Lasten trennen. Kalt 131.072 Positionen, Gufo-ähnlich 131.072 vorhanden plus 2.048 neu und 128 Ausgabe, echter Bildchat mit Tools. Greedy und Studio-Sampling separat. Direkten Lauf ohne Draft mitführen. |
| 63B · Kleine Prüfungen | Bei gleichem PP und fester Breite den bestehenden direkten Zugriff auf ausgewählte K/V-Zeilen gegen die F32-Zwischentensoren stellen. Zielgraph und Draft explizit trennen. Feste Breite 3, dann 2, Kopierverhalten konstant halten. | Nur bei tatsächlichem Dispatch, unveränderten sichtbaren IDs, korrekter Maskierung und Logits sowie besserer Gesamtzeit übernehmen. Rückweg bei fehlender Unterstützung. Anschließend Kopien und adaptive Breite einzeln testen. |
| 63C · Grundkosten | Bei hoher MoE- oder GDP-Zeit zuerst Eingaben und Gewichte über mehrere Zeilen wiederverwenden, danach passende Matrixkacheln und fusionierte Rekurrenz prüfen. [Gufos Datenlayout und parallele Arbeit](FIELD62.md) als Referenz. | Keine zweite vollständige Gewichtskopie. Direct-Read, Projektor, Budget für VRAM und Host, F16-KV, Modell und Sampling erhalten. Mehrere Streams nur bei messbarem Gewinn und nach Synchronisationsprüfung. |
| 63D · Lange Auswahl | Bei hoher Indexerzeit Score und Selektion zusammenführen. Exakte konservative Schwelle, geordnete IDs, alle gültigen Zellen, Restblöcke und reproduzierbarer Rückfall. | Kontrollfälle direkt um 65.536, bei 131.072, für mehr als 4.096 gleiche Werte an der Grenze, leere Treffer, Überlauf und kausale Lücken. Keine ungeprüften Indizes an Attention. |
| 63E · Abnahme | Erst qualifizierte Änderungen verbinden. Mindestens drei wechselnde Paare, Streuung, Geräteparität, lange Antworten, Bildverständnis, Schleifen und isolierte MCP-Schreibaufgabe mit unabhängigem Rücklesen. | Keine Standardübernahme bei Verlust von Qualität oder innerhalb der Streuung. Die heutigen Prioritäten für Nano und Flash Next stehen im ersten Abschnitt. |

[Messprotokoll](BENCHMARK_PROTOCOL.md) · [Test62-Daten](../verification/analysis62/field62.json) · [Auswirkungen und Rückfallpfade](PLAN62.md)

**Getrennter Qualitätsvergleich für Nano.** [Mistral-Sampling und Studio-Schrittweite](FIELD62.md#nano-sampling-im-studio-vergleich) bei unverändertem Nano-PP prüfen. Die bisherige Serie bleibt die Vergleichsbasis für Änderungen an der Engine. Die Präsenzstrafe einzeln abstellen, dann das vollständige Referenzprofil testen. Min-p 0,01 bei Rundung getrennt von 0,005 ausweisen.

## Test62 · Ausgangslage vor dem ersten Gerätetest

2.000 Tokens/s für den vollständigen kalten Aufbau von 131.072 Positionen und mindestens 50, möglichst 70 Tokens/s Generierung im selben Lauf. Richtige Antwort und verlässliche Werkzeugwirkung sind Pflicht. Das frühere [Feldprofil](FIELD61.md) erreichte 657,62 PP bei 124.271 frischen und 2.048 vorhandenen Positionen sowie 33,57 TG über drei Antworten nahe 130k. Der [Agentenverlauf](FIELD61B.md) erreichte 37,92 TG bei bis zu 102.805 Positionen. Die Werte stammen aus verschiedenen Lastfällen.

Für den kalten Zielpunkt stehen 65,536 s zur Verfügung. Beim damaligen Ertrag von 2,298 Folgetokens pro Prüfung müssten die bisherigen 68,462 ms je Runde auf rund 46 ms für 50 TG oder 33 ms für 70 TG fallen. Selbst vier sichere Ausgaben je Runde ergäben bei unveränderter Dauer nur 58,43 TG. Höhere Trefferquote allein reicht für das obere Ziel nicht.

| Arbeit | In Test62 umgesetzt | Nächste Entscheidung auf der 8060S |
| --- | --- | --- |
| 62A · P0 | Zielwartezeit, MTP-Nachführung, Abtastung der Operatorzeiten, getrennte Breiten- und Routenbelege. | Zuerst uninstrumentierte Paarläufe. Bei unklarer Ursache separat messen. Zeit von Zielgraph und MTP nicht doppelt zählen. |
| 62B · P0 | Gruppierter F16-Gather in der PP-Variante. Getrennter HIP-Versuch mit garantierter Top-k-Schranke. CPU-Vergleich realer ID-Sichten und Masken. | Tatsächlichen Dispatch, Spitzenbelegung und Antworten prüfen. Nur bei gleicher Qualität und schnellerem Gesamtauftrag weiterführen. Den Top-k-Sonderpfad zunächst mit geordnetem Referenzvergleich testen. |
| 62C · P0 | Wiederverwendung dichter MTP-Zeilen, bedingtes Auslassen von Sampler-Kopien und explizite Anpassung unter Slot-Tabellen in der MTP-Variante. | Gleiche Station im Chat, gleiche Sampler. Breite und Ausbeute je Modellrunde auswerten. Kopien, Vorlage, Replay und fehlerhafte Ausgaben abgrenzen. |
| 62D · P0 | HTTP-Routen getrennt. Budgetfehler reproduziert. Isolierte Tool- und Schreibtests wiederholt. | Den ersten echten Fehler vom Rohaufruf bis zum Rücklesen lokalisieren. Clientstand dokumentieren. Keine Wiederholung eines unbestätigten Schreibbefehls ohne Lesen. |
| 62E · begrenzt | Bild-Callback im gemeinsamen Pfad zeitlich erfasst. Flash Next behält seine bestehenden Vorgaben. Muse zurückgestellt. | Neun Bilder bei vergleichbarer Cachelage prüfen. Nur einen belegten, günstigen Eingriff weiterverfolgen. |

## Test62 · Ursprüngliche Auswahlkriterien

1. **Prefill vor Detailoptimierungen.** Für Standard und PP kurze und lange Last trennen. Testpunkte bei 16k, 32k, 64k und 131.072, optional 220k. Inkrementelle 2.048 bei vorhandenem Präfix separat. Von 657,62 auf 2.000 PP müssten unter vergleichbaren Bedingungen etwa 67 % der bisherigen Gesamtdauer entfallen. Einen Teilpfad mit geringerem Anteil kann man allein durch seine Beschleunigung nicht zum Ziel bringen.
2. **Wenn Indexer und Auswahl dominieren**, den von Gufo gezeigten gemeinsamen Score- und Auswahlpfad als eigenständige HIP-Arbeit vorbereiten. Gleiche Score-Arithmetik, konservative Schranke, vollständige sichtbare Zellmenge, nachgewiesene Puffergrenzen und geordneter Referenzvergleich. Der Test62-Filter arbeitet noch nach dem Schreiben der Scores.
3. **Wenn die Grundkosten dominieren**, nach dem Anteil der Expertenmatrixprodukte, der dichten Projektionen und der Rekurrenz priorisieren. Ohne neue Gewichte zuerst Wiederverwendung und Speicherzugriffe von MXFP4 untersuchen. Direct-Read unverändert halten. Skalen nur nach vollständigem verlustfreien Nachweis anders verpacken.
4. **Decode nach Kosten pro korrektem Token.** Standard und MTP vergleichen, dann gegebenenfalls feste Breiten 1, 2 und 3 sowie echten Direktlauf ohne aktiven Draft-Graphen. Bei hohen Zielkosten die kleinen Verifikationsbatches untersuchen, bei hohen Draftkosten den Kopf. Verzweigte Greedy-Entwürfe erst nach korrekter Behandlung gesampelter Verläufe erwägen.
5. **Freigaberegel.** Mindestens drei wechselnde Paare, Median und Streuung pro Lastfall, identische Eingaben und Modellparameter. Unter ungefähr 5 % oder im Streubereich zurückstellen. Bei falschen IDs, zusätzlichen Wiederholungen, Medienfehlern oder verlorenen bzw. doppelten Änderungen zurücknehmen. Erst einzeln qualifizierte Vorteile kombinieren. [Vollständiges Protokoll](BENCHMARK_PROTOCOL.md)

## Was Test61 abdeckt

| Teil | Umgesetzt und überprüfbar | Noch offen |
| --- | --- | --- |
| 61a · Argumente | Abschließender Abgleich mit Werkzeugliste, JSON und unterstützten Schemaregeln. Die früheren Gegenbeispiele und zusätzliche UTF-8-Fälle sind verbindliche Regressionstests. | Umfangreiche produktive Schemas, insbesondere bisher abgewiesene Regeln, mit bereinigten Beispielen prüfen. |
| 61b · Streaming | Die Serverausgabe hält Werkzeugdaten bis zum Abschluss der Gruppe zurück. HTTP und SSE für Chat Completions und Responses sind separat geprüft. | Wie Studio Fehler, Verbindungsabbrüche und aus Text rekonstruierte Aktionen verarbeitet. |
| 61c · Diagnose | `Q4R_TOOL61` trennt Rohprüfung, Parser und Freigabe. Lokale Auswertung ohne Argumente. Der Testclient zählt erneute Schreibversuche und prüft das Ergebnis. | Clientempfang, tatsächliche Grammatikwirkung, Werkzeugannahme und Rücklesen im gemeldeten Einsatz. |
| 61d · Speichern | Lokaler MCP-Testdienst, SQLite, neue Sitzung, Neustart, unveränderte Nachbarfelder, zwei Eingabewerte und absichtliche Fehler vor und nach Commit. | Die echte Studio- und Home-Assistant-Kombination. Keine Wiederholungslogik des Testclients in den Inferenzserver eingebaut. |
| 61e · Nano | Zulassungsbedingungen und tatsächliche Vorschläge protokolliert. Schleifensignal vom Breitenlernen getrennt. Frühe Pause der Kopiersuche optional. | In Test61 sperren zwei vorhandene Slot-Tabellen die Automatik. Wirksame Grenzen und Herkunft prüfen. Für Test60 weiter ungeklärt. |
| 61f · Inferenz | Testprogramm für gematchte Vorlagen, Tokenfolgen und Sampler. Kontrollierte Eingaben zum Abgrenzen der Ausgabeprüfung. | Freie Generierung mit echten Gewichten, produktivem Template, mehreren Seeds und gemessener Drafter- und Kopiernutzung. |
| 61g · Hyperconnections | Host-Abgleich mit FP64, CPU-Logit-Prüfung bei mehreren Formen und Diagnose vor HIP-Kernelstarts. | Tatsächlicher Dispatch, Synchronisation, Tensoren, volle Modellausgaben und Geschwindigkeit auf gfx1151. |
| 61h · Flash und Muse | Zusätzliche Routenstatistik, Auswertung alternierender Paare und bestehende Regressionskontrollen. | Erste Feldläufe ausgewertet. Originalkontrollen hinzugefügt. Gepaarte Flash-Messungen fehlen. Muse-Optimierung zurückgestellt. |

## Test62 · Ursprünglicher Kontrollplan

**Entscheidung vom 22.12.2026.** [17 Antworten auf der 8060S](FIELD61.md) und der [Vergleich mit Loom, Gufo, Strata, Talus und Rulith](STRIX62.md) begründen die folgenden Versuche. Test61 bleibt die Referenz. Die isolierten Vorstudien sind vorhanden. Alle Laufzeitänderungen in dieser Tabelle sind noch offen.

| Rang | Nächster Versuch | Welche Entscheidung das Ergebnis erlaubt |
| --- | --- | --- |
| P0 · Werkzeugverlauf | [Das 400-Muster aller 26 Nano-Antworten](FIELD61B.md) passt zu [Studio #24800](https://github.com/unslothai/unsloth/pull/24800). Budgetanfragen mit 1–5 Aufrufen und echte Generierung nach Route trennen. Fehlendes oder verspätetes Ergebnis und echte Fortsetzung getrennt testen. | Korrekte Platzberechnung und vollständige Ergebnisweitergabe bestätigen. Die abgewiesenen Zählanfragen allein belegen keinen Schreibfehler. Keine automatische Wiederholung. |
| P0 · Speicherung | Den isolierten Helper-Versuch weiterführen. Unter identischem Katalog freie Ausgabe und erzwungene Feldreihenfolge, vollständige und partielle Konfiguration, Bestätigungsparameter und Mehrzeiler prüfen. Zusätzlich 53 Byte, 2 und 20 KB, mehrere Aufrufe, leerer, fehlender und `null`-Inhalt, UTF-8-Grenzen und offener Thinking-Block. | Erfolg nur bei genau einer beabsichtigten Änderung, erhaltenen Nachbarfeldern und korrektem Rücklesen nach Neustart. Keine Ausführung aus Thinking oder unvollständigen Gruppen. Formal korrekte Freigabe und tatsächliche Weiterleitung separat prüfen. |
| P0 · Nano-Breite | Die anliegenden Slot-Tabellen, deren wirksames Limit beim Sampling und die Herkunft nachweisbarer Startvorgaben prüfen. Unbekannte oder explizite Vorgaben einschließlich Null und `STRIX_SPEC_QSCALE` respektieren. Isoliert mit freier Steuerung, ausgeschaltetem Draft und festen Breiten 1 / 2 / 3 testen. Kontrollieren, welcher Pfad wirklich lief. | Bei nachgewiesenen Standardvorgaben eine Regelung unterhalb der vorhandenen Obergrenze erproben. Kein stilles Überschreiben und keine Änderung für andere Modelle. Falls eine angeforderte feste Breite nicht ankommt, ist der Breitenvergleich ungültig. |
| P0 · Nano-Prefill | Gleiche Eingabe bei 32K, 128K und ca. 220K. Kalten Start, 2.048 neue Positionen bei festem Präfix und Wiederaufnahme nach Checkpoint unterscheiden. Zielmodell allein gegen MTP. Indexer, Top-k, Masken, Attention, HC und Nachführung mit GPU-Ereignissen oder synchronisierter Diagnose trennen. | Erst bei belegtem Anteil einen passenden Kernel prototypisieren. Ausgewählte Indizes, Gleichstände, Masken, Logits, Toolqualität und Speicherverbrauch kontrollieren. Die abfallende Rate pro Abschnitt und die Gesamtzeit müssen sich verbessern. |
| Begleitversuch · Flash Next | Neun Bilder bei 126.247 Positionen, gleicher Build, identische Mediengeometrie, Bild-Callback und MTP-Nachführung zeitlich trennen. | Nur eine belegte lokale Ersparnis übernehmen. Medienautomatik, vollständige Präfixübernahme, VRAM-Prüfung und geparktes DFlash2 beibehalten. |
| Zurückgestellt · Muse | Original und Test61 erreichen im ersten kurzen Prompt rund 475 t/s PP. Kein neuer Optimierungsversuch in dieser Runde. | Lade-, Ausgabe- und Pfadkontrollen bleiben. Spätere lange Agentenmessung separat entscheiden. |
| P2 · Übertragbarkeit | Wenn das direkte A/B die Lücke nicht erklärt, alternative Gewichtsformate und passende separate MTP-Köpfe in einem eigenen Versuchsaufbau prüfen. Beispielsweise Nano UD-Q4_K_XL plus Q8_0-Kopf, sofern vom Testpfad unterstützt. | Gewichtsformat, Sampling und Engine jeweils einzeln variieren. Nur kompatible Varianten mit Lizenzklärung, Parität und belastbarem Vorteil weiterverfolgen. Kein stiller Austausch der Studio-Modelle. |

**Messregel.** [Protokoll](BENCHMARK_PROTOCOL.md) anwenden. Mindestens drei wechselnde Paare je Variante mit denselben Eingaben, KV-Typen und einer dokumentierten Leistungsgrenze. Für numerische Kontrollen identische Seeds verwenden. Bei zeitbasierter Wahl mit Sampling die zulässige Seed-Voreinstellung beibehalten und die wirksame Wahl nachweisen. Einzelzeiten, Median und Streuung angeben. Als Arbeitsziel für eine spürbare Änderung mindestens 5 % weniger Zeit in der betroffenen Aufgabe **und** einen Abstand über der Messstreuung ansetzen. Kleinere Effekte gesondert dokumentieren. Korrektheitsreparaturen unabhängig von diesem Leistungsziel bewerten. Profiling mit Synchronisation und regulären Durchsatz in getrennten Läufen bestimmen.

## Vorstudien und Schutzmaßnahmen

**[Priorität für Nano nach der manuellen Kontrolle](../verification/test62/README.md)** · Die Änderung blieb aus. Eine verlorene Rückmeldung allein erklärt diesen Vorfall nicht. Im [kontrollierten Versuch](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51020390697) gelang der Transport mit und ohne `MandatoryBPS`. Zwei fest vorgegebene Feldreihenfolgen endeten dagegen mit `interrupted`. Als Nächstes Reihenfolge und Pflichtfelder des tatsächlich wirksamen Schemas an einem isolierten Nachbau vergleichen. Bei frühem `action` prüfen, ob `helper_id` und `config` noch erzeugt werden können. Mit echter Tokenisierung und freier Generierung je Modell messen, ob der Auftrag vollständig bleibt, der Client ihn weiterleitet und der Dienst ihn annimmt. Fehlende Lesebestätigung, Unterbrechung und offener Flow separat zählen. Keine Schlüsselwerte aufzeichnen. Erst nach Reproduktion über eine gezielte Änderung an der Grammatik entscheiden.

**[Teiländerung und Rücklesen](../verification/test62/README.md)** · [Schnitt vor bzw. nach dem Minus im Vorlagentext geprüft](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51018390721). Im isolierten Vergleich vollständige und auf `config.state` begrenzte Updates aus gleichem Ausgangszustand mit identischem Werkzeugkatalog testen. Erhaltene Metadaten und gespeicherten Vorlagentext nach erneutem Laden separat prüfen. Fehlende Optionen, offener Flow, abgelehnter Auftrag, bestätigter Abschluss ohne Rücklesung und nachgewiesene Abweichung getrennt erfassen. Ein plausibler Sensorwert reicht für den Nachweis der Konfigurationsänderung nicht aus. Keine automatische Wiederholung bei unbekanntem Ergebnis.

**[Werkzeugnamen nach oMLX #6647](../verification/test62/README.md)** · [32 zusätzliche Fälle](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51017080187) bestanden. Bei gewöhnlichen Studio-IDs und beim künstlichen Bindestrich-Fall blieb der vollständige Name auch neben einer zulässigen Kurzform erhalten. Für den nächsten isolierten Lauf lokal vergleichen, ob Katalog, generierter Name, Serverausgabe und Studio-Zuordnung zum beabsichtigten MCP-Werkzeug übereinstimmen. Das Entfernen des Präfixes bei der normalen Zuordnung berücksichtigen. Nur Gleichheit und Fehlerkategorie festhalten. `unknown_name` zeigt einen fehlenden Katalogtreffer, `parser_name` eine Abweichung zwischen Rohaufruf und Parser. Bei unverändertem Namen Schema, Bestätigung und Rücklesen priorisieren. Ohne reproduzierte Abweichung keine automatische Umbenennung.

**[Vorstudie vom 22.12.2026](../verification/test62/README.md)** · [52 kontrollierte Fälle auf Test61](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51012805778) und sechs direkte Schemafälle bestanden. Eine veraltete, geschlossene Werkzeugbeschreibung kann eine formal vollständige Anfrage zurückweisen. Ein offenes Schema kann einen ungültigen Bestätigungswert passieren lassen. Deshalb clientseitige Ablehnung, `schema_mismatch` und `BPS_ACKNOWLEDGMENT_REQUIRED` getrennt erfassen. Die weitere Feldrückmeldung bestätigt einen Flash-Update-Aufruf für den Schwellenwert-Helfer und eine gesonderte Auswertung. Für die nächste Messung lokal je Schritt festhalten, ob das angebotene Schema `BestPracticeKey` kennt, ob der Client den Aufruf weiterleitet, ob der Dienst eine Lesebestätigung verlangt und ob das Ergebnis nach erneutem Laden stimmt. Nur Kategorien und Zähler erfassen. Keine Rückschlüsse auf die weggefallenen Nano-Aufrufe aus dem Erfolg des Vergleichsmodells.

1. **Schreibfehler lokalisieren.** Mit Test61 im isolierten Testsystem zuerst Nano und Flash Next aus demselben rückgesetzten Zustand vergleichen. Bei `invalid_tool_call` Fehlerkategorie und anonymisierte Schemaform sichern. Bei `validated` und ausbleibender Änderung zuerst Clientempfang, gewähltes Werkzeug, Dienstfehler und Speicherort prüfen. Ohne Zähler die verwendete Vorlage und vorherige Fehler prüfen. Bei unklarer Bestätigung lesen, bevor ein weiterer Versuch zugelassen wird. Bei falscher oder doppelter Wirkung den Versuch stoppen.
2. **Nur die nachgewiesene Grenze ändern.** Ein legitimes, abgewiesenes Schema bekommt einen kleinen Positiv- und Negativtest vor einer Erweiterung. Eine falsche, aber formal gültige Berechnung braucht den Vergleich von Vorlage, Sampler und Modell. Eine falsche Anzeige trotz korrekter Daten braucht einen getrennten Clientnachweis. Ein kombinierter künstlicher Token mit zusätzlichem Stoppsuffix löste im Versuch bereits vor dem Parser einen Grammatikfehler aus. Vor einer Änderung an der Grammatik echte Tokenisierung und Triggerfolge nachweisen.
3. **Nano im langen Chat.** Die nachgewiesene Sperre im isolierten Versuch kontrollieren. Danach Breiten 1, 2 und 3 bei tatsächlich aktiver Steuerung sowie Direktpfad und Kopiersuche getrennt vergleichen. Die frühere 409-Token-Periode im Thinking und legitime Wiederholungen in Tabellen, Code und Werkzeugantworten getrennt bewerten. Vollständigkeit und Zeit bis zur korrekten Änderung entscheiden.
4. **Strix-Messungen priorisieren.** Bei reproduzierbaren Qualitätsabweichungen zuerst Form, HC-Pfad und Logits abgleichen. #35314 erst bei passendem Matrixpfad isoliert testen. Bei stabiler Korrektheit zuerst Nano bei 131.072 Positionen und im Agentenlauf testen. Flash-Medienmessung nur begleitend. Mindestens drei wechselnde Paare je Variante. Keine Übernahme eines Geschwindigkeitsgewinns innerhalb der Messstreuung.
5. **Geschützt bleiben** der direkte Lader, VRAM-Prüfung, Flash-Paar und Medienwechsel, vorhandene Nano- und Muse-Pfade, frühere Pakete und explizite Einstellungen. Die Gufo-Vorschläge #2273, #2274 und #2277, größere Muse-Prüfbreiten sowie neue automatische HIP-Experimente bleiben zurückgestellt.

## Ursprüngliche Ziele und Abnahme von Test61

| Priorität | Arbeit | Kriterium für die Übernahme |
| --- | --- | --- |
| P0 · 61a | Zuerst die beiden [Parser-Messungen](../verification/analysis61/README.md) zu verbindlichen Regressionstests ausbauen. Tool-Name, ID, vollständiges einzelnes JSON-Objekt, doppelte Schlüssel, Pflichtfelder, Typen und zulässige Werte am Ende prüfen. Schemaabdeckung offenlegen. Kein stilles Ergänzen, Umdeuten oder Reparieren von Argumenten. | Alle bisherigen positiven Fälle bleiben erhalten. Ungültige, abgebrochene und unvollständige Aufrufe dürfen keine ausführbare Aktion und keine Erfolgsmeldung ergeben. Gleiches Verhalten bei allen Teilungen, bei einem und mehreren Werkzeugen. |
| P0 · 61b | Den letzten gültigen Teilstand bei ungültigem Ende verwerfen. Werkzeugdaten vor Freigabe prüfen, auch bei Streaming. Für Chat Completions und Responses explizite, vom jeweiligen Client verstandene Fehler bzw. unvollständige Ergebnisse testen. Sichtbaren normalen Text weiter streamen. | Kein aktionsfähiger Teilaufruf vor erfolgreichem Abschluss. Bei Limit, Abbruch, defektem zweitem Aufruf oder Verbindungsverlust keine unkontrollierte Teilwirkung. Reale HTTP- und SSE-Tests inklusive Studio-Adapter, native strukturierte und aus Text rekonstruierte Aufrufe getrennt. |
| P0 · 61c | Lokal korrelierbare Diagnose pro Anfrage, Aufruf und Versuch. Getrennte Zähler für Generierung, Grammatiktrigger, Parser, Ausgabe, Client, MCP-Annahme, Schreibbestätigung und Rücklesen. Fehlerkategorien für unbekanntes Werkzeug, Schema, ungültiges Escape, Abbruch, leeres Ergebnis, Duplikat und Abweichung. | Erste fehlerhafte Grenze lässt sich in jeder absichtlich gestörten Testkette finden. Ohne passende Client-/MCP-Messung lautet der Status unbekannt. Keine Rohtexte, geheimen Werte, Promptteile oder stabilen Inhaltskennungen in Logs. |
| P0 · 61d | Lokalen MCP-Testdienst mit synthetischer Sensorberechnung, persistenter Testablage und bekannten Eingabewerten ausführen. Fehler vor und nach dem Schreiben simulieren. Unveränderte Ergebnisse und wiederholte identische Aufrufe im Client erkennen, getrennt von Tokenwiederholungen. | Genau eine beabsichtigte Änderung. Konfiguration nach neuer Sitzung und Neustart laden, Formel und Ergebnis prüfen. Bei unklarer Bestätigung erst lesen, keine blinde Wiederholung eines Schreibzugriffs. Keine Änderungen am echten Hausautomationssystem. |
| P1 · 61e | Nano-Zulassung mit Gründen je Bedingung, tatsächliche MTP-Breite, aktive Kopierquelle und Verhalten nach Schleifen messen. Ausgaben mit Schleifen vom Lernsignal separieren. Bisherige Erkennung mit einem früheren begrenzten Eingriff im Thinking vergleichen. | Zwei Feldstarts mit `active=0` erklären können. Explizite Einstellungen erhalten. Keine falsch abgebrochenen legitimen Wiederholungen in Code, Tabellen oder Werkzeugergebnissen. Keine automatischen Schreibwiederholungen. |
| P1 · 61f | Mistral-Referenz und Studio-Profil bei identischem Verlauf und Werkzeugangebot vergleichen. Effektive Vorlage, gerenderte Tokenfolge, Rollen, IDs, Thinking, Grammatik und Sampler prüfen. Erst Direktpfad, dann MTP und getrennt Kopierpfade. | Richtiges Werkzeug, semantisch identische Argumente, korrekte Antwort auf Werkzeugfehler und persistierter Zustand pro Fall. Qualitätsunterschiede mit mehreren Seeds wiederholen. Keine stillen Änderungen von Sampling oder Kontext. |
| P1 · 61g | Hyperconnections auf gfx1151 getrennt prüfen. Erst Referenz gegen aktuellen Rechenweg, dann bei nachgewiesenem Bedarf generischen Small-K-Pfad aus [#35314](https://github.com/ggml-org/llama.cpp/pull/35314) isoliert untersuchen. | Tatsächlich ausgeführter Kernel und effektive Form nachgewiesen, keine unerklärte numerische oder funktionale Abweichung. Kein globaler 64er-Deckel und keine automatische Übernahme ohne diese Daten. |
| P2 · 61h | Flash Next mit Bildhistorie vor weiteren Textoptimierungen prüfen. Muse-Abruf und lange Werkzeugfolgen nachmessen. | Mindestens drei alternierende, vergleichbare Paare je Variante. Gesamtzeit, Korrektheit, Speicher und Unterschiede je Paar veröffentlichen. |

## Kleine Versuchsreihe vor dem großen Vergleich

1. **Ausgabe isolieren.** Dieselbe synthetische Rohantwort direkt, in jedem Zweiteilungspunkt und stückweise verarbeiten. Ergänzen um echtes UTF-8, getrennte Mehrbytezeichen, lange mehrzeilige Formeln, geschachtelte Objekte, null, leere Werte, Parallelaufrufe mit ähnlichen Namen, doppelte IDs, falsche Zielentität, fehlendes Ende und Abbruch nach dem ersten Aufruf. Mit und ohne Grammatik nur im Testsystem vergleichen. Ausgabe nach erneuter Serialisierung und Rückgabe in der nächsten Chatnachricht prüfen.
2. **Aktion verifizieren.** Synthetischer Sensor startet bei `x + 1`. Auftrag auf `2 * x + 3` ändern. Bei x = 4 müssen 11 statt 5 erscheinen, bei x = 0 muss 3 erscheinen. Unveränderte Nachbarfelder, Versionszähler, genau ein Commit, Rücklesen nach Neustart und Neuberechnung prüfen. Eine reine Laufzeitänderung, eine fälschliche Erfolgsantwort und eine verlorene Antwort nach Commit müssen unterscheidbar sein.
3. **Modell und Inferenz trennen.** Kurzer Fall, langer Werkzeugverlauf, dann derselbe Verlauf mit Bildern um 130k. Gleiches Modell, Quantisierung, Werkzeuge, Versionsstand, Cachelage und Tokenbudget festhalten. Direkt gegen MTP ohne Wörterbuch, anschließend MTP mit erlaubter Kopiensuche und einzeln fixierten Breiten 1, 2 und 3. Nur tatsächlich ausgeführte Pfade werten. Flash Next als unabhängige Kontrolle am identischen Testzustand. Bei bleibendem Unterschied eine weitere Referenzengine mit gleichen Gewichten gegenprüfen. Keine privaten Chats an externe APIs übermitteln.
4. **Sampling bündeln und auflösen.** Deterministische Referenz getrennt von der Produktionsstichprobe. Zuerst Studio gegen das veröffentlichte Mistral-Trio bei sonst gleichen Parametern. Dann Top-k und Presence Penalty einzeln neutralisieren. Bei deutlichem Effekt die drei Sampler getrennt variieren. Zunächst fünf fest protokollierte Seeds pro Kandidat, auffällige Fälle mit mindestens zwanzig Seeds nachprüfen. Bei automatischer Anpassung zusätzlich den offenen Seed prüfen. Ein Seed erzwingt keine identische Zufallsfolge über verschiedene Drafter.
5. **Numerik separat messen.** Text ohne Projektor, Text mit Projektor, dann Bildpräfix. Batch 2.048 fest, Microbatch 32, 64, 65, 128, 256, 512, 1.024 und 2.048. Danach Batch bei fester Microbatch 64 variieren. Größere Werte bis 8.192 nur bei zulässigem Speicher und nachgewiesener effektiver Größe. Kalt und warm trennen. Eingabe- und Werkzeuggrenzen mit den gleichen vorgegebenen Tokenfolgen vergleichen. Shapes und Dispatch, NaN/Inf, absolute und relative Fehler, Top-1/5, Logit-Abstand und erste Greedy-Abweichung protokollieren. Toleranzen zuerst aus Referenzwiederholungen bestimmen. HC einzeln gegen FP32 prüfen, danach das vollständige Modell. Treiber, HIP, rocBLAS, KV-Typ, Gewichte und Bildencoder festhalten.
6. **Performance schützen.** Test60 original, Test61 mit einzeln deaktivierbaren Änderungen, bei Bedarf Test59. Flash-Text mit Einzel-MTP und beiden Paarreglern prüfen. Flash-Bild mit Test60-Automatik, deaktivierter neuer Vision-Steuerung und festen Breiten prüfen. Für Muse tatsächlichen Langlauf mit Bearbeitung, Prosa und strukturierter Ausgabe erfassen. Synchronisierte Diagnose separat vom Durchsatz messen. Neue Speicher- oder Kernelversuche, Gufo #2273/#2274/#2277 und breitere Muse-Verifikation bleiben bis zum Nachweis eines relevanten Engpasses zurückgestellt.

Für einen Kandidaten die erfolgreichen, misslungenen und nicht beurteilbaren Aufgaben getrennt zählen. Pro Variante Erfolgsanteil beim ersten Versuch, falsche oder doppelte Schreibvorgänge, Zahl der Wiederholungen, Zeit bis zur verifizierten Änderung, TTFT, Prefill, Decode und Speicher berichten. Fehlerfälle samt Zeitaufwand sichtbar lassen. Jede unbeabsichtigte Schreibwirkung sperrt den Kandidaten. Der [bisherige Bau](PORTABLE.md) bleibt unverändert verfügbar.

## Rückblick auf Test60

**22.12.2026** · [Prüfstatus](STATUS.md) · [Test60-Betrieb](BUILD60.md) · [Quellen und Begründung](STRIX60.md) · [Versuchsaufbau](../verification/analysis60/README.md)

**[Test60](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069462/artifacts/17495895894) ist als experimentelles Studio-Paket geprüft.** [Test59](BUILD59.md) bleibt die Kontrolle für die noch ausstehende Radeon-Serie. Für die Entscheidung zählen Zeit bis zum ersten Token, Zeit bis zur vollständigen korrekten Antwort, Wiederverwendung und Speicher bei identischer Aufgabe. Ein Vorsprung von ein bis zwei Prozent ohne stabilen Vorteil im Gesamtverlauf reicht nicht für eine Übernahme.

### Umsetzung in Test60

| Bereich | Umsetzung in Test60 | Nächster entscheidender Versuch |
| --- | --- | --- |
| 60a · Werkzeuge | Fehlerkategorie ohne Eingabetext, exakte Zuordnung von Aufrufen und Ergebnissen sowie eine abschaltbare, standardmäßig inaktive Fortsetzung. HTTP-Prüfungen mit synthetischen Nachrichten. | Fehlgeschlagene Anfragen vor dem ersten Slot separat zählen. Prüfen, ob der Studio-Client tatsächlich den passenden Platzhalter sendet. Keine automatische Wiederholung. |
| 60b · Flash-Text | Das Paar startet bei MTP. Direkter Zielpfad und DFlash2 bleiben erreichbar. Jede Quelle erhält einen eigenen Zeit- und Tokenzähler. | Zuerst Test59, Test60 und Einzel-MTP kontrolliert vergleichen. Zwischen aktivem Paar und altem Regler wechseln, damit sich Kosten der Gewichte und Kosten der Auswahl trennen lassen. |
| 60c · Nano-Prefill | Der F16-Versuch gruppiert nur die Attention in bis zu 2.048, 1.536, 1.024 oder 512 Zeilen. Der Eingabebatch bleibt erhalten. Der Projektor allein verhindert den expliziten Versuch nicht. | Vor und hinter den [Formgrenzen](STRIX60.md) den tatsächlichen Dispatch belegen, Masken, Positionen, ausgewählte Indizes und Ausgaben abgleichen. Kalten und warmen Lauf trennen. |
| 60d · Nano-Decode | MTP-Breiten bis drei nach gemessener Zeit je Token. Textprüfung bei geladenem Projektor. Aus faf abgeleitete separate Werkzeugansicht als eng begrenzter Versuch. | Breite drei, eins, zwei und direkte Ausgabe vergleichen. Kontrollieren, dass die Auswahl lernt, die Schleifensicherung greift und echte Bildhistorie keinen zusätzlichen Textzugriff bekommt. |
| 60e · Flash mit Bildern | Im bestehenden Medienpfad Zeit und Ausbeute vergleichen. Geparkter zweiter Drafter und Rückkehr zum Textpaar bleiben erhalten. | Gleiche Position um 126k, zweites Bild, reiner Text. Encoderzeit, neue und wiederverwendete Tokens, Restkosten residenter Gewichte und Bildpositionen getrennt bewerten. |
| 60f · Muse | Positionsabhängige Kosten bis sieben exakte Vorschläge, Trefferpotenzial acht bis 15 ausschließlich beobachten. Bestehende synchronisierte Prefill-Messung separat nutzen. | Bei echten Dateidifferenzen, Prosa und strukturierten Antworten messen. Ohne häufige lange Treffer keine Erweiterung auf 16 Prüfzeilen. Die vorliegende lange Serie gehörte Nano. |
| 60g · HIP | Aus hipEngine die Trennung von W1 und W2 als Versuch übernommen. Eigene Implementierung mit getrennten W1-Listen und weniger lokalem Speicher für kurze Kacheln. W2-Reihenfolge und Rechenweg bleiben erhalten. | Zuerst Zeitanteil von W1 bestimmen. W1 allein gegen denselben Paarpfad prüfen. Bei dominantem Indexer oder Attention erst dort einen getrennten Versuch beginnen. |

### Ursprünglicher Test60-Plan auf der Radeon 8060S

1. **Unveränderter Studio-Start.** Dasselbe Modell, dieselben Drafter, identische Kontextpositionen, Bilddaten und Samplingoptionen. Je Familie mindestens drei gepaarte Wiederholungen in wechselnder Reihenfolge. Ersten Kaltstart separat behandeln. Eine abgebrochene oder durch den Wiederholungsschutz verkürzte Ausgabe gilt nie als Zeitgewinn.
2. **Flash Next.** Die [Kostenprobe](../verification/analysis60/probe_cases.csv) zeigt eine wichtige Grenze. Wenn MTP im Vorteil ist, sinkt der Aufwand für Erkundung. Bei kurzen Abschnitten mit schnellem Direktpfad oder DFlash2 kann der neue Regler zu lange bei MTP bleiben. Die nächste Anpassung der Probenfrequenz setzt mehrere reale Paarvergleiche voraus.
3. **Nano und Muse.** Offenen Seed bei realistischem Sampling getrennt von deterministischer Referenz prüfen. Neue Eingaben bei vergleichbarer Tiefe von 128k bis 187k messen. Für Muse einen verifizierten langen Agentenlauf erfassen. Bei den Werkzeugen nur Ursache und Zähler weiterverwenden.
4. **GPU-Versuche einzeln.** Für Nano die Attention bei F16 und die W1-Zuordnung getrennt prüfen. Dispatch und Parität, Speicherreserve, Folgeantwort und reale Gesamtzeit müssen passen. Erst danach Kombination oder automatische Aktivierung erwägen. Solange dies offen ist, bleiben beide aus.
5. **Entscheidung.** Nur wiederholte Vorteile bei unveränderter Funktion übernehmen. Bei einer Abweichung im vollständigen Ergebnis zuerst die Teilfunktion abschalten und mit dem Originalpaket gegenprüfen. Die Gufo-Vorschläge #2273, #2274 und #2277 bleiben zurückgestellt. Indexer, Top-k, gemeinsame K/V-Zugriffe und weitere Änderungen der Kachelgeometrie bleiben vom gemessenen Engpass abhängig.

## Archiv · Ausgangslage vor Test60

1. **Kurzer Flash-Text.** Der Rückgang von 36,25 auf 31,22 t/s gegenüber Test57 hat Vorrang beim nächsten Vergleich. Automatik gegen `Q4R_DUAL56=0` im gleichen Bau testen und `owner=mtp` bestätigen. Mindestens drei abwechselnde Paare je Szenario. `Q4R_VRAM59=0` isoliert nur die Budgetregel. In der ersten Antwort waren 162 von 279 Runden direkte Zielschritte. In beiden Antworten lagen die DFlash2-Runden zusammen bei 19,98 t/s gegenüber 36,49 t/s für MTP. Startphase, reguläre Auswahl, erzwungene Proben, aufgeschobene Nachführung und Kopierquellen getrennt zählen. Wenn Einzel-MTP reproduzierbar gewinnt, MTP als Startpfad mit begrenzten Proben für die Alternativen testen. Eine Übernahme erfordert bessere Antwortzeiten bei gleichbleibender Qualität.
2. **Langer Flash-Verlauf.** Kalten 126k-Prefill mit neun Bildern, Folgeanfragen ohne neues Bild und Nachträge mit einem Bild getrennt messen. 128,389 s liegen nahe bei Test55 und Test57. Bei den zwei Nachträgen entfielen 78 bis 89 % auf Bildarbeit. Zeit bis zum ersten Token im Client und Serverzeit gemeinsam erfassen. Bei langen Antworten die MTP-Breiten eins und zwei bei gleicher Historie vergleichen. Bildpositionen und Ausgabe mit einem frischen Lauf abgleichen.
3. **Nano.** 636,65 t/s mit neun Bildern und 945,63 t/s in Test57 ohne aktiven Projektor sind verschiedene Versuche. Dasselbe Textpräfix ohne Projektor, mit geladenem Projektor ohne Bild und mit Bild vergleichen. Vor jeder Freigabe von Textoptimierungen Profilwahl, tatsächlich ausgeführte Berechnung, Qualität und Stabilität prüfen. Den ursprünglichen Schleifenfall mit Folgefrage und den Nutzen der dritten MTP-Position separat testen.
4. **Muse.** 477,47 t/s im Prefill, 25,53 und 17,72 t/s im Decode. Den Einfluss der Annahmequote bei gleicher Antwortaufgabe wiederholt messen. Erst danach die Breitenwahl oder die teuerste bestätigte Prefill-Phase ändern.

### Zurückgestellt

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
