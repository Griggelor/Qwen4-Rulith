# Test72 · Kopierlänge bei kurzen Treffern

[Einbau](copy72.py) · [Regler](copy72.inc) · [CPU-Prüfung](copy72_test.py) · [Test71-Korrekturen](../test71/copy71.md) · [Roadmap](../../docs/ROADMAP.md)

## Auswahl

`Q4R_TEST72=1` und `Q4R_COPY72=1` schalten die zusätzliche Auswahl nur bei zugelassener Test71-Rückmeldung ein. Diese setzt unter anderem `Q4R_COPY71=1`, `Q4R_YIELD70=1`, den erlaubten adaptiven Einzelplatzbetrieb mit automatischem Seed sowie die bisherigen Modell-, Sampling- und Medienprüfungen voraus. Shadow, feste Breiten, die alte Kostenvorgabe und Replay bleiben ausgeschlossen. Für die Vergleichsmessung nur `Q4R_COPY72=0` setzen und die übrigen Einstellungen beibehalten.

Der Versuch betrifft ausschließlich direkte Treffer mit vier bis sieben übereinstimmenden Tokens, für die das unveränderte Wörterbuch fünf sichere Vorschläge liefert. Verfügbare Quelle, Rücknahme, Restbudget und Kapazität begrenzen schon die ursprüngliche Suche. Jede Kürzung verwendet einen Anfang desselben Vorschlags. Treffer ab acht, Fortsetzungsfenster, Teilangebote, Konsens und gemischte Ketten behalten ihre bisherigen Regeln. Der bestehende Verifizierer ist weiterhin allein für Annahmen zuständig. Gibt Test71 das Angebot zugunsten einer zulässigen MTP-Breite auf, bleibt diese Entscheidung verbindlich.

Für jede Anfrage beginnen vier Kontextbänder bei null Beobachtungen. Die Grenzen liegen bei 16.384, 65.536 und 131.072 Positionen. Je Breite zählt eine Prüfung erst bei passender Route, tatsächlicher Angebotslänge, übereinstimmendem akzeptiertem Präfix und gültigem Zeitintervall von mehr als null und weniger als zwei Sekunden. Der Messbereich beginnt vor der Suche und endet nach der spekulativen Annahme wie bei Test70. Ausgabeversand und nachgelagerte Verarbeitung liegen außerhalb. Die Wahl verwendet keine zusätzlichen Zeitabfragen.

Je Breite ist die erwartete Schrittzahl gleich eins plus der Summe der beobachteten Präfixwahrscheinlichkeiten. Bei n Prüfungen und pⱼ bis einschließlich Position j bestätigten Präfixen sind die Mikrosekunden je Schritt daher `us / (n + Σ pⱼ)`. Keine kurze Prüfung liefert negative Beispiele für spätere Positionen. Ein Schritt entspricht hier einem verifizierten Token einschließlich Zielziehung. Die Zahl versandter Tokens muss getrennt geprüft werden.

- Bis zu sechs gültigen Fünfermessungen gilt Test71. Danach erhält bei jeder dritten geeigneten Entscheidung die schlechter belegte Breite zwei oder drei eine Probe, bei Gleichstand drei. Höchstens zwölf solcher Versuche pro Band. Bis zu je vier gültigen Zweier- und Dreiermessungen gilt außerhalb dieser Proben weiter Test71.
- Danach wechselt der Regler nur bei mehr als fünf Prozent geringerem Aufwand gegenüber der bevorzugten Breite. Jede 16. Entscheidung dieses Abschnitts prüft zyklisch fünf, drei und zwei. Diese Schwellen sind Versuchseinstellungen. Selektionsverzerrung, schwankende Last und wenige Stichproben können Fehlentscheidungen verursachen.

## Zähler

`Q4R_COPY72` meldet die Zulassung, relevante Angebote (`weak`), Vergleichsproben (`probes`), Änderungen gegenüber der jeweils mitgeführten Test71-Entscheidung (`changed`) und den Verzicht auf direkte Kopie (`declined`). Dessen tatsächlich zugeordnete MTP- und Mischrunden stehen in `mtp` und `mixed`. `invalid` enthält alle nicht verwertbaren oder offenen Entscheidungen. Pro Anfrage gilt

`weak = Σ Q4R_COPY72_ARM.rounds + mtp + mixed + invalid`.

`Q4R_COPY72_ARM` meldet je Band und Breite Prüfungen, bestätigte Vorschläge, gesamte Mikrosekunden und die **Anzahlen** p1 bis p5. Diese Prüfungen sind eine Teilmenge von `Q4R_ROUND68 route=short`. Sie dürfen nicht ein zweites Mal zur Antwort addiert werden. Die Vergleichsregel läuft auf der tatsächlich beobachteten Folge. Eine unabhängige Test71-Latenz erfordert einen separaten Kontrolllauf.

Für die Diagnose speichert eine eigene Tabelle mit 64 Plätzen pro Anfrage die acht vorausgehenden IDs und die abgewiesene ID erst nach bestätigter Test71-Korrektur (`stored`). Sie enthält keine Ersatz-ID. Die Diagnose zählt je rohem starken Angebot höchstens den ersten exakten Konflikt, vor 96 bestätigten Textpositionen (`before`), ab 96 (`late`) oder nach einer Barriere (`across`, vorrangig). Dies misst wiederkehrende Kandidaten auch nach Gegenbelegen, unabhängig von der aktuellen Korrekturberechtigung. Verdrängung bei Kollision ist möglich. Der Auswahlpfad liest diese Tabelle nie. Die wirksamen Test71-Korrekturen verfallen unverändert. Kein Token oder Text landet im Bericht.

## Lokale Nachweise

`python -B verification/test72/copy72_test.py` prüft das C++17-Modul mit UBSan. Ein zusätzlicher Pfad zur erzeugten Datei `server-context.cpp` aus Test71 oder Test72 prüft auch den echten Index und entnommene Serverfragmente mit synthetischem Slot, Vorschlägen und Messzeiten.

Lokal bestanden beide Aufrufe auf Linux mit dem Test71-Server als Ausgangspunkt. Die Kostenreihen mit jeweils 100 Prüfungen bevorzugten wie vorgegeben zwei, drei bzw. fünf Tokens. Vier Prozent Vorteil lösten keinen dauerhaften Wechsel aus. Bei 60 synthetischen vollständigen Verifikationen stimmten Breite und Zuordnung. Falsche Quelle und falsches Präfix wurden verworfen. Zwei erzwungene Rückfälle ergaben eine reine und eine gemischte MTP-Runde ohne Kopiermessung. Die Gegenproben mit standardmäßig aktivem Kopierschalter und entfernter Präfixprüfung scheiterten jeweils wie erwartet. Die Tests aus Test70 und Test71 bestanden am ergänzten Index einschließlich Ringumlauf und 100 Kombinationen von Trefferlänge, Fehlerposition und Restbudget.

Offen bleiben komplette Serveranfragen auf dem Zielgerät, insbesondere kurze Quellfenster, Textänderungen, Werkzeugverlauf, Abbruch, Neuaufnahme und echte Kosten. Bei gleichen Aufgaben Wörterbuch aus, Test71 und Test72 abwechseln. Zeit bis zur korrekten Antwort, Runden je Quelle, Schrittzahl, Stichprobengröße und Streuung gemeinsam auswerten. Aus den synthetischen Messzeiten folgt keine Leistungsfreigabe.
