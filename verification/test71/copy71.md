# Test71 · Wiederholte Fehlkopien vermeiden

[Test70-Probe](../test70/synthetic.json) · [Einbau](copy71.py) · [Rückmeldung](copy71.inc) · [CPU-Prüfung](copy71_test.py) · [Bisherige Folgefenster](../test70/yield70.md)

## Warum der Fehler teuer war

Im künstlichen Störfall von Test70 lag in einer langen bekannten Folge eine Abweichung. Das Zielmodell korrigierte die Kopie sofort. Beim nächsten Suchen traf der Index aber wiederholt auf dieselbe Fortsetzung aus einem anderen Abschnitt. Je mehr gleiche Tokens der Verifizierer bestätigte, desto länger wurde auch die Übereinstimmung vor dem ungeeigneten nächsten Token. Der Schutz langer Treffer ließ diese Vorschläge trotz des sonst geltenden kurzen Rückzugs zu. Das führte zu 36 direkten Prüfungen und nur 27 bestätigten Vorschlägen bei insgesamt 177 angebotenen. Die Ausgabe blieb dabei korrekt.

## Wie die Auswahl reagiert

Der Versuch setzt `Q4R_COPY71=1` und die tatsächliche Zulassung von `Q4R_YIELD70` voraus. `Q4R_TEST71=0` und `Q4R_COPY71=0` sperren ihn. Die bisherigen Einschränkungen für Modell, Kopf, Temperatur, Slot, feste Vorgaben, Shadow, Seed und Wiedergabe bleiben bestehen.

1. Nur für eine direkte Kopie mit mindestens acht übereinstimmenden Tokens zählt die erste vom Ziel verworfene Position. Die vorangehenden angenommenen IDs müssen exakt zum Vorschlag passen. Der Verifizierer liefert die Korrektur. Alle späteren verworfenen Vorschläge werden ignoriert.
2. Die Rückmeldung gilt erst, nachdem der akzeptierte Teil und der Korrekturtoken tatsächlich in der bestätigten Textfolge eingetragen wurden. Bei einer Abweichung, zu kurzem Kontext, Medien-, Steuer- oder Wiederholungsgrenze wird sie verworfen.
3. Pro Anfrage gibt es 64 Plätze für die letzten acht IDs vor der Korrektur, die verworfene ID und die bestätigte Alternative. Alle acht IDs werden vor der Verwendung erneut verglichen. Eine Kollision kann eine frühere Beobachtung verdrängen. Die Beobachtung gilt höchstens 96 bestätigte Textpositionen. Sobald das Ziel denselben Übergang doch bestätigt, entfällt die Sperre. Kontextwechsel, Rücksicherung und Textgrenzen verwerfen die aktiven Einträge.
4. Eine bekannte Fehlstelle im Inneren eines neuen direkten Vorschlags kürzt ihn bis unmittelbar vor diese Stelle. Bei einem Konflikt an der ersten Position sucht der Index eine bestätigte Alternative. Dabei prüft er bis zu 32 Vorkommen pro 32er-, 16er- und 8er-Schlüssel. Der Kandidat muss im vorhandenen Text stehen, mit der bestätigten Korrektur beginnen und innerhalb der Kopiergrenzen liegen. Der erste volle Treffer gewinnt. Sonst wird die längste verfügbare sichere Teilfolge bevorzugt, bei gleicher Breite die längere Übereinstimmung. Ohne passende Alternative entfällt das direkte Angebot, einschließlich der kurzen Ersatzsuche für diese Runde.
5. Die bisherige Kette der Folgefenster endet bei einem solchen Konflikt. Das Ziel prüft weiterhin jeden vorgeschlagenen Token. Mischketten, MTP-Verteilungen, Zufallszustände, Rücknahmegrenzen und die bisherige Kostenschätzung werden durch die Rückmeldung nicht umgeschrieben.

## Auswertung

`Q4R_COPY71` enthält pro zugelassener Wörterbuchanfrage die folgenden Zähler, wenn der Versuch angefordert ist. Keine Text-IDs, Hashwerte oder Korrekturen erscheinen darin.

| Feld | Bedeutung |
|---|---|
| `enabled` | Tatsächliche Zulassung in dieser Anfrage |
| `learned` | Nach der tatsächlichen Übernahme gespeicherte Korrekturen |
| `matched` | Spätere Konflikte mit einer gespeicherten Fehlfortsetzung |
| `rerouted` | Andere bestätigte Quelle im Wörterbuch gefunden |
| `trimmed` | Gültiger Anfang vor der Fehlstelle angeboten |
| `skipped` | Direktes Angebot ohne geeignete Alternative ausgelassen |
| `expired` | Beim Nachschlagen wegen Alters entfernte Einträge |
| `cleared` | Verdrängung, Gegenbeleg oder Textgrenze |

Es gilt `matched = rerouted + trimmed + skipped` sowie `expired + cleared ≤ learned`. Die Zahlen messen Entscheidungen bei der Suche. Für die Abnahme sind `Q4R_DICT66`, `Q4R_ROUND68`, Antwortdauer und korrekte Folgeantwort gemeinsam zu bewerten. Schon bestätigte Kopien sind in den bisherigen Summen enthalten.

## Lokale CPU-Prüfungen

`python verification/test71/copy71_test.py` kompiliert unter C++17 mit UBSan. Geprüft sind alle fünf Ablehnungspositionen, unvollständige Übernahme, Abweichung vom bestätigten Strom, Aktivierung, Hashkollisionen, Altersgrenze, Gegenbelege und die auf weniger als 4 KiB begrenzte Zustandsgröße.

Mit zusätzlichem Pfad zur generierten Test70- oder Test71-Datei `server-context.cpp` prüft derselbe Aufruf das eingebaute Wörterbuch. Die Test70-Datei wird dabei im Speicher um den Test71-Schritt ergänzt. Der Test umfasst einen Ringumlauf, den unveränderten hypothetischen Mischpfad, gekürzte Vorschläge, die Aufhebung vorgemerkter Fenster und 100 Kombinationen von Trefferlänge, Fehlerposition und Restbudget. Beide Aufrufe sowie die bisherigen Test70-Grenztests bestanden lokal.

| Erzwungene Folge am eingebauten Index | Direkte Prüfungen | Bestätigt / angeboten | Zusätzliche Einzelziehung am Ende |
|---|---:|---:|---:|
| Unverändert, Versuch aus oder an | 11 | 52 / 52 | 0 |
| Störung, Versuch aus | 36 | 27 / 177 | 0 |
| Störung, Versuch an | 12 | 50 / 60 | 1 |

Im positiven Fall blieben 30 bestätigte Vorschläge aus sechs Folgefenstern erhalten. Im Störfall führten zwei bestätigte Korrekturen zu fünf erfolgreichen Quellenwechseln. Die erste fehlerhafte Fortsetzung wurde weiterhin vollständig abgewiesen. Die Werte stammen aus der lokalen Indexsimulation mit einer festen Zielantwort. Reale Trefferhäufigkeit, Zeit pro bestätigtem Schritt und Nutzen auf der Radeon sind offen.
