# Test70 · Stand der 49 Arbeitspakete am 24.12.2026

[Ein Testpaket und genaue Versuchsbedingungen](TEST70.md) · [Vorheriger Stand](COVERAGE69.md)

[Roadmap](ROADMAP.md) · [Abnahmekriterien](NANO_BACKLOG63.md) · [Vorheriger Abgleich](COVERAGE63R6.md) · [Test66](TEST66.md) · [Test67 und Prüfläufe](TEST67.md)

**13 integriert, 14 im Versuch, 15 mit CPU- oder Offline-Nachweis, 7 offen.** Die neuen Pfade für P1, P2, P3, G1, D2, L1, L2 und R5 sind Versuche innerhalb bestehender Aufgaben. L1 zählt wegen der bestehenden geprüften Fünferkopie als integriert. Die verkettete Verlängerung wird separat bewertet. Die erste reale Messung dieser Änderungen steht aus. Eine vollständige Abnahme erfordert weiter Parität, Folgezustand und reproduzierbare Messpaare. Jede Backlog-ID zählt genau einmal. Die Zuordnung beschreibt den erreichten Umsetzungsschritt für Nano mit separatem Q8_0-Kopf. Mehrere Aufgaben nutzen denselben Code. Die Zahlen sagen daher weder etwas über die Zahl der Kernel noch über den verbleibenden Aufwand aus.

| Stand | Bedeutung |
|---|---|
| Integriert | Der Test70-Server enthält den genannten Teil. Modell-, Slot- und Formprüfungen gelten weiterhin. Diagnoseausgaben können eigene Schalter benötigen. |
| Optional | Der Rechenweg befindet sich im experimentellen Testprofil oder lässt sich zusätzlich auswählen. Die Auswahl im Fast-Profil stellt keine allgemeine Freigabe dar. |
| CPU | Für den genannten Schritt liegt ein Prüfer, ein Offline-Versuch oder ein synthetischer Test vor. Teile der geprüften Infrastruktur laufen bereits im Server. |
| Offen | Die eigentliche Änderung oder der geforderte Gesamtversuch steht aus. Die letzte Spalte nennt die Voraussetzung. |

**Test70 · Geräteprüfung NOT_RUN.** [Windows-Probe](../verification/test70/synthetic.json) · [Prüfung der HIP-Abbildungen](../verification/test70/test_hip70.py) · [Änderungen](TEST70.md) · [Gufo und JIT](GUFO69.md)

**Alle bisherigen Feldzahlen in der Tabelle beziehen sich auf [Test69](FIELD69.md) oder den jeweils angegebenen früheren Versuch.** Test69 hatte acht Antworten in Studio und zehn GPU-Bildbatches ohne CPU-Rettung.

## Prioritäten nach dem Feldlauf

Der große Prompt erreichte 982,20 neue Positionen/s. Gegenüber Test65 änderte sich die Zeit der 48 vollen Blöcke um nur 0,08 s. Im langen Verlauf erreichte die Ausgabe 31,01/s, im kurzen Textchat 37,62/s. Das Zwischenziel bleibt 2.000 Promptpositionen/s und 50, später 70 Ausgabetokens/s im selben Lauf. Die [Gesamtroadmap](ROADMAP.md) führt die nächste Versuchsfolge. [Geräteablauf und Vergleichsmodi](../verification/test67/DEVICE67.md) · [Numerische Auswertung](../verification/test67/gpu_report67.py)

## Messung und Speicher

[Messmatrix](../verification/test63/metrics/matrix.json) · [Rundenauswertung](../verification/test67/costs67.py) · [Phasen und Zeitmessung](TEST66.md)

| ID | Stand | Belegter Teil | Nächster Nachweis oder Arbeitsschritt |
|---|---|---|---|
| A0 | Integriert | Der Server trennt Projektor, vorhandene und neu ankommende Medien nach der Kürzung des Präfixes. | Text bei geladenem Projektor, Cache mit neun Bildern und das nächste Bild anhand der tatsächlichen Zeilen prüfen. |
| A1 | Integriert | [Auswertung](../verification/test70/field70.py) mit Ablehnungsgrund, Grapherstellung, Wiedergabe und direkt gemessenen Intervallen. | Stichproben je Phase mit den Blöcken verbinden. Fehlende Zuordnungen, nicht instrumentierte Zeit und Diagnoseaufwand separat ausweisen. |
| A2 | Integriert | Speicherwerte je beobachteter Phase. Unbekannte Werte bleiben leer. Freier Host-Speicher, HIP und lokales Windows-Budget getrennt. | Maximal 66.135 MiB lokal belegt, minimal 40.469 MiB laut HIP und 13.126 MiB Host frei. Residenz, Entladen und Spitzen mit breiteren Blöcken messen. |
| A3 | CPU | Auswertung von Zeit je Verifikation, Schritten je Verifikation und Durchsatz im selben Log. Die Kontrollrechnung von Test62 ergibt 2.826/1.321, 68,904 ms und 31,05 TG. | Im langen Verlauf 60,10 ms und 1,864 Schritte pro Prüfung. Vergleichspaare, Ersttokenzeit und Folgekosten kontrollieren. |

## Text-Prefill und Bilder

[QKV und Experten](../verification/test67/GPU_EXPERTS67.md) · [Planer](../verification/test67/pp67.h) · [Kalibrierung](../verification/test67/calibrate67.py) · [Bildprüfung](TEST67.md)

| ID | Stand | Belegter Teil | Nächster Nachweis oder Arbeitsschritt |
|---|---|---|---|
| P0 | Integriert | Blockdauer einschließlich der Prüfung nach NextN nach Präfixtiefe. [Paarvergleich](../verification/analysis69/paired.py) mit 58 identischen Blockgrenzen. | 48 volle Blöcke benötigten 85,074 s. Bei gleicher Tiefe und Zeilenzahl vergleichen und die Prüfzeit nur einmal erfassen. |
| P1 | Optional | [Gemeinsame QKV-Projektion in MMB](../verification/test70/GPU70.md) für 512/1.024/2.048 und optional 4.096 Zeilen. MMQ bleibt bei eigener Eignung verfügbar. | Gewichtstyp, Eignung aller drei Produkte, tatsächlichen Aufruf und Bitgleichheit gegenüber drei MMB-Produkten prüfen. Nettozeit einschließlich Konvertierung. |
| P2 | Optional | [16-Bit-Startpositionen](../verification/test70/hip70.py) für beide Verbraucher und abgestimmte Planung für 2.049–4.096 Zeilen. 4.097 Größen in der CPU-Simulation. | Zuerst W1/W2 bei 2.048 samt letzter Welle messen. Danach optional 4.096 mit Speicherbudget, Rücknahme und Folgezustand. |
| P3 | Optional | [Medienprüfung](../verification/test70/media70.inc) für reine Textreste. Zwei Aufteilungen bei 2.048. [Größere Reststücke](../verification/test69/wide69.py) weiter offline. | Gleiche Restlänge und Tiefe ohne Cache wiederholen. Grenzen, Abbruch, Speicher, Paarvergleich und Folgerunde prüfen. Keine automatische Anhebung der Blockgröße. |
| P4 | Offen | Überlappung der letzten Arbeitswelle noch ausstehend | Zuerst freie Kapazität nach P1/P2 nachweisen, anschließend mit und ohne Graph vergleichen. |
| P5 | Integriert | Q4_K_XL, BF16-Bildpfad und FP32-Akkumulation erhalten. Test65 verarbeitete neun Bilder auf der GPU. Test67 zählte synthetisch 7.017 + 91 Bildzeilen. | Zehn GPU-Batches, 7.017 + 271 Bildpositionen, keine Rettung und keine nichtendlichen Werte an den Messpunkten. Backend je Operator, Reihenfolge und Bildantwort prüfen. |
| P6 | Offen | Forschungsziel von 2.500–3.000 Promptpositionen/s und 100–130 Ausgabetokens/s | Mit demselben Bau kalt 131.072 Textpositionen und separat 134.073 Positionen mit neun Bildern testen. Bildphasen und MTP-Vorarbeit mitzählen. |

## Experten, GDP und lange Auswahl

[Expertenmessung](../verification/test67/report_experts67.py) · [G1, G2, I2 und I3](../verification/test67/DEVICE67.md) · [Indexreferenz](../verification/test67/test_index67.cpp)

| ID | Stand | Belegter Teil | Nächster Nachweis oder Arbeitsschritt |
|---|---|---|---|
| E0 | Integriert | Diagnose erfasst Mehrfachbelegung von Experten und Produktintervalle | Reale Histogramme über mehrere Zeilen und Q8_1-Blockbelegung bestimmen. |
| E1 | Optional | MXFP4-W1 teilt die Gewichtsdekodierung für gleiche Experten bei 2–4 Zeilen und zehn Routen aus 512 | Dispatch bei 2–4 Zeilen. W1 getrennt auf Bitgleichheit, Wiederverwendung und Laufzeit prüfen. |
| E2 | Optional | [MXFP4-Abwärtsprodukt](../verification/test69/hip69.py) lädt zwei Abschnitte je Schleifenschritt. Die Reihenfolge der Summen bleibt erhalten. | Gepaarte Ladevorgänge für 2/3/4 Zeilen eingereiht. Ergebnisse und Laufzeit gegen die Vorgängerfunktion prüfen, einschließlich Nullgruppen, Masken und Skalen. |
| G1 | Optional | [Ein gemeinsames Gitter](../verification/test70/GPU70.md) für GDP mit 2–4 Zeilen und einmaliger Q8_1-Eingabe. | Gegen drei Referenzen mit separater Quantisierung prüfen. 1/5/6 Zeilen und Parallelmodus als Kontrollen. Laufzeit des gesamten Zielschritts erheben. |
| G2 | CPU | [Nebenläufiger Prototyp](../verification/test67/early67.h) für frühen Router und Latent-down mit eigener Eingangskopie | In den GPU-Graphen einbinden, Pufferlebensdauer, Abbruch, Replay und effektive Wartezeit prüfen. G1 parallel schaltet G2 nicht ein. |
| G3 | Offen | Änderung der GDP-Zustandsbreite steht aus | Speicheranteil der Füllzeilen und Kosten beim Wiederherstellen belegen. |
| I0 | CPU | 180 Auswahlen mit Gleichständen, Teilungsgrenzen, ungültigen Lanes, NaN und beiden Nullvorzeichen | HIP-Ergebnisse an den Übergängen gegen die vollständige Ordnung prüfen. |
| I1 | Integriert | Gepackter Index für vier Köpfe aus dem bisherigen Profil | Werte, Mengen und Laufzeit isoliert für 1–4 Zeilen prüfen. |
| I2 | Optional | Bei 131.073–262.144 Spalten zwei Teilmengen zu je 2.048 Original-IDs, dann exakte Zusammenführung | Maximaler Kontext 127.315. Über der Schwelle ID-Mengen, Folgewerte, temporären Speicher und Laufzeit prüfen. |
| I3 | Optional | Konservative Untergrenze aus derselben Zeile ab 65.536 Spalten. Vorherige Scores bleiben unbenutzt. | Einteilige gefilterte Auswahl beobachtet. Verkehr und Einsparung für Prefill und Verifikation mit identischen Folgezuständen messen. |
| I4 | Integriert | Direkter Gather für kleine Zeilenzahlen im bisherigen Profil | Layouts, Ablehnungsfälle und vermiedene Zwischenkopien je Form auswerten. |

## Entwurfskopf und Sampling

[Kopfmodi und Speicher](../verification/test67/GPU_HEAD67.md) · [Frühere CPU-Referenz](../verification/test63/head/README.md) · [Samplerprüfungen](TEST67.md)

| ID | Stand | Belegter Teil | Nächster Nachweis oder Arbeitsschritt |
|---|---|---|---|
| D0 | CPU | Zusätzlich 1.032 synthetische Ziehungen mit den gebundenen Vorschlags- und Ablehnungsroutinen. | Selbe Filter, Zufallsfolge, bis zum Folgetoken gleiche Ablehnungskorrektur im echten Profil prüfen. |
| D1 | Optional | Schattenlauf über 3.072 Spalten mit exakter Nachrechnung von 2.048 Kandidaten | Treffer nach Filterung, Aufbaukosten und Speicher am echten Kopf bestimmen. 1.536-Spalten-Variante nur auf CPU. |
| D2 | Optional | [Zehn Kandidaten für probabilistische Entwürfe](../verification/test70/d2/README.md) mit getrennter Behandlung von Strix und Retune. Die vollständige Kette bleibt Rückfallpfad. | Im echten Profil Verteilung, RNG, Ablehnung, Transfers und Kosten prüfen. Kopfprodukt und Zielübergabe bleiben vollständig. |
| D3 | Optional | Vollprodukt und reduzierte Vorschlagsverteilung als getrennte Kopfmodi. Das Ziel bleibt vollständig. | Vollprodukt mit 262.144 Kandidaten eingereiht. Nach D2 feste Breiten 1–3 und Kosten je bestätigtem Schritt vergleichen. |
| D4 | CPU | Der [Beobachter](../verification/test69/jit/README.md) prüft jetzt das geladene Embedding. Maximal 64 IDs für die Auswertung bestätigter Übergänge. | Abdeckung, zusätzliche Treffer, Kosten und Nutzbarkeit nach Medien prüfen. Keine aktive Vorhersage oder Gleichheit mit D3 belegt. |
| D5 | CPU | Exakte Min-p-Referenz für ein enges Profil | Relevanten Hostanteil belegen und identische Ziehungen im realen Profil prüfen. |
| H0 | Optional | Ein- und Zweibit-Vorauswahl über volle Breite mit 2.048 nachgerechneten Zeilen | Packungen, alternative Kandidatenzahlen, Speicher und Gesamtdurchsatz gegen Vollprodukt bewerten. |
| H1 | CPU | Konservative Restfehlerschranke auf synthetischen Q8_0-Blöcken | Zielkopfanteil und Gültigkeit für reale HIP-Rundung vor einem Ausschluss beweisen. |

## Wörterbuch und Vorschlagssteuerung

[Direkte Kopien](TEST66.md) · [Mischketten und Regler](../verification/test67/mix67.md) · [Auswertung](../verification/test67/field67_mix.py)

| ID | Stand | Belegter Teil | Nächster Nachweis oder Arbeitsschritt |
|---|---|---|---|
| L1 | Integriert | Exakte Suffixe und Dreierkonsens bleiben erhalten. [Bis zu fünf Prüfungen](../verification/test70/yield70.md) aus einer langen Quelle mit maximal fünf Vorschlägen je Prüfung. | Den kurzen Chat mit 177/180 bei langen Treffern wiederholen. Zusätzliche Folgefenster, Unterbrechungen, Nachprüfung des Bonustokens und tatsächlichen Ertrag messen. |
| L2 | Optional | [Lokale Zeit und Ertrag](../verification/test70/yield70.inc) mit Präfixüberleben für MTP-Breiten 1–3. Getrennte Schätzung nach Tiefe. | Im langen Verlauf 11,9 % weniger Schritte pro Prüfung als Test65. Zahl der gelernten Entscheidungen, Zeit je Folgeschritt und feste Kontrollen vergleichen. |
| L3 | Offen | D2 kann den synchronen Hidden-Abruf einer beendeten Draft-Kette vermeiden. Der Modellzustand wird weiter nachgeführt. | Die Nachführung selbst einsparen und Gültigkeit nach Rücknahme belegen. |
| L4 | CPU | 148 kontrollierte Werkzeugaufrufe, davon 108 Unterbrechungen | Sieben vom Server validierte Aufrufe in sechs Antworten. Auf Testwerkzeug, Reihenfolge, Wiederholung und doppelte Wirkung prüfen. |
| R0 | Integriert | Runden und Zeiten für MTP, kurze und lange Kopien, Dreiersuche und gemischte Vorschläge getrennt. Der Trace enthält auch abgelehnte und vollständig angenommene Runden. | 1.963 Prüfungen vollständig nach Quelle gezählt. GPU-Stichproben nach Quelle, Breite, Expertenlast und Fallklasse erweitern. |
| R1 | Integriert | Index mit vier Fortsetzungen je Platz. [Laufzeitprüfung](../verification/test70/host70.py) für den Beobachter mit separater Mediengrenze. | Anteil verwertbarer Übergänge und Fehlergrund des Embeddings ermitteln. Kein Einfügen verworfener Tokens in den Gesprächsverlauf. Weitere Top-IDs aus Zielzeilen fehlen. |
| R2 | Integriert | Nach erfolgloser direkter Suche sind 1+2 oder 2+1 Tokens aus MTP und Wörterbuch möglich. Bei konstantem synthetischem Kopf je 16 von 16 passenden Fällen angenommen. Der Beobachter zählt eigene und gemeinsame Treffer. | 29 gemischte Runden, 31 bestätigte MTP- und 10 bestätigte Kopiertokens. Das Suffix wurde 25-mal erreicht. Grenzkosten gegen die gleiche Alternative ohne Suffix prüfen. |
| R3 | Integriert | Der Trace beobachtet Wiederholung und Formatzyklen. [Zahlenschritte](../verification/test67/ordinal67.py) sind ein CPU-Test. | Prognosegüte im echten Verlauf messen. Aktive Vorschläge fehlen. |
| R4 | CPU | Serielle Referenz für einen Baum mit vier Knoten | Zweigzustände trennen, Verifikation und Rücknahme nach R2/L3 einbinden. |
| R5 | Optional | Kurze direkte Kopien nach Beobachtung kürzen oder bei günstigerem MTP auslassen. Lange Treffer und Dreierkonsens bleiben geschützt. | Kontrollrunden, Anteil gekürzter Vorschläge und Gewinn nach Tiefe bestimmen. Gemeinsame Wahl einschließlich Mischketten, Einzelgenerierung, Bäumen und DFlash offen. |

## DFlash-2, Speicherideen und Gesamtfreigabe

[DFlash-Referenz](../verification/test67/f0_67/README.md) · [Kampagnenprüfung](../verification/test63/metrics/campaign.py) · [Windows-Kontrollen](TEST67.md)

| ID | Stand | Belegter Teil | Nächster Nachweis oder Arbeitsschritt |
|---|---|---|---|
| F0 | CPU | Eingangsprüfung und Tensorkontrakt für synthetische Gewichte | Vollständiges Artefakt, Herkunft, Rechte, Hash und Tokenizerpaar prüfen. |
| F1 | CPU | Fünf Merkmalsabgriffe im Offline-Modell | Echte Hidden-Werte, Positionen und Speicherbudget nach F0/A2 bestätigen. |
| F2 | CPU | Fünf Schichten mit 16 Positionen simuliert. Ein auf 16.384 begrenzter Verlauf reicht der fünften Schicht nicht. | Vollständige Attention-Historie, Faltung, HIP und Rücknahme mit echten Gewichten implementieren und prüfen. |
| F3 | Offen | Kein Live-Wechsel zwischen MTP und DFlash-2 | Nach F2, R5, L3 und A2 warmen Wechsel, Restkette und gleiche Verteilung belegen. |
| M0 | CPU | Vorbereitung für zwei mögliche Enden mit Epochenprüfung | Parallelität mit echter Verifikation und Ausschluss veralteter Treffer messen. |
| M1 | Offen | KV-Reserve bleibt unverändert | Gleichzeitig nichtresidente Gewichte und nachweislich ungenutzte KV-Seiten belegen. |
| Z1 | CPU | Windows-CPU-Prüfungen für den gemeinsamen Starter, frühere Vorschlagsbreiten, Verifikation, negative Kontrollen und Rücknahme. | Auf Radeon Selbstvergleich und jede Variante einzeln einschließlich Ablehnung, Rücknahme und Folgezustand prüfen. |
| Z2 | CPU | [Prozesslog](../verification/test70/field70.py) mit getrennter Zählung von Meldungen, geprüften Vergleichen, Zeitstichproben und Folgefenstern. | Fast als Diagnose. Danach mindestens drei wechselnde Paare je Fall, Streuung, Ersttokenzeit, vollständigen Prefill, Generierung und Speicher messen. |
| Z3 | Offen | Ein Paket mit Fast, Check und Base. Die Geräteabnahme und ursächliche Zuordnung der Gewinne fehlen. | Bei gleicher Eingabe erst numerische Kontrolle, danach isolierte Vergleiche je Änderung. Leistung und Folgeantwort prüfen. |
