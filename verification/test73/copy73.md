# Test73 · Frühe Längenwahl für schwache Kopien

[Einbau](copy73.py) · [C++](copy73.inc) · [Test](copy73_test.py) · [Test72](../test72/copy72.md) · [Roadmap](../../docs/ROADMAP.md)

## Warum früher vergleichen?

Bei [Test71](../../docs/FIELD71.md) brachten Position vier und fünf der 77 schwachen Fünferketten im langen Abschnitt zusammen zehn bestätigte Tokens. Kürzere Prüfungen könnten sich lohnen. Die getrennt beobachteten Kosten stammen aus unterschiedlich ausgewählten Fällen.

Die elf Anfragen mit zwei Kalibrierungen hatten insgesamt [160 schwache Vollangebote](../test72/baseline72.json) vor der Kürzung. Häufigkeiten aus dem Feldzähler `YIELD70.weak` über alle Tiefen zusammen sind 4×1, 5×1, 6×2, 8×1, 12×2, 16×1, 17×1, 30×1 und 44×1 (Angebote × Anfragen). Die Dreierprobe von Test72 kann frühestens bei Angebot 9 beginnen. Vier Dreiermessungen erfordern mindestens die Gelegenheiten 9, 12, 15 und 18. Bei durchgehender Basis fünf kommen vier getrennte Zweierproben hinzu.

| Folge im kontrollierten Vergleich | Früheste reguläre Wahl | Obergrenze im historischen Lauf |
|---|---:|---:|
| Test72, günstige Folge mit bisherigen Zweierkürzungen | 19 | 2 von 11 |
| Test72, Basis durchgehend fünf | 31 | 1 von 11 |
| Test73, beide Folgen | 11 | 6 von 11 |

Dies sind mögliche Anfragen mit ausreichender Länge. Tiefenwechsel, MTP-Veto, Schutzregeln und ungültige Messungen können die Zahlen verringern. Die neue Wahl kann den weiteren Verlauf selbst verändern. Ein Zeitgewinn lässt sich daraus nicht ableiten.

## Verfahren und Schutzregeln

Der Versuch setzt `Q4R_TEST73=1`, `Q4R_COPY73=1` sowie die [bestehende Test72-Zulassung](../test72/copy72.md) voraus. Mit `Q4R_COPY73=0` bleibt Test72 aktiv. Nur bereits erlaubte direkte Fünferangebote mit 4–7 übereinstimmenden Tokens kommen infrage. Das MTP-Veto, starke Treffer, Teilangebote, Konsens, Wiederaufnahme, Barrieren, Verifikation und Sampling bleiben beim bestehenden Server. Jede Kürzung nimmt ein Präfix derselben Kopie. Geänderte Vorschlagslängen können die Zufallsfolge verschieben.

1. Je Anfrage und Tiefenband (ab 0, 16.384, 65.536, 131.072) zunächst sechs gültige Fünferrunden unter der bisherigen Basisregel sammeln. Dann je zwei reale Zweier- und Dreiermessungen anstreben, die schwächer besetzte Länge zuerst, bei Gleichstand zwei. Maximal sechs Versuche in dieser Phase einschließlich ungültiger Runden. Fehlen Daten, bleibt die Basiswahl erhalten. Jede 16. spätere Gelegenheit prüft wie bisher zyklisch fünf, drei, zwei.
2. Für jede Präfixposition alle bestätigten Treffer durch alle tatsächlich bis dahin angebotenen Prüfungen teilen. Auf die vorherige Überlebensrate begrenzen, da sich die Stichproben je Position unterscheiden. Die geschätzten Schritte einer Länge sind eins plus die Summe dieser Raten bis zu dieser Länge. Die Kosten stammen ausschließlich aus gemessenen Runden gleicher Länge im selben Band. Es gibt keine geschätzten Zeiten für fehlende Längen.
3. Der Kandidat muss beim direkten Quotienten aus Gesamtzeit und bestätigten Schritten mehr als fünf Prozent günstiger als die aktuelle Basis aus Test70/71 sein. Zusätzlich beim Vergleich mit gemeinsam geschätztem Präfixertrag die schnellste Zeit des Kandidaten und die langsamste Basiszeit jeweils aus dem Mittel entfernen. Nur bei erneut über fünf Prozent Vorteil die günstigste verbleibende Länge wählen. Die Störung betrifft nur die Zeitmittel. Sie ist eine Heuristik gegen Einzelausreißer, kein Konfidenzintervall. Selektionsverzerrung, geänderte Last und wenige Stichproben bleiben Risiken.

## Nachweis

`Q4R_COPY72` samt `_ARM` bleibt erhalten. Bei Zulassung meldet `Q4R_COPY73` je Anfrage ausschließlich gültig abgeschlossene direkte schwache Prüfungen. `eligible = w2 + w3 + w5 = Σ COPY72_ARM.rounds`. `probes` zählt dafür erzwungene Abweichungen zur Gegenprobe. `ready` zählt reguläre Vergleiche, `changed` nur deren tatsächliche Umwahl gegenüber der Basis. Es gilt `changed ≤ ready` und `ready + probes ≤ eligible`. Die Differenz umfasst unveränderte Kalt- und Sammelrunden. Test72 zählt auch offene oder nachträglich ungültige Entscheidungen in seinen Wahlzählern. Die Kopierrunden sind Teil der bereits gemeldeten Serverzeit.

`python -B verification/test73/copy73_test.py` prüft mit C++17 und UBSan beide alten Schwellen, die neue Schwelle, jeden Gewinner, zensierte Positionen, Zeitspitzen, Mindestabstand, Sperren, Rückfälle und das Probenlimit. Ein zusätzlicher Pfad zur erzeugten `server-context.cpp` aus Test72 oder Test73 prüft Index, Zulassung, Auswahl und Rückmeldung aus dem Server mit synthetischem Slot und kontrollierten Kosten. Die Zeitwerte in den Prüffällen dienen nur zur Auslösung bekannter Entscheidungen.

Für die Geräteprüfung identische Aufgaben mit und ohne `Q4R_COPY73` bei sonst gleicher Konfiguration abwechseln. Probenkosten einschließen, Kalibrierungen getrennt ausweisen und Änderungen, Tiefe, Länge, Ausbeute, Fehler sowie Zeit bis zur korrekten Antwort vergleichen. Zusätzlich starke Kopien, Medienwechsel, Abbruch und Wiederanlauf prüfen. [Messprotokoll](../../docs/BENCHMARK_PROTOCOL.md).

**Lokale Prüfung PASS.** Linux, g++ C++17 mit UBSan. Einzelmodul und aus der gepinnten Test72-Quelle erzeugte Serverfragmente bestanden. Mit beiden Test73-Reglern im Server bestanden außerdem die bisherige [Test72-Kopierprüfung](../test72/copy72_test.py) und die neue Prüfung. Von 60 gültigen direkten Runden im synthetischen Slot wechselten bei günstiger Dreierfolge über 40 nach regulärem Vergleich. Eine falsche Quelle und ein falsches Präfix erhöhten nur den Fehlerzähler. Reine und gemischte MTP-Ausweichrunden blieben getrennt. Das Entfernen der Präfixprüfung und die Umkehr der Ausreißerprüfung beim Kandidaten lösten in isolierten Gegenproben die erwarteten Fehler aus. Kein Lauf mit Modell oder Radeon in dieser Teilprüfung.
