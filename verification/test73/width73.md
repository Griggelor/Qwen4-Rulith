# Test73 · Zwei belegte MTP-Breiten

## Ausgangslage

[HTTP72](../test72/synthetic.json) enthält für sechs zugelassene Anfragen zusammen nur drei verwertbare Beobachtungen, einen Ausfall wegen Datenmangels und keinen Vergleich. Auch die Paarregel hätte dort keine zwei Breiten mit je acht Proben vorgefunden. Im [Test71-Aggregat](../test72/baseline72.json) erreichten zehn von elf Antworten einschließlich Kalibrierungen in der Summe alle drei Schwellen. Bei fortlaufender Zählung über alle Tiefen hatten diese zehn zwangsläufig zwischenzeitlich genau zwei belegte Breiten. Ob in diesem Zeitraum eine Neuwahl anstand, dieselbe Tiefe vorlag und der Regler zugelassen war, ist aus den Summen nicht rekonstruierbar. Ein Test72-Feldlauf fehlt.

## Auswahl

`Q4R_TEST73=1` und `Q4R_MTP73=1` setzen alle bisherigen Zulassungen einschließlich Test72 und MTP72 voraus. Die vorhandenen acht Runden je Haltephase, feste Breiten, Seed-Schutz, Reihenfolge der Kaltproben und die nachgelagerte Kontrollprobe bei mehr als 192 Schritten Abstand bleiben erhalten. Die Zusatzregel läuft nur bei regulären Neuwahlen mit Obergrenze drei. Der Verifizierer und die Zufallsziehung bleiben unverändert. Eine andere Vorschlagsbreite kann die Folge zufälliger Ausgaben verändern.

1. Test72 bleibt für alle vollständig belegten Breiten zuständig. Für einen Zusatzvergleich müssen alle drei Breiten in der bisherigen Adaption mindestens vier Messungen aufweisen. Die vorgeschlagene Basis und genau eine weitere Breite brauchen mindestens acht gültige reine MTP-Runden derselben Anfrage im selben Tiefenband. Die letzte Messung beider Breiten in der Adaption darf höchstens 192 Schritte zurückliegen.
2. Kosten sind die gesamte Rundenzeit geteilt durch die Summe bestätigter Schritte inklusive Bonus bzw. Korrektur. Die Alternative muss sowohl in den jüngsten acht als auch in den letzten bis zu 32 Beobachtungen je Breite mehr als 8 % günstiger sein. In **beiden** Vierergruppen der jüngsten acht muss sie zusätzlich mehr als 4 % gewinnen. Das verhindert einen Wechsel allein durch eine einzelne Verzögerung. Bei nur acht Proben fallen die langen und kurzen Fenster zusammen. Die Schwellen sind Versuchswerte, kein statistischer Signifikanznachweis.
3. Sonst bleibt der bisherige Vorschlag bestehen. Eine fällige Kontrollprobe hat weiterhin Vorrang. Es gibt keine zusätzlichen Verifizierungen, GPU-Wartepunkte oder Kopien von Tokenfolgen.

## Auswertung

Bei angeforderten Schaltern ergänzt `Q4R_MTP73` den unveränderten `Q4R_MTP72`-Bericht je Anfrage. `enabled=0` bedeutet keine Zulassung. Dann bleiben alle neuen Zähler null.

- `pairs` zählt zulässige Paarvergleiche innerhalb von `MTP72.sparse`. `proposed` zählt deren Wechselvorschläge.
- `selected + overridden = proposed`. Die Breite nach der Kontrollprobe ist entweder gleich oder abweichend. Eine identische Kontrollprobe zählt als Übereinstimmung. Eine Wahl kann auch eine bereits vorher gehaltene Breite bestätigen.
- `pure` zählt höchstens eine nachgewiesene Ausführung je übereinstimmender Wahl. Dafür muss in genau dieser Runde eine neue gültige reine Test72-Beobachtung derselben Breite eintreffen. Mischrunden, verkürzte Vorschläge, ungültige Präfixe und spätere Halterunden liefern keinen solchen Beleg.
- Bei aktivem Test73-Regler gilt entsprechend `selected72 + overridden72 = MTP72.changed` und `pure72 <= selected72` für die bisherigen Test72-Vorschläge.

## Prüfung und Grenzen

`python -B verification/test73/width73_test.py` prüft die Kostenregeln mit GCC und UBSan. Als zusätzliches Argument das erzeugte Verzeichnis `tools/server` angeben, um die echten Fragmente der Zulassung, Auswahl, Haltephase, Kontrollprobe und Beobachtung mit synthetischen Slots auszuführen. Ein Test72-Quelltext wird nur im Speicher ergänzt. Die Gegenprobe mit 8/8/5 Beobachtungen, Kosten 100/180/450 µs und 1/2/3 bestätigten Schritten je Breite ergibt für acht Schritte 800 µs bei Test72 und 720 µs bei Test73. Das sind vorgegebene Kosten und kein gemessener Durchsatz. Abgewandelte Fälle prüfen alle sechs geordneten Paare, harte Grenzen, Ausreißer, Drift, Sperren, Überstimmung und Rücksetzen.

Auf der Radeon bei sonst gleichen Einstellungen `Q4R_MTP73=0` gegen den aktiven Pfad vergleichen. Erst bei ausreichenden Paaren und ausgeführten Umwahlen die vollständige Zeit je korrekter Aufgabe über wechselnde Paare bewerten. Unterschiedliche Aufgabenphasen, nicht zufällig zugewiesene Breiten und Kosten beim Formwechsel können den vermeintlichen Vorteil aufheben.

## Windows-Integration

Die reine 90-Token-Folge ergab 16/8/8 Beobachtungen und keinen Paarvergleich. In der [gezielten Kontrollserie](probe73.md) traten bei 1–3 gemischten Startprüfungen 17/8/7, 18/8/6 bzw. 19/8/5 reine Beobachtungen auf. 24 Paarvergleiche, kein Vorschlag und kein ausgeführter Wechsel. Alle 16 Antworten stimmten mit der vorgegebenen Tokenfolge überein. Das begrenzt den Nachweis der Umwahl auf die kontrollierten C++-Fälle.
