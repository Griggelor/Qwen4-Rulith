# Test37 auf der Radeon 8060S

20. Dezember 2026 · [Paket und Prüfsummen](TEST37.md) · [Studio-Einstellungen](TEST37_STUDIO.md) · [Messmethode](BENCHMARK_PROTOCOL.md) · [Stand](STATUS.md)

**Muse Glimmer 1.5 INT4 einschließlich DFlash-2 und Mistral 5 Nano Preview MXFP4 MoE einschließlich Auto-MTP laufen in Studio.** Die erste Serie umfasst 20 abgeschlossene Antworten in fünf Prozessen. Ein sechster Prozess lud Nano ohne Draft bis zur Bereitschaft und blieb ohne abgeschlossene Anfrage. Die neue Chat-Suche wurde in sechs von acht Nano-Antworten mit Auto-MTP tatsächlich zur Verifikation verwendet.

## Gemessene Raten

| Lauf | Antworten | Eingabe ohne Cache | Kalter Prefill in tok/s | Gemessene Ausgabetoken | Decode in s | Decode in tok/s | Spanne je Antwort |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| G0 · Muse | 3 | 27.036 | 404,86 | 748 | 56,020 | 13,35 | 13,31–13,37 |
| G2 · Muse DFlash-2 | 6 | 27.036 | 401,65 | 1.353 | 63,720 | 21,23 | 17,98–23,15 |
| N0 · Nano | 3 | 25.263 | 332,10 | 736 | 25,829 | 28,50 | 28,39–28,72 |
| N3a · Nano Auto | 4 | 25.263 | 326,73 | 1.257 | 40,855 | 30,77 | 29,79–32,05 |
| N3b · Nano Auto | 4 | Teilcache | – | 773 | 24,849 | 31,11 | 30,17–33,16 |

Die gemessenen Unterschiede gegenüber dem jeweiligen Basislauf betragen bei Muse **+59,0 %** und bei Nano über beide N3-Prozesse **+8,4 %** (2.030 zeitlich erfasste Token in 65,704 s, also 30,90 tok/s). Das sind Beobachtungen aus unterschiedlich langen Antworten. Eine identische Aufgabenfolge, identische Sampling-Entscheidungen und gleiche Modellantworten sind nicht belegt. Pro Konfiguration liegt höchstens ein kalter Prefill vor. Unterschiedliche Aufgaben und Kontextlängen erlauben keinen direkten Leistungsvergleich mit früheren Rekorden oder der Stock-Engine.

Die erste G2-Antwort erreicht 17,98 tok/s. Die fünf Folgeantworten zusammen erreichen 22,04 tok/s. In N3b stammen 18.432 der ersten 25.263 Positionen aus dem Cache. Die übrigen 6.831 Positionen benötigen 21,578 s. Der Vergleich mit den 77,320 s für 25.263 Positionen in N3a würde die Wirkung des Caches dem Drafter zurechnen.

**Laufbedingungen.** Je ein Slot, 262.144 konfigurierte Kontextpositionen, rund 25–29K belegt, F16-KV, Ziel-Batch und physischer Ziel-Batch je 2.048, kein Projektor. ROCm meldet 53/53 ausgelagerte Schichten für Muse, 6/6 für den DFlash-Assistenten und 42/42 für Nano. Beim Muse-Assistenten ist der physische Batch 64. Die geladenen Dateien und das Paket wurden auf dem Gerät nicht erneut gehasht.

**Prüfung.** Der [Auswerter](../verification/analysis37/evidence37.py) meldet keine fehlerhaften Datensätze. Unabhängig dagegen geprüft wurden Prompt- und Ausgabezeiten, Tokenzahlen und Kontextlängen aller 20 Anfragen. Die Rate ist die Summe von `gen - 1` je Antwort geteilt durch die Summe der Decode-Zeit. Das erste Token entsteht beim Prefill. Alle 14 spekulativen Antworten haben ausgeglichene Rundenzähler. G0 hat keine separaten Rundenberichte. Alle 20 Anfragen endeten mit `restores=0` und `truncated=0`. Die Prozesse wurden laut Studio nach Leerlauf beendet. Das letzte Beendigungssignal ist kein Beleg für einen Abbruch während der Generierung.

## Muse und die vierte Position

- **PASS** für Laden des zuvor blockierten Originalmodells, Ausgabe und Folgefragen. DFlash-2 ist in allen sechs G2-Anfragen als Quelle nachgewiesen. Die Meldung zur fehlenden Auto-MTP-Eignung betrifft einen anderen Pfad.
- **PASS** für den kompakten Rücktransport. Der reale Block hat fünf Zeilen inklusive Anker. Je Zeile werden 272 statt 6.656 F32-Werte abgerufen, insgesamt 5.440 statt 133.120 Bytes. Nach dem Aufwärmen meldet der Graph vier projizierte Zeilen. Der Pfad mit direktem Zugriff auf die fünf Zielschichten war aktiv.
- **Offen** ist die vierte Verifikationsposition. Der Assistent war mit Maximum vier initialisiert, erzeugte einen Fünferblock und übergab pro Runde drei Vorschläge. Der Server meldete `configured=4 capacity=3` und `block_rows=5 offered=3 cap=3`. Der Selektor in `common/speculative.cpp` nutzt die vom Server erlaubte Präfixlänge. Die Logs unterscheiden Laufzeitlimit und Slot-Tabelle nicht vollständig. Die fünfte Zeile kann über die nichtkausale Attention auch die früheren Positionen beeinflussen. Sie einfach zu entfernen erfordert eine eigene Paritätsprüfung.

| Position | Erreicht | Angenommen | Bedingte Annahme |
| --- | ---: | ---: | ---: |
| 1 | 622 | 358 | 57,6 % |
| 2 | 358 | 230 | 64,2 % |
| 3 | 230 | 143 | 62,2 % |

731 von 1.866 angebotenen Token wurden übernommen. Einschließlich der Zielziehung entstanden 2,175 Token je Prüfrunde bei 102,44 ms je Runde. Die nächste Position hätte nur in 143 von 622 Runden eine Chance gehabt. Bei gleichem bisherigen Verlauf läge der rechnerische Spielraum für die Mehrkosten bei höchstens **10,83 ms je Runde**, selbst wenn jedes vierte Token angenommen würde. Für eine tatsächliche Annahmequote von beispielsweise 60 % an der vierten Position wären es 6,50 ms. Das ist eine Prüfschwelle für den nächsten Vergleich.

## Nano und das Chat-Lexikon

**N4 ist nicht nachgewiesen.** Beide Auto-Prozesse melden ein mehrfach gesetztes `--spec-draft-n-max`. Laut Parser zählt der letzte Wert. Beide melden `requested=3 initialized=3 effective=3 wide=0`, `bound=0 learn=1`, eingebettetes MTP, drei Rollback-Positionen und aktiven Lookup. Welche Werte zuvor gesetzt wurden, ist nicht ersichtlich. Ein explizit gewähltes Maximum darf die Engine nicht stillschweigend übergehen.

| Quelle | Runden | Angebotene Token | Übernommen | ms je Runde bis Prüfentscheidung | Token/s bis Prüfentscheidung |
| --- | ---: | ---: | ---: | ---: | ---: |
| MTP mit 1 Vorschlag | 505 | 505 | 284 | 49,88 | 31,32 |
| MTP mit 2 Vorschlägen | 461 | 922 | 427 | 61,85 | 31,15 |
| MTP mit 3 Vorschlägen | 105 | 315 | 119 | 74,25 | 28,73 |
| Exakte Suche | 44 | 94 | 52 | 57,74 | 37,79 |
| Lexikon | 18 | 25 | 12 | 51,36 | 32,45 |
| Phrasensuche | 1 | 2 | 2 | 49,57 | 60,52 |

Die Quellraten verwenden `(rounds + kept) / through_us × 1.000.000`. Der Endpunkt ist die Entscheidung des Verifizierers. Die Auswahl der Quelle hängt vom Inhalt und den bisherigen Messwerten ab. Die Tabelle ist kein kontrollierter Vergleich fester Breiten. Insbesondere erlaubt die einzelne Phrasenrunde keine Durchsatzprognose.

Insgesamt wurden 896 von 1.863 Vorschlägen in 1.134 Runden übernommen. Das ergibt 1,79 Ausgabetoken je Runde. 830 übernommene Token stammen vom MTP-Kopf, 52 von der exakten Suche und 14 vom neuen Lexikon einschließlich Phrasen. Die beiden neuen Quellen benötigten zusammen 11,602 ms Suchzeit über alle acht Antworten, etwa 0,018 % der gesamten Decode-Zeit. Die 14 Treffer sind kein Nachweis für 14 zusätzlich gesparte Modellaufrufe. MTP hätte dieselben Token treffen können.

- Das Lexikon meldet 23 Treffer bei 1.077 Suchen. Es verifiziert 18 davon. Die Phrasensuche findet eine passende Stelle bei 1.054 Suchen. Die Suchkosten sind klein, die Abdeckung bleibt gering.
- Der [Prädiktor](../research/test37/lex37.h) begrenzt die erste Lernphase auf 2.048 Folgepositionen. Für den ersten kalten N3-Lauf wurden 23.216 frühere Positionen ausgelassen. 22.535 Kollisionen bei 69.037 Aktualisierungen über alle Antworten motivieren einen Test mit größerer oder zweifach belegter Tabelle. Kollisionen belegen keinen Verlust in gleicher Höhe.
- Die Chat-Vorlage meldet aktivierte Planung und deren Erhalt. Die Zähler kennzeichnen keine Textabschnitte. Ob ein konkreter Treffer aus einem Plan, einer Nutzereingabe oder einer früheren Antwort kam, bleibt unbekannt.
- Der Zeitregler startet bei allen acht Anfragen neu, obwohl dieselbe Kontextklasse aktiv bleibt. Das entspricht der Rücksetzung in `q4r_single_reset` bei neuer Aufgabe. Als Versuch nur statistische Laufzeiten mit geringem Anfangsgewicht für eine gesichert fortgesetzte Sitzung übernehmen. Token-IDs, Texte, Sampling-Zustände und Vorschläge bleiben an die Anfrage gebunden.

## Wo die Zeit bleibt

Für eine grobe Aufteilung wurden Serverfenster mit mindestens 16 Durchläufen, höchstens vier Zeilen pro Durchlauf im Mittel, weniger als 1 % gemeldeter Lücke und höchstens 200 ms mittlerer Dauer je Durchlauf ausgewählt. Dadurch bleiben lange Pausen und die großen Prefill-Blöcke außerhalb dieser Stichprobe.

| Lauf | Fenster / Durchläufe | Zeit je Durchlauf | Ziel-Decode | Draft | Nachführung | Sampling |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| G2 | 12 / 358 | 101,74 ms | 81,54 ms | 14,72 ms | 1,01 ms | 1,81 ms |
| N3a und N3b | 19 / 973 | 59,11 ms | 46,56 ms | 8,68 ms | 0,82 ms | 1,75 ms |

Das sind Zeitbereiche des Servers. Die Anteile von 80,2 % bei Muse und 78,8 % bei Nano für den Ziel-Decode enthalten Wartezeiten. Die Diagnose ist kein GPU-Kernelprofil. Beim ersten G2-Block enthält der kumulative Abruf der Schichtdaten 65,23 s. Die zugehörige Funktion synchronisiert zuerst den Zielkontext. Die Zeit überschneidet sich mit der Prefill-Arbeit und darf weder nochmals addiert noch vollständig als Kopierzeit angesetzt werden.

## Prioritäten für die nächste Runde

1. **Muse** · Herkunft des Dreierlimits protokollieren. Mit identischem Fünferblock drei gegen vier verifizierbare Vorschläge vergleichen. Nutzergrenzen beachten. Für größere Blöcke separat Draftzeit, Verifikationszeit, Annahme nach Position und Antwortqualität prüfen.
2. **Nano** · Doppelte Übergabe des Maximums an der Schnittstelle zwischen Studio, Launcher und Server lokalisieren. N4 erst mit `requested=4 initialized=4` als eigenen Lauf werten. Bei aktivem kurzen Pfad darf `effective=3` folgen. Breiten eins und zwei als Startwerte vergleichen, Breite drei weiter stichprobenartig prüfen. Größere Breiten zeigen hier keinen gesicherten Vorteil.
3. **Zielmodell und Prefill** · Bei Nano die tatsächlich beobachteten Verifikationsformen mit zwei bis vier Zeilen und 56 indizierten MXFP4-Operationen profilieren. Bei Muse Ziel-Decode und die vier Verifikationszeilen getrennt messen. Die Proben waren ohne explizite GPU-Synchronisierung. Kalten Prefill bei 2K, 8K und etwa 25K getrennt messen.
4. **Chat-Suche** · Mit demselben N3-Lauf exakte Suche allein gegen Lexikon und Phrasen vergleichen. Danach die Historienabdeckung und die Tabellengröße einzeln variieren. Inhalt und Planungstext nicht speichern. Vor einem zusätzlichen neuronalen Drafter zuerst den messbaren Vorteil gegenüber MTP ermitteln.

Für eine Freigabe bleiben mindestens drei abwechselnde Paare mit identischen Eingaben, kontrolliertem Cache, gleicher Länge und Sampling-Konfiguration, Zeit bis zum ersten sichtbaren Token sowie Prüfung von Ausgabequalität, Abbruch, Fortsetzung und Langkontext offen. Flash-Next und Qwen4 sind in dieser Serie nicht enthalten. Die Engine und das veröffentlichte Test37-Paket wurden für diese Auswertung nicht verändert.
