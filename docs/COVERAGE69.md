# Test69 · Stand der 49 Arbeitspakete am 24.12.2026

[Ein Testpaket und genaue Versuchsbedingungen](TEST69.md) · [Vorheriger Stand](COVERAGE68.md)

[Roadmap](ROADMAP.md) · [Abnahmekriterien](NANO_BACKLOG63.md) · [Vorheriger Abgleich](COVERAGE63R6.md) · [Test66](TEST66.md) · [Test67 und Prüfläufe](TEST67.md)

**13 integriert, 14 im Versuch, 15 mit CPU- oder Offline-Nachweis, 7 offen.** Die Einteilung folgt weiterhin dem erreichten technischen Stand. D2 ist im Entwurf eingebaut, im probabilistischen Feldprofil jedoch gesperrt. Die JIT-Probe gehört zu R1/R2 und D4 und lieferte im Feld keine Vorhersagen. Die Gerätebeobachtung ergänzt die letzte Spalte. Eine vollständige Abnahme erfordert weiter Parität, Folgezustand und reproduzierbare Messpaare. Jede Backlog-ID zählt genau einmal. Die Zuordnung beschreibt den erreichten Umsetzungsschritt für Nano mit separatem Q8_0-Kopf. Mehrere Aufgaben nutzen denselben Code. Die Zahlen sagen daher weder etwas über die Zahl der Kernel noch über den verbleibenden Aufwand aus.

| Stand | Bedeutung |
|---|---|
| Integriert | Der Test69-Server enthält den genannten Teil. Modell-, Slot- und Formprüfungen gelten weiterhin. Diagnoseausgaben können eigene Schalter benötigen. |
| Optional | Der Rechenweg befindet sich im experimentellen Testprofil oder lässt sich zusätzlich auswählen. Die Auswahl im Fast-Profil stellt keine allgemeine Freigabe dar. |
| CPU | Für den genannten Schritt liegt ein Prüfer, ein Offline-Versuch oder ein synthetischer Test vor. Teile der geprüften Infrastruktur laufen bereits im Server. |
| Offen | Die eigentliche Änderung oder der geforderte Gesamtversuch steht aus. Die letzte Spalte nennt die Voraussetzung. |

**[Gerätebeobachtung Test69](FIELD69.md) · OBSERVED.** Acht Antworten in Studio auf gfx1151. Zehn GPU-Bildbatches ohne CPU-Rettung. Die numerische Geräteprüfung und kontrollierte Geschwindigkeitsabnahme bleiben NOT_RUN. [Paketnachweis](../verification/test69/complete.json) und [Maschinencode](../verification/test69/hip69_isa.json) belegen den Bau. [Gufo und JIT](GUFO69.md) · [CPU-Integration](../verification/test69/synthetic.json)

## Prioritäten nach dem Feldlauf

Der große Prompt erreichte 982,20 neue Positionen/s. Gegenüber Test65 änderte sich die Zeit der 48 vollen Blöcke um nur 0,08 s. Im langen Verlauf erreichte die Ausgabe 31,01/s, im kurzen Textchat 37,62/s. Das Zwischenziel bleibt 2.000 Promptpositionen/s und 50, später 70 Ausgabetokens/s im selben Lauf. Die [Gesamtroadmap](ROADMAP.md) führt die nächste Versuchsfolge. [Geräteablauf und Vergleichsmodi](../verification/test67/DEVICE67.md) · [Numerische Auswertung](../verification/test67/gpu_report67.py)

## Messung und Speicher

[Messmatrix](../verification/test63/metrics/matrix.json) · [Rundenauswertung](../verification/test67/costs67.py) · [Phasen und Zeitmessung](TEST66.md)

| ID | Stand | Belegter Teil | Nächster Nachweis oder Arbeitsschritt |
|---|---|---|---|
| A0 | Integriert | Zähler für Prompt, Präfix und Medien sowie definierte Vergleichsfälle | Trotz null Bildern meldet die erste Antwort Medien. Projektor, wiederverwendete und neue Bildpositionen gesondert erfassen. |
| A1 | Integriert | Der [Auswerter](../verification/test69/field69.py) verbindet eindeutig zuordenbare GPU-Stichproben mit Ziel, Entwurf, Übergabe oder Verifikation und trennt Unterbrechungen. | 10 Prefill-, 33 Ziel-, 41 Entwurfs- und 31 Übergabegraphen zugeordnet. Vollständigkeit, Graphwiedergaben und Messaufwand prüfen. |
| A2 | Integriert | Speicherwerte je beobachteter Phase. Unbekannte Werte bleiben leer. Freier Host-Speicher, HIP und lokales Windows-Budget getrennt. | Maximal 66.135 MiB lokal belegt, minimal 40.469 MiB laut HIP und 13.126 MiB Host frei. Residenz, Entladen und Spitzen mit breiteren Blöcken messen. |
| A3 | CPU | Auswertung von Zeit je Verifikation, Schritten je Verifikation und Durchsatz im selben Log. Die Kontrollrechnung von Test62 ergibt 2.826/1.321, 68,904 ms und 31,05 TG. | Im langen Verlauf 60,10 ms und 1,864 Schritte pro Prüfung. Vergleichspaare, Ersttokenzeit und Folgekosten kontrollieren. |

## Text-Prefill und Bilder

[QKV und Experten](../verification/test67/GPU_EXPERTS67.md) · [Planer](../verification/test67/pp67.h) · [Kalibrierung](../verification/test67/calibrate67.py) · [Bildprüfung](TEST67.md)

| ID | Stand | Belegter Teil | Nächster Nachweis oder Arbeitsschritt |
|---|---|---|---|
| P0 | Integriert | Promptblöcke, NextN und Kalibrierung getrennt. pp2048/tg128 nach Präfixtiefe und den kalten 131k-Lauf separat gruppiert. | [Paarvergleich](../verification/analysis69/paired.py) mit 58 identischen Blockgrenzen. 48 volle Blöcke benötigen 85,074 s. Den Anstieg nach Präfixtiefe und den kalten 131k-Fall separat messen. |
| P1 | Optional | [QKV](../verification/test68/hip68.md) mit vier benachbarten Gruppen je Gewichtsblock für 512/1.024/2.048 Zeilen. Alte Kachelarithmetik bleibt erhalten. | Kein Startnachweis. Ein Formausschluss bei 396 Zeilen erklärt die vollen Blöcke nicht. Vor MMB- und Fusionsprüfung protokollieren, dann geeignete Pfade auf Parität und Gesamtzeit vergleichen. |
| P2 | Optional | [Gepackte Arbeitsliste](../verification/test69/hip69.py) mit Start und Länge. W1 und W2 ohne letzte Wiederverwendungsbarriere. 2.049 CPU-Simulationen. | Dispatch mit 2.048 und 1.905 Zeilen belegt. Vergleich inklusive Einteilung und Lastverteilung offen. Vor Verbreiterung Startfeld und alle Verbraucher anpassen. |
| P3 | Optional | [Zwei Aufteilungen](../verification/test68/pp68.h) bis 2.048. [Offline-Planer](../verification/test69/wide69.py) bis 5.632 für das letzte Segment. | Keine Planentscheidung. Ein geladener Projektor sperrt sogar den reinen Textfall. Mediengrenzen und Checkpoints prüfen, dann Zeit, Spitzen und Folgeantwort. Noch keine Live-Verbreiterung. |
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
| G1 | Optional | Eine Q8_1-Eingabe für drei GDP-Produkte bei 1–4 Zeilen. K kann parallel zu Q/V laufen. | Seriell bei 2/3/4 Zeilen beobachtet. Parallelvariante, Quantisierung, Kontrollfälle mit fünf und sechs Zeilen, Faltung und Zustand vergleichen. |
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
| D0 | CPU | Eingebundener Sampler mit 16.384 Zufallsfolgen geprüft. Kopien verwenden eine frische Zielziehung. | Tatsächliche Vorschlagsverteilung nach allen zulässigen Filtern und Zufallszustand mit Referenz vergleichen. |
| D1 | Optional | Schattenlauf über 3.072 Spalten mit exakter Nachrechnung von 2.048 Kandidaten | Treffer nach Filterung, Aufbaukosten und Speicher am echten Kopf bestimmen. 1.536-Spalten-Variante nur auf CPU. |
| D2 | Optional | [Separate MTP-Kandidaten](../verification/test69/d2/README.md) mit zehn Logits und IDs bis zur Ziehung oder Prüfung der vollen Zeile. Synthetischer Windows-Vergleich. | Fast fordert D2 an, probabilistisches Drafting sperrt ihn. Korrekte Verteilung nach Filtern, Ablehnung, Zufallszustand, Transfers und Kosten belegen. Kompakte Zielübergabe offen. |
| D3 | Optional | Vollprodukt und reduzierte Vorschlagsverteilung als getrennte Kopfmodi. Das Ziel bleibt vollständig. | Vollprodukt mit 262.144 Kandidaten eingereiht. Nach D2 feste Breiten 1–3 und Kosten je bestätigtem Schritt vergleichen. |
| D4 | CPU | Lokale Kandidaten im Referenzversuch. Der [Beobachter](../verification/test69/jit/README.md) bewertet bis zu 64 feste Text-IDs anhand früherer Übergänge. | Embedding-Prüfung negativ, Beobachter aus. Geladenen Tensor, Mediengrenzen und Abdeckung prüfen. Bewertung nach Rücknahme und Gleichheit mit D3 bleiben offen. |
| D5 | CPU | Exakte Min-p-Referenz für ein enges Profil | Relevanten Hostanteil belegen und identische Ziehungen im realen Profil prüfen. |
| H0 | Optional | Ein- und Zweibit-Vorauswahl über volle Breite mit 2.048 nachgerechneten Zeilen | Packungen, alternative Kandidatenzahlen, Speicher und Gesamtdurchsatz gegen Vollprodukt bewerten. |
| H1 | CPU | Konservative Restfehlerschranke auf synthetischen Q8_0-Blöcken | Zielkopfanteil und Gültigkeit für reale HIP-Rundung vor einem Ausschluss beweisen. |

## Wörterbuch und Vorschlagssteuerung

[Direkte Kopien](TEST66.md) · [Mischketten und Regler](../verification/test67/mix67.md) · [Auswertung](../verification/test67/field67_mix.py)

| ID | Stand | Belegter Teil | Nächster Nachweis oder Arbeitsschritt |
|---|---|---|---|
| L1 | Integriert | Exakte Suffixe mit 4–32 Tokens und Kopien bis fünf. Zusätzliche Dreiersuche nur nach erfolgloser bisheriger Suche, mit zwei bestätigten Vorkommen und höchstens zwei Kandidaten. | 432/894 direkte Tokens, darin 36/51 aus der Dreiersuche. Im kurzen Chat 177/180 bei langen Treffern. Dort größere Länge kontrolliert prüfen, Grenzen und Seed-Regeln erhalten. |
| L2 | Optional | [Zeit je Vorschlagsart und Breite](../verification/test68/rounds68.inc) zusätzlich zur bisherigen optionalen Kostensteuerung. | Kosten je Schritt nach Breite messen und die Wahl bei gleicher Tiefe kontrollieren. Die kürzeren Runden lieferten im langen Verlauf 11,9 % weniger Schritte je Prüfung als Test65. |
| L3 | Offen | D2 kann den synchronen Hidden-Abruf einer beendeten Draft-Kette vermeiden. Der Modellzustand wird weiter nachgeführt. | Die Nachführung selbst einsparen und Gültigkeit nach Rücknahme belegen. |
| L4 | CPU | 148 kontrollierte Werkzeugaufrufe, davon 108 Unterbrechungen | Sieben vom Server validierte Aufrufe in sechs Antworten. Auf Testwerkzeug, Reihenfolge, Wiederholung und doppelte Wirkung prüfen. |
| R0 | Integriert | Runden und Zeiten für MTP, kurze und lange Kopien, Dreiersuche und gemischte Vorschläge getrennt. Der Trace enthält auch abgelehnte und vollständig angenommene Runden. | 1.963 Prüfungen vollständig nach Quelle gezählt. GPU-Stichproben nach Quelle, Breite, Expertenlast und Fallklasse erweitern. |
| R1 | Integriert | 4.096 Plätze mit je vier Fortsetzungen. Separat lernt der Beobachter auch aus der ersten verworfenen Alternative. Keine Übernahme ins Gespräch. | Getrennte Kosten, Kollisionen, Rücknahme und Slots prüfen. Weitere Top-IDs aus Zielzeilen fehlen. |
| R2 | Integriert | Nach erfolgloser direkter Suche sind 1+2 oder 2+1 Tokens aus MTP und Wörterbuch möglich. Bei konstantem synthetischem Kopf je 16 von 16 passenden Fällen angenommen. Der Beobachter zählt eigene und gemeinsame Treffer. | 29 gemischte Runden, 31 bestätigte MTP- und 10 bestätigte Kopiertokens. Das Suffix wurde 25-mal erreicht. Grenzkosten gegen die gleiche Alternative ohne Suffix prüfen. |
| R3 | Integriert | Der Trace beobachtet Wiederholung und Formatzyklen. [Zahlenschritte](../verification/test67/ordinal67.py) sind ein CPU-Test. | Prognosegüte im echten Verlauf messen. Aktive Vorschläge fehlen. |
| R4 | CPU | Serielle Referenz für einen Baum mit vier Knoten | Zweigzustände trennen, Verifikation und Rücknahme nach R2/L3 einbinden. |
| R5 | Optional | Derselbe lokale Regler wie L2 vergleicht direkte Kopien, MTP und Mischformen je Kontextbereich. | Der lokale Mischregler war aus. Direkte Kopie, Mischkette und MTP nach erwarteter Zeit je Schritt prüfen. Globale Wahl mit Einzelgenerierung, Bäumen und DFlash bleibt offen. |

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
| Z2 | CPU | [Auswertung eines Prozesslogs](../verification/test69/field69.py) und frühere Kampagnenauswertung. Getrennte Gruppen für Messpaare, Bilder, Werkzeuge, Cache und frische Texte. | Ein Fast-Feldlauf. Mindestens drei abwechselnde Paare je Fall, Streuung, Ersttokenzeit, vollständigen Prefill, Generierung und Speicher messen. |
| Z3 | Offen | Ein Paket mit Fast, numerischer Kontrolle und Vergleichsprofil. Gemeinsame Geräteabnahme und ursächliche Zuordnung der Gewinne fehlen. | Fast allein im Feld. Numerische Kontrolle und isolierte Vergleichspaare vor einer Kombination. Danach jeweils eine Änderung entfernen und Nutzen sowie Rücknahme erneut prüfen. |
