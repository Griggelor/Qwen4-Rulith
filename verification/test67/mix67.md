# Test67 · MTP und Wörterbuch in einer Zielprüfung

Der direkte Test66-Treffer hat weiter Vorrang. Bleibt er aus, kann Nano die Suche nach **einem oder zwei tatsächlich gezogenen MTP-Tokens** wiederholen. Dafür betrachtet der Index den bestätigten Text und das gezogene Präfix zusammen. So kann er eine passende Passage schon dann finden, wenn der Satzanfang leicht abweicht. Ein Treffer spart den nächsten MTP-Aufruf nur, wenn der Kopiervorschlag in die laufende Runde passt.

## Beispiel und Grenzen

Bei einer maximalen Breite von drei kann die Runde mit einem MTP-Token beginnen und mit zwei Texttokens enden. Falls die erste Suche fehlschlägt, darf das zweite MTP-Token gezogen werden und ein Texttoken folgen. Ohne Treffer läuft die bisherige MTP-Schleife weiter. Mit Breite eins gibt es keinen Platz für eine Ergänzung.

- Der Index prüft die Tokenfolge exakt und sucht in derselben begrenzten Historie wie Test66. Der Suchschlüssel enthält 4 bis 32 Tokens. Das hypothetische Präfix erscheint ausschließlich in der Suchanfrage. Erst bestätigte Ausgabe gelangt in den Index.
- Jede MTP-Position behält die Verteilung `q`, aus der genau dieses Token gezogen wurde. Die Kopierposition hat eine leere `q`-Zeile. Dort zieht der vorhandene Prüfer aus der Zielverteilung und vergleicht mit dem Textvorschlag. Die erste Abweichung beendet die Kette. Nach vollständiger Annahme folgt der reguläre Bonuszug.
- Die Mischform hat höchstens drei Vorschläge und vier Zielzeilen. Die eigenständige Test66-Kopie behält ihre eigene Grenze. Nach einer Kopierposition gibt es innerhalb derselben Runde keinen weiteren MTP-Aufruf. Die nächste Runde nutzt die bestehende Nachführung über den Zielbatch.
- Die Anfrage benötigt den für das Test66-Wörterbuch zugelassenen Nano-Splitpfad und einen einzelnen Slot. Fester Seed, feste Breite über `Q4R_NANO60_WIDTH`, Replay, Medienwechsel mit ungültigem Textanker, Rücknahme mit Wiederholung und Kontextverschiebung sperren oder unterbrechen die Mischform. Steuerzeichen und Medien trennen Textsegmente. Ein früheres abgeschlossenes Textsegment bleibt als Suchquelle erhalten.
- Der Aufruf `common_speculative_draft67` verbindet beide DLLs nur für die Dauer eines Drafts. Eine lokale Aufräumroutine entfernt die Rückruffunktion auch beim Verlassen über eine Ausnahme. Der bisherige Einstiegspunkt und die öffentlichen Samplerstrukturen bleiben gleich. Die beiden Test67-DLLs gehören zusammen.

## Schalter und Vergleiche

| Einstellung | Wirkung |
|---|---|
| `Q4R_MIX67=0` | Alle neuen Mischvorschläge und ihre Zusatzmessung aus. Reine Test66-Kopien bleiben möglich. |
| `Q4R_MIX67_SHADOW=1` | Treffer nach MTP nur beobachten. Die direkte Test66-Kopie bleibt unverändert. `Q4R_SHADOW32=1` beobachtet auch direkte Kopien. |
| `Q4R_MIX67_AFTER=1` oder `2` | Nur bei genau dieser Präfixlänge suchen. Ohne Wert beide Längen prüfen. Ein anderer expliziter Wert sperrt die Mischform. |
| `Q4R_RECYCLE67=0` | Mischform allein gegen die Suchhistorie testen. Standardmäßig sind bestätigte Fortsetzungen aus dem zusätzlichen Speicher zugelassen. |
| `Q4R_REJECTED67=1` | Zusätzlich wiederholt verworfene MTP-Kandidaten für eine erneute Zielprüfung zulassen. Erfordert den Zusatzspeicher. |
| `Q4R_LAYOUT67=0` | Beobachtung wiederkehrender Formatmuster im Trace abschalten. |
| `Q4R_COST67=1` | Lokalen Kostenvergleich bei zugelassener Breitenadaption aktivieren. Im Standard aus. |

Auch `Q4R_TEST67=0` oder `Q4R_NANO_MIX63=0` sperrt die neue Kette. Kein Schalter hebt die vorhandenen Grenzen für den Einzelauftrag auf.

## Welche Teile des Backlogs hier abgedeckt sind

**R1.** Pro Anfrage speichern 4.096 Plätze je einen exakten Schlüssel aus acht IDs und vier Fortsetzungen. Die Zähler für bestätigte und abgelehnte Vorschläge sind getrennt. Es werden weder Logits noch alte Wahrscheinlichkeiten gespeichert. Ein Kandidat muss mindestens zweimal und mehr als doppelt so oft wie der zweitstärkste vorkommen. Eine längere exakte Übereinstimmung im Wörterbuch gewinnt. Nur die erste tatsächlich verworfene MTP-Position hat einen bestätigten linken Kontext. Spätere, ungeprüfte Vorschläge werden verworfen. Ein Segmentwechsel entwertet die Ablehnungen. Die opt-in Variante nutzt keine weiteren Top-IDs aus den Ziellogits.

**R3.** Der Trace zählt Wiederholungen und Zyklen mit Perioden von eins bis acht in einem eng begrenzten Satz von ASCII-Formatzeichen. Vor einer Vorhersage müssen drei identische Perioden bestätigt sein. Geprüft wird das tatsächlich folgende Token. Daraus entstehen keine aktiven Vorschläge. Zahlenschritte, semantische Tool-Werte und breitere Zielprüfungen bleiben offen.

**L2 und R5.** Der optionale Vergleich verwendet die Zeit vom Beginn der direkten Suche bis zur Annahme und die Anzahl `1 + akzeptierte Vorschläge`. Je Anfrage gelten getrennte Kontextbereiche unter 16.384, unter 65.536, unter 131.072 und ab 131.072 Tokens. Der Regler darf eine direkte Kopie ablehnen, eine Mischform verkürzen oder normales MTP fortsetzen. Er erhöht keine bestehende Grenze. Mindestens sechs MTP-Messungen und vier Messungen einer Mischform sind nötig. Eine direkte Kopie wird erst nach sechs Messungen und bei mehr als zehn Prozent Vorsprung einer zulässigen MTP-Alternative übergangen. Jede 32. vergleichbare Entscheidung lässt erneut einen Versuch zu. Fehlende Messungen belassen die normale Vorschlagsentscheidung. Das ist eine lokale Teilentscheidung. Ein globaler Vergleich mit AR, Bäumen, weiteren Draftmodellen und Wechselkosten steht aus.

## Auswertung

Für einen kompletten Einzelprozess mit `Q4R_TRACE63=1` und mindestens einer zugelassenen Mischanfrage lokal ausführen.

```sh
python verification/test67/field67_mix.py LOG
```

Der Auswerter prüft zuerst alle Test66-Summen. In deren Feldern enthält Quelle 1 jede von MTP begonnene Runde, einschließlich der Mischform. Nur `mix67.shapes` trennt reines MTP, reine Kopie, Zielrunden und die jeweiligen Mischquellen voneinander. Die beiden Darstellungen beschreiben dieselben Runden und dürfen nicht addiert werden.

| Zähler | Bedeutung |
|---|---|
| `probes1/2`, `hits1/2` | Suchversuche und Treffer nach einem oder zwei MTP-Tokens vor der Kostenentscheidung |
| `mixed`, `prefix`, `prefix_kept` | Mischrunden, gezogene MTP-Tokens, davon bestätigt |
| `reached`, `tail`, `kept` | Runden mit vollständig akzeptiertem Präfix, angebotene und tatsächlich akzeptierte Kopiertokens |
| `recycled`, `rejected_offers` | Mischrunden mit einer Fortsetzung aus bestätigten bzw. verworfenen Kandidaten |
| `declines`, `shortened`, `direct_declines` | Entscheidungen des optionalen Kostenvergleichs |

Ein hoher Wert für `hits1` bei geringem `reached` bedeutet, dass bereits das MTP-Präfix oft scheiterte. Ein hohes `reached` bei wenig `kept` weist auf ungeeignete Fortsetzungen hin. Der Prüfzeitraum ist keine Messung der gesamten Antwortzeit. Für einen fairen Vergleich dieselben Text- und Bildaufgaben mit kaltem und warmem Verlauf verwenden. Erst die reine Kopie mit MTP, dann die Mischform ohne Zusatzspeicher, anschließend bestätigte und zuletzt verworfene Kandidaten vergleichen. Den Kostenregler separat prüfen.

## Nachweise und Grenzen

```sh
python verification/test67/test_mix67.py
python verification/test67/test_mix67.py --sanitize --engine STAGED_SOURCE
python verification/test67/test_mix67_bindings.py --engine STAGED_SOURCE
python verification/test67/test_field67_mix.py
```

Der CPU-Vertrag prüft 24.000 Suchen gegen eine vollständige Referenzsuche auf kurzen Sequenzen, 5.800 erzwungene Treffer, Ringüberlauf, Segmentgrenzen, Kollisionen, Ablehnungspositionen und Kostenentscheidungen. Mit der festgelegten `common/sampling.cpp` vergleicht er in 16.384 Zufallsfolgen die tatsächliche Auswahl und den RNG-Zustand gegen direkte Zielziehungen an den Kopierpositionen. Die separate Windows-Probe verwendet synthetische Gewichte und eine eigene, ausschließlich im Test gebaute CPU-Variante. Sie prüft Test66 mit deaktivierter Mischform, danach aktive und beobachtete Präfixlängen eins und zwei sowie feste Seeds. Diese Tests ersetzen weder einen GPU-Vergleich des vollständigen Modellzustands nach Rücknahme noch den Lauf mit echtem Verlauf und Werkzeugaufrufen.

Der zusätzliche Bindungstest benötigt den Stand direkt vor der Test67-Transformation mit der bereits korrigierten Test66-MTP-Quelle. Er kompiliert die tatsächlich injizierten Rückrufblöcke und den festgelegten `common_sampler_spec_draw_q` in einem kleinen Testtreiber. Er prüft zwölf binäre Präfixfälle, 15 Sperr- und Beobachtungsfälle sowie das Aufräumen bei einer Ausnahme. Die Gewichte und der neuronale Vorwärtslauf sind hier ausgeklammert.

Der Bindungstest prüft zusätzlich 30 Fälle mit 1, 2, 3, 62 oder INT_MAX als roher Aufrufergrenze. Das effektive MTP-Limit ist das Minimum aus dieser Grenze und der initialisierten Modellbreite. Eine große verbleibende Antwort darf die Suche nicht ausschalten.

`python3 verification/test67/costs67.py LOG` validiert zunächst dieselben Summen wie der Mischbericht. Der Auswerter gruppiert Zeit und Folgetokens nach Quelle, Kontextband und Form, vom frühesten Phasenbeginn einer Runde bis zum frühesten Beginn der nächsten Runde derselben Anfrage. Die letzte Runde bleibt ohne Folgemarke ausgenommen. Der Abstand enthält auch den Einstieg in die nächste Entscheidung. Für mindestens zwölf Beobachtungen wird der relative Schätzfehler der ersten zwei Drittel gegenüber dem letzten Drittel ausgewiesen. Wechsel sind beobachtete Übergänge. Unterschiede zwischen Gruppen beweisen keinen Vorteil einer hypothetischen anderen Entscheidung.

Der zusätzliche [R3-Zähler](ordinal67.py) prüft Ordnungszahlen ausschließlich offline in ausdrücklich als nummerierte Assistentenliste markierten Textabschnitten. Nach drei aufeinanderfolgenden Werten zählt er, ob der nächste Dezimalwert mit gleichem Trennzeichen auch in kanonischen Token-IDs übereinstimmt. Unbekannte Abschnitte, Zahlen im Listentext, Werkzeugfelder, Medienwechsel, führende Nullen und mehrdeutige Grenzen liefern keine Kandidaten. Der Test umfasst unter anderem 9 → 10. Die Live-Inferenz verwendet diese Vorhersagen nicht. Die Zuordnung echter Segmente und der Abgleich mit dem Modell-Tokenizer stehen aus.
