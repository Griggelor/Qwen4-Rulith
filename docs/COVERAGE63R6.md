# Test63 R6 · Stand der 49 Arbeitspakete

[Abnahmekriterien je Aufgabe](NANO_BACKLOG63.md) · [Roadmap](ROADMAP.md) · [Prüfprogramme](../verification/test63/README.md)

Stand 23.12.2026 nach dem [erfolgreichen Windows-Bau und den CPU-Tests](TEST63R6.md). Jede Zeile nennt den belegten Teil und die nächste fehlende Bedingung. Die letzte Spalte gilt für die vollständige Abnahme des jeweiligen Arbeitspakets. NOT_RUN bezeichnet einen ausstehenden Versuch. BLOCKED bedeutet, dass zuerst ein Vorversuch, ein Artefakt oder ein Kostenbeleg fehlt. Ein CPU-Test prüft ausschließlich seinen angegebenen Vertrag. R5 ist die letzte Feldmessung. Die experimentellen Pfade ändern weder den Ziel-Sampler noch die Kontextgrenzen.

| ID | Vorliegender Stand | Für die Abnahme fehlt | Abnahme |
| --- | --- | --- | --- |
| A0 | [Matrix](../verification/test63/metrics/matrix.json), R3-Zähler, R5-Bildserie | Gleiche Vorlagen, Gewichte, Sitzungen und Tokenzahlen für den gepaarten Vergleich | NOT_RUN |
| A1 | R6 trennt Draft, Ziel, Übergabe und Verifikation mit gemeinsamer Uhr | Reale Zuordnung, Abdeckung und Kosten der Diagnose | NOT_RUN |
| A2 | 18 R5-Speicherproben, Phasen 0 bis 4 | Restore, Unload, Residenz und reproduzierbarer Peak | NOT_RUN |
| A3 | [Rundenkosten](DECODE63R6.md), Präfixbereinigung und Kampagnenprüfung | Vollständiger Satz gepaarter Messungen mit Client-TTFT | NOT_RUN |
| D0 | Samplerpfade und [Min-p-Kontrolle](FILTER63R6.md) für ein enges Profil | Exakte q nach allen aktiven Filtern und RNG-Zustand gegen Referenz | NOT_RUN |
| D1 | CPU-Vorauswahl in Originaldimension, Fehlschläge erfasst | Realer Q8_0-Kopf, Trefferrate und Zusatzspeicher im Schatten | NOT_RUN |
| D2 | Konservative Q8_0-Schranke auf synthetischen Blöcken | Eigener GPU-Ausgang für IDs und Werte nach D0/D1 | BLOCKED |
| D3 | Messfenster und feste Referenzbreite | Korrigierter Vorschlag, feste Breiten und Gesamtkosten nach D2 | BLOCKED |
| D4 | Lokale IDs in CPU-Kandidatenbank | Aktuelle Scores, Epochen und D3-Parität im Server | BLOCKED |
| D5 | Rationale Min-p-Referenz und Ablehnungsfälle | Gemessene Hostkosten und bitgleiche Ziehungen mit echtem Sampler | BLOCKED |
| E0 | R5 liefert nur einzeilige Treffer. R6 liest auch Ansichten mit Zeilenabstand | Mehrzeilige Histogramme und Blockbelegung auf gfx1151 | NOT_RUN |
| E1 | [Gruppierungsrechnung](LAYOUT63R6.md) | Belegte Wiederverwendung je W1-Experte vor neuem MXFP4-Kernel | BLOCKED |
| E2 | W2-Gruppen, Skalen und Nullfälle auf CPU geprüft | Mehrzeilige W2-Parität und Laufzeit für reale Verteilungen | NOT_RUN |
| G1 | Q/K/V-Layout und Wiederverwendung im CPU-Modell | Reale Q8_1-Konvertierungen und versetzte GPU-Ausgaben | NOT_RUN |
| G2 | Abhängigkeiten dokumentiert | G1 und E1, Lebensdauer und Zeitgewinn des zweiten Streams | BLOCKED |
| G3 | Zustandskosten als eigene Messfrage erfasst | Anteil gepolsterter Zeilen, Aufwand beim Restore | BLOCKED |
| I0 | Orakel mit Integerordnung, NaN, Nullvorzeichen, Masken und absoluten IDs | Abgleich mit tatsächlichen HIP-Ergebnissen an den Übergängen | NOT_RUN |
| I1 | Gepackter Pfad enthalten. R5 meldet INDEX63-Dispatch | Isolierte Werte-, Mengen- und Zeitparität für T 1 bis 4 | NOT_RUN |
| I2 | CPU-Vergleich für zwei, vier und acht Teilmengen | Zwei GPU-Bereiche und exakter Merge mit Originaloffsets | NOT_RUN |
| I3 | [CPU-Test](../verification/test63/index/test_filter63.py) bewertet alte IDs neu, dedupliziert und fällt bei Überlauf zurück | PP und Verify auf Gerät mit tatsächlichem Verkehr | NOT_RUN |
| I4 | Direkter Gather enthalten, R5 meldet Dispatch | Abdeckung und Ablehnungen je Fall, entfallene Materialisierung | NOT_RUN |
| P0 | [58 Textintervalle](PREFILL63R6.md), R6 sampelt auch große Graphen | Kalte identische 2.048er-Blöcke in allen Kontextbändern | NOT_RUN |
| P1 | R6 protokolliert Geometrien und rohe Zeit | Heißeste echte Q8_0-Geometrie und Mehrfacharbeit aus P0 bestimmen | BLOCKED |
| P2 | CPU-Kacheln und Resthistogramm für W1/W2 | Geräteverteilung und Restlaufzeit vor neuer Partitionierung | NOT_RUN |
| P3 | Planer für die letzten beiden Teilstücke | Echte Kostentabelle, unveränderte Grenzen und Vergleich mit 521er-Rest | NOT_RUN |
| P4 | Abhängigkeit von P1/P2 erfasst | Nachweis freier Kapazität und Vergleich mit und ohne Graph | BLOCKED |
| P5 | R5 erfolgreich mit CPU-Wiederholung. R6 schützt die letzte Abwärtsprojektion | F32-Vergleich, zehn GPU-Bilder ohne Wiederholung, korrekte Antworten | NOT_RUN |
| P6 | Getrennte Budgetrechnung für Text und Bilder | Kalt bei 131.072 und 134.073, MTP und gesamte Bildzeit einschließen | NOT_RUN |
| L1 | [Segmentierte CPU-Suche](CANDIDATES63R6.md) mit Grenzen und Reset | Echte Rollen-, Werkzeug- und Bildgrenzen des Templates | NOT_RUN |
| L2 | Schwellen aus R5 und bedingte Fortsetzung berechnet | Breitenmessung, getrennte Kalibrierung und Prüfung nach D3/E1 | BLOCKED |
| L3 | R3 prüft Hidden-Zeilen und Übergaben | Kostenbeleg und Gleichheit jeder ausgelassenen Nachführung | BLOCKED |
| L4 | Simulierter Schreibtest, Template- und Abbruchtests | Echte Modellantworten und Wiederholung ohne doppelte Nebenwirkung im Mock | NOT_RUN |
| Z1 | Synthetische Kontroll- und Rücknahmetests | Serielle Referenz, Selbstvergleich und jeder Ablehnungspunkt auf dem Gerät | NOT_RUN |
| Z2 | Kampagnenauswerter vorhanden | Mindestens drei alternierende Paare pro Fall, Streuung prüfen | NOT_RUN |
| Z3 | Ein Diagnoseprofil, getrennte Schalter | Isoliert bewährte Änderungen, Kombinationsmatrix und Rücknahme | BLOCKED |
| R0 | Runden, Quellen, Tiefen und R6-Zeitfenster | Zellklasse, Experten und GPU-Zeit pro realer Quelle vollständig zuordnen | NOT_RUN |
| R1 | 4.096 Plätze, vier IDs, getrennte Zähler und Epochen auf CPU | Treffer und Kosten je realem Slot | NOT_RUN |
| R2 | Schattenvergleich und gemischte CPU-Kette | Echte Zielannahme und Ertrag pro gestarteter Runde nach D0/L1 | BLOCKED |
| R3 | Zyklen, Wiederholungen und Zahlenschritte als CPU-Kandidaten | Zählung am realen Verlauf ohne Fehlübernahme | NOT_RUN |
| R4 | Serielle CPU-Baumreferenzen | Getrennte Zustände, Verzweigung und Rücknahme nach R2/L3 | BLOCKED |
| R5 | CPU-Kostenwahl für zugelassene Quellen | Kalibrierte Kosten und unabhängige Folgen nach R0/L2/E0 | BLOCKED |
| H0 | Volle synthetische Bitgitter mit Nachrechnung | Reale Q8_0-Gewichte, Trefferquote und Durchsatz gegen Vollprodukt | NOT_RUN |
| H1 | Konservativer Restfehler auf Q8_0-Blöcken | Hoher Kopfanteil und nachgewiesene Schranken für reale GPU-Rundung | BLOCKED |
| F0 | [Header und Metadaten](../verification/test63/f0/README.md) für 81 Tensoren | Vollständige Datei, Hash, Rechte und Tokenizerabgleich | BLOCKED |
| F1 | [Positionsmodell](../verification/test63/f0/state_r6.py) für fünf Abgriffe | F0/A2 und numerisch richtige Hidden-Werte am echten Modell | BLOCKED |
| F2 | CPU-Modell verwirft unvollständige Historie der fünften Schicht | Vollständige Attention-Historie, Faltung und Rollback mit Gewichten | BLOCKED |
| F3 | Wechsel vor F2 gesperrt | Warmer Wechsel und Tail-Vertrag mit gleicher Verteilung | BLOCKED |
| M0 | CPU-Vorbereitung für zwei Enden mit Epochenprüfung | Überlappung ohne Warten und ohne veraltete Treffer nach R2 | BLOCKED |
| M1 | Keine physische KV-Reserve umgewidmet | Gleichzeitig nichtresidente Gewichte und nachweislich ungenutzte Seiten | BLOCKED |

**A2 im R5-Lauf.** Höchster beobachteter lokaler Verbrauch 65.642 MiB bei 113.629 MiB Budget. Kleinste beobachtete Reserven für HIP, Host und Commit jeweils 41.041, 10.377 und 59.678 MiB. Das sind getrennte Stichproben auf gemeinsam genutztem Speicher. Sie dürfen nicht addiert werden. Vollständiges Layer-Offload und ein Hostpuffer beweisen keine physische Residenz einzelner Seiten.

**Reihenfolge.** Zuerst Bildübergabe und reale Dispatches prüfen. Anschließend PP-Geometrien und Rundenanteile mit ausgeschalteter Diagnose gegenmessen. D3, E1 und weitere Änderungen hängen an diesen Ergebnissen. Der fünfte DFlash2-Block hat volle Attention. Ein auf 16.384 Positionen gekürzter Verlauf kann dafür keine Gleichheit garantieren.
