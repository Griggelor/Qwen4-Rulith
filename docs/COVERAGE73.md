# Test73 · Stand der 49 Arbeitspakete am 24.12.2026

[Ein Testpaket und genaue Versuchsbedingungen](TEST73.md) · [Vorheriger Stand](COVERAGE72.md)

[Roadmap](ROADMAP.md) · [Abnahmekriterien](NANO_BACKLOG63.md) · [Vorheriger Abgleich](COVERAGE63R6.md) · [Test66](TEST66.md) · [Test67 und Prüfläufe](TEST67.md)

**13 integriert, 14 im Versuch, 15 mit CPU- oder Offline-Nachweis, 7 offen.** Test73 erweitert die Belege für bestehende Aufgaben. Neue Rechenwege und Regler bleiben experimentell, auch wenn ihre umgebende Infrastruktur integriert ist. Ein echter Test72-Lauf steht aus. Alle hier genannten Radeon-Messwerte stammen aus älteren Tests.

| Stand | Bedeutung |
|---|---|
| Integriert | Der Test73-Server enthält den genannten Teil. Modell-, Slot- und Formprüfungen gelten weiterhin. Diagnoseausgaben können eigene Schalter benötigen. |
| Optional | Der Rechenweg befindet sich im experimentellen Testprofil oder lässt sich zusätzlich auswählen. Die Auswahl im Fast-Profil stellt keine allgemeine Freigabe dar. |
| CPU | Für den genannten Schritt liegt ein Prüfer, ein Offline-Versuch oder ein synthetischer Test vor. Teile der geprüften Infrastruktur laufen bereits im Server. |
| Offen | Die eigentliche Änderung oder der geforderte Gesamtversuch steht aus. Die letzte Spalte nennt die Voraussetzung. |

**Test73 · [Prüfstand](TEST73.md)** · [Kopierentscheidungen](../verification/test73/synthetic.json) · [Neun Einstellungen](../verification/test73/matrix73.json) · [Paarvergleiche](../verification/test73/sparse73.json) · [Gerätecode](../verification/test73/gfx1151.md). Noch kein Feldwert für Test72 oder Test73. Vor einer Übernahme müssen die neuen Wege in der Zielkonfiguration belegt sein.

**Test72 · [Prüfstand](TEST72.md)** · [HTTP und Einzelrunden](../verification/test72/synthetic.json) · [Gerätecode](../verification/test72/hip72_isa.json) · [Vergleichsbasis](../verification/test72/baseline72.json). Als Nächstes Übernahme, Rückfall, tatsächliche Ausführung und Kosten des gesamten Schrittes am Gerät messen.

**Test71 · [Fast im Feld beobachtet](FIELD71.md). Geräteparität NOT_RUN.** [Windows-Probe](../verification/test71/synthetic.json) · [gfx1151-Code](../verification/test71/hip71_isa.json) · [Änderungen](TEST71.md) · [Gufo und JIT](GUFO69.md)

## Prioritäten nach dem Feldlauf

Der große Prompt erreichte 1.020,83 neue Positionen/s, die Ausgabe 32,36/s im langen Verlauf und 38,64/s im kurzen Kontext. Das Zwischenziel bleibt 2.000 und 50, später 70 im selben qualifizierten Lauf. Die [Gesamtroadmap](ROADMAP.md) priorisiert G1, E1/E2, L1/L2 und P2. Ältere CPU- und Offline-Nachweise gelten in ihrem bisherigen Umfang. [Geräteablauf und Vergleichsmodi](../verification/test67/DEVICE67.md) · [Numerische Auswertung](../verification/test67/gpu_report67.py)

## Messung und Speicher

[Messmatrix](../verification/test63/metrics/matrix.json) · [Rundenauswertung](../verification/test67/costs67.py) · [Phasen und Zeitmessung](TEST66.md)

| ID | Stand | Belegter Teil | Nächster Nachweis oder Arbeitsschritt |
|---|---|---|---|
| A0 | Integriert | Der Server trennt Projektor, vorhandene und neu ankommende Medien nach der Kürzung des Präfixes. | Ohne Bild, 7.017 neue, 7.017 wiederverwendete und 1.438 weitere Bildpositionen beobachtet. Zuordnung nach Rewind und Slot-Neustart testen. |
| A1 | Integriert | [Einzelrunden](../verification/test73/field73.py), [Graphen](../verification/test73/gpu73.py), Aktivierung, Paarvergleiche und überstimmte Vorschläge getrennt. | 44 Kopierprüfungen im Zusatzfall, davon 42 mit vollständigem Budget. Überdeckung und Ausschlüsse im Fast-Log kontrollieren. |
| A2 | Integriert | Speicherwerte je beobachteter Phase. Unbekannte Werte bleiben leer. Freier Host-Speicher, HIP und lokales Windows-Budget getrennt. | Höchster beobachteter lokaler Verbrauch 66.135 MiB, minimal 40.469 MiB laut HIP und 11.481 MiB Host frei. Spitzen, Residenz und Entladen bei größeren Blöcken prüfen. |
| A3 | CPU | Zielzeitanteil und bestätigte Schritte pro Prüfbreite. Exaktes Histogramm der Präfixlänge. Die Kontrollrechnung von Test62 ergibt 2.826/1.321, 68,904 ms und 31,05 TG. | Im langen Verlauf 4.181 Schritte bei 2.177 Prüfungen und 77,17 % Zielzeit. Ersttokenzeit und Zeit bis zur verifizierten Werkzeugwirkung ergänzen. |

## Text-Prefill und Bilder

[QKV und Experten](../verification/test67/GPU_EXPERTS67.md) · [Planer](../verification/test67/pp67.h) · [Kalibrierung](../verification/test67/calibrate67.py) · [Bildprüfung](TEST67.md)

| ID | Stand | Belegter Teil | Nächster Nachweis oder Arbeitsschritt |
|---|---|---|---|
| P0 | Integriert | Blockgrenzen und Laufzeit nach Tiefe. Zielzeitfenster vor der Synchronisation über Reihenfolge und Blockgeometrie prüfen. | Vollblöcke, finalen Rest und spätere Wartezeit getrennt ausweisen. Fehlende Zuordnungen sichtbar lassen. |
| P1 | Optional | [Direkte FP32-Ausgabe](../verification/test71/prefill71.md) auf dem gemeinsamen BF16-MMB-Pfad, einschließlich 1.905 Zeilen. Gitter für alle 3.585 Größen von 512 bis 4.096 geprüft. | Sechs GPU-Stichproben bei 2.048, Start auch bei 1.905. Direkte Ausgabe gegen Test70 und drei getrennte Projektionen prüfen. Bitgleichheit und komplette Blockzeiten belegen. |
| P2 | Optional | [W1/W2](../verification/test72/experts72.md) weiter mit 48/96 Gruppen in y. Test73-Grid setzt nur bei 2.048 Zeilen 96/192. Check liest Listen zurück. | Belegung, letzte Gruppen und Ereigniszeiten je Liste prüfen. Danach volle Blockzeit und Nachführung ohne Check vergleichen. |
| P3 | Optional | [Medienprüfung](../verification/test70/media70.inc) für reine Textreste. Zwei Aufteilungen bei 2.048. [Größere Reststücke](../verification/test69/wide69.py) weiter offline. | Zwei Basiskalibrierungen mit 3.953 und 2.569 Positionen, keine Änderung der Grenze. Gleiche Reste und Tiefe ohne Cache wiederholen. Speicher, Mediengrenzen und Folgeantwort prüfen. |
| P4 | Offen | Überlappung der letzten Arbeitswelle noch ausstehend | Zuerst freie Kapazität nach P1/P2 nachweisen, anschließend mit und ohne Graph vergleichen. |
| P5 | Integriert | Q4_K_XL, BF16-Bildpfad und FP32-Akkumulation erhalten. Test65 verarbeitete neun Bilder auf der GPU. Test67 zählte synthetisch 7.017 + 91 Bildzeilen. | Elf GPU-Batches, 7.017 + 1.438 Bildpositionen, keine CPU-Rettung oder nichtendlichen Messwerte. F32-IM2COL und Gerätewahl je Operator sowie Bildreihenfolge und Antwort prüfen. |
| P6 | Offen | Forschungsziel von 2.500–3.000 Promptpositionen/s und 100–130 Ausgabetokens/s | Mit demselben Bau kalt 131.072 Textpositionen und separat 134.073 Positionen mit neun Bildern testen. Bildphasen und MTP-Vorarbeit mitzählen. |

## Experten, GDP und lange Auswahl

[Expertenmessung](../verification/test67/report_experts67.py) · [G1, G2, I2 und I3](../verification/test67/DEVICE67.md) · [Indexreferenz](../verification/test67/test_index67.cpp)

| ID | Stand | Belegter Teil | Nächster Nachweis oder Arbeitsschritt |
|---|---|---|---|
| E0 | Integriert | [Expertenstatistik](../verification/test72/experts72.md) für 1–6 Zeilen und Prefill. Start, Aufnahme, Replay und Check zählen getrennt. | Mehrfachbelegung und tatsächliche Arbeit pro Liste in Check untersuchen. Für native Pfade fehlen Auftragslisten. |
| E1 | Optional | [W1](../verification/test71/decode71.md) nutzt die Q8_1-Aktivierung pro Wave32 für zwei benachbarte Ergebniszeilen. Die gemeinsame Gewichtsdekodierung für gleiche Experten bleibt erhalten. | Direkte und wiederverwendete Graphen für 2–4 Zeilen beobachtet. W1 gegen Vorversion und native Rechnung prüfen. Bei sechs Zeilen den Ausweichpfad vermessen. |
| E2 | Optional | [W2](../verification/test71/decode71.md) koppelt die paarweise Ausgabe an die bisherigen zwei K-Abschnitte. CPU-Vergleich der Eingaben vor der Reduktion bestanden. | Replay bei 2/3/4 Zeilen beobachtet. W2-Bitgleichheit, Registerlast, Auslagerungen und vollständige Zielzeit prüfen. |
| G1 | Optional | [Kürzere QKV-Schleife](../verification/test73/gdp73.md) bei zwei Zeilen je Wave32 und 2–4 Tokens. Frühere Varianten weiter vorhanden. | Gegen Test72, Test70 und drei getrennte Projektionen prüfen. Anschließend QKV- und Gesamtzeit einschließlich Replay messen. |
| G2 | CPU | [Nebenläufiger Prototyp](../verification/test67/early67.h) für frühen Router und Latent-down mit eigener Eingangskopie | Zielzeit dominiert. Nach isoliertem G1-Vergleich Router und Latent-down unter realer Pufferverwaltung, Abbruch und Replay erproben. |
| G3 | Offen | Änderung der GDP-Zustandsbreite steht aus | Speicheranteil der Füllzeilen und Kosten beim Wiederherstellen belegen. |
| I0 | CPU | 180 Auswahlen mit Gleichständen, Teilungsgrenzen, ungültigen Lanes, NaN und beiden Nullvorzeichen | HIP-Ergebnisse an den Übergängen gegen die vollständige Ordnung prüfen. |
| I1 | Integriert | Gepackter Index für vier Köpfe aus dem bisherigen Profil | Werte, Mengen und Laufzeit isoliert für 1–4 Zeilen prüfen. |
| I2 | Optional | Bei 131.073–262.144 Spalten zwei Teilmengen zu je 2.048 Original-IDs, dann exakte Zusammenführung | Test71 reicht bis 123.526 Positionen. Bei 131.071/131.072/131.073 Spalten ID-Mengen, Folgewerte, temporären Speicher und Laufzeit prüfen. |
| I3 | Optional | Konservative Untergrenze aus derselben Zeile ab 65.536 Spalten. Vorherige Scores bleiben unbenutzt. | Einteilige gefilterte Auswahl beobachtet. Verkehr und Einsparung für Prefill und Verifikation mit identischen Folgezuständen messen. |
| I4 | Integriert | Direkter Gather für kleine Zeilenzahlen im bisherigen Profil | Layouts, Ablehnungsfälle und vermiedene Zwischenkopien je Form auswerten. |

## Entwurfskopf und Sampling

[Kopfmodi und Speicher](../verification/test67/GPU_HEAD67.md) · [Frühere CPU-Referenz](../verification/test63/head/README.md) · [Samplerprüfungen](TEST67.md)

| ID | Stand | Belegter Teil | Nächster Nachweis oder Arbeitsschritt |
|---|---|---|---|
| D0 | CPU | 3.096 geprüfte Kandidatenzeilen, davon zusätzlich 1.032 Ziehungen mit den gebundenen Vorschlags- und Ablehnungsroutinen. Vergleich einschließlich Zufallszustand. | Dieselben Filter und identische Korrektur nach Ablehnung einschließlich Folgetoken im echten Modell prüfen. |
| D1 | Optional | Schattenlauf über 3.072 Spalten mit exakter Nachrechnung von 2.048 Kandidaten | Treffer nach Filterung, Aufbaukosten und Speicher am echten Kopf bestimmen. 1.536-Spalten-Variante nur auf CPU. |
| D2 | Optional | [SIMD-Vorauswahl](../verification/test71/rank71.md) auf dichten Zeilen. Kompakte Verteilungen und unveränderte Rückfälle aus Test70. Kumulative Zeiten bis zur regulären Statistik. | 3.901 kompakte Zeilen, kein RANK71. Abruffenster 20,014 s samt möglicher Wartezeit. Vollprodukt und Synchronisation vor weiterer CPU-Optimierung trennen. |
| D3 | Optional | Vollprodukt und reduzierte Vorschlagsverteilung als getrennte Kopfmodi. Das Ziel bleibt vollständig. | 262.144 Kandidaten eingereiht. Breite 2 im langen Verlauf bei 30,42 ms je Schritt. Feste Breiten 1–3 und automatische Wahl kontrolliert vergleichen. |
| D4 | CPU | Der [Beobachter](../verification/test71/host71.py) verwendet auch den ersten bestätigten Übergang innerhalb eines Blocks. Genau ein Kandidat überspringt die Anpassung. | 323 Zusatzpaare. Fünf exklusive Treffer bei 466 Prognosen. Im Schatten lassen, bis ein Vorteil einschließlich Aufwand und Rücknahme belegt ist. |
| D5 | CPU | Exakte Min-p-Referenz für ein enges Profil | Relevanten Hostanteil belegen und identische Ziehungen im realen Profil prüfen. |
| H0 | Optional | Ein- und Zweibit-Vorauswahl über volle Breite mit 2.048 nachgerechneten Zeilen | Packungen, alternative Kandidatenzahlen, Speicher und Gesamtdurchsatz gegen Vollprodukt bewerten. |
| H1 | CPU | Konservative Restfehlerschranke auf synthetischen Q8_0-Blöcken | Zielkopfanteil und Gültigkeit für reale HIP-Rundung vor einem Ausschluss beweisen. |

## Wörterbuch und Vorschlagssteuerung

[Direkte Kopien](TEST66.md) · [Mischketten und Regler](../verification/test67/mix67.md) · [Auswertung](../verification/test67/field67_mix.py)

| ID | Stand | Belegter Teil | Nächster Nachweis oder Arbeitsschritt |
|---|---|---|---|
| L1 | Integriert | [Korrektur aus bestätigten Tokens](../verification/test71/copy71.md) nach falschen langen Kopien. Die synthetische Störung erforderte 12 statt 36 direkte Prüfungen. | 582 direkte und 22 gemischte Kopiertokens. Im kurzen Kontext lange Treffer mit 211/220 schützen. Kurze Treffer nach Kosten je Schritt beurteilen. |
| L2 | Optional | [Paarvergleich](../verification/test73/width73.md) bei unvollständiger MTP-Historie. 24 Vergleiche ohne Wechsel im isolierten Windows-Lauf. | Erst reine Ausführung eines Wechsels belegen, dann Fast gegen Test73-MTP72 vergleichen. Feste Breiten verändern auch die Kopierregel. |
| L3 | Offen | D2 kann den synchronen Hidden-Abruf einer beendeten Draft-Kette vermeiden. Der Modellzustand wird weiter nachgeführt. | Die Nachführung selbst einsparen und Gültigkeit nach Rücknahme belegen. |
| L4 | CPU | 148 kontrollierte Werkzeugaufrufe, davon 108 Unterbrechungen | Zehn serverseitig freigegebene Aufrufe in neun Antworten. Ausführung, Reihenfolge, Wiederholung und dauerhafte Wirkung am isolierten Werkzeug prüfen. |
| R0 | Integriert | Runden und Zeiten für MTP, kurze und lange Kopien, Dreiersuche und gemischte Vorschläge getrennt. Der Trace enthält auch abgelehnte und vollständig angenommene Runden. | 2.869 Einzelrunden gegen Phasen und Stream-Ende geprüft. Graphzeiten je Quelle, Tiefe, Form und Rückfall weiter aufschlüsseln. |
| R1 | Integriert | [Kurze Treffer](../verification/test73/copy73.md) mit 2/3/5 Vorschlägen. 42 Entscheidungen im CPU-Lauf nachgerechnet, davon vier Proben und drei reguläre Änderungen. | Gegen Test73-Copy72 messen. Wechsel zu längerem korrektem Text, Probenkosten und starke Treffer beobachten. |
| R2 | Integriert | Nach erfolgloser direkter Suche sind 1+2 oder 2+1 Tokens aus MTP und Wörterbuch möglich. Bei konstantem synthetischem Kopf je 16 von 16 passenden Fällen angenommen. Der Beobachter zählt eigene und gemeinsame Treffer. | 35 gemischte Runden, 40 bestätigte MTP- und 22 bestätigte Kopiertokens. Suffix 32-mal erreicht. Grenzkosten gegen die gleiche Alternative ohne Suffix prüfen. |
| R3 | Integriert | Der Trace beobachtet Wiederholung und Formatzyklen. [Zahlenschritte](../verification/test67/ordinal67.py) sind ein CPU-Test. | Prognosegüte im echten Verlauf messen. Aktive Vorschläge fehlen. |
| R4 | CPU | Serielle Referenz für einen Baum mit vier Knoten | Zweigzustände trennen, Verifikation und Rücknahme nach R2/L3 einbinden. |
| R5 | Optional | Fehlkopien können an der verworfenen Stelle gekürzt, umgeleitet oder übersprungen werden. Kurze Vorschläge behalten ihre Kostenprüfung. | 34 Korrekturen gespeichert, null erneut passende Fehlstellen. Ablauf und Gegenbelege prüfen. YIELD70 kürzte separat 75 schwache Angebote. |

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
| Z1 | CPU | Windows-Proben, synthetische Referenztests und wählbarer Check für direkten QKV-Speicher, beide Expertenstufen und exakte Ziehungen. | Auf der Radeon erst beide Expertenvergleiche und die QKV-Referenz je Form belegen. Check-Zeiten ausschließen. |
| Z2 | CPU | [Einzellog](../verification/test73/field73.md) und [Vergleichspaare](../verification/test73/series73.py) mit geprüften Einzel- und kombinierten Einstellungen. | Mindestens drei wechselnde Paare, unabhängige Inhaltsprüfung und vollständige Nutzerzeit. Keine Freigabe aus Logdaten allein. |
| Z3 | Offen | Ein Paket mit Fast, Check und Test70-Profil als Base. Der erste Fast-Lauf auf der Radeon ist ausgewertet. | Elf Studio-Antworten abgeschlossen. Prozess nach Cache-Sicherung beendet. Neustart, Parität, Flash-Next, Toolwirkung und isolierte Leistungspaare offen. |
