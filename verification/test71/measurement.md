# Auswertung von Test71

[Auswerter für einen Prozess](field71.py) · [Prüfung der synthetischen Antworten](field_fixture.py) · [Ergebnisse](synthetic.json) · [Vergleich von Messpaaren](series71.py) · [Gesamtplan](../../docs/ROADMAP.md)

Für einen ersten Feldversuch wird ein vollständiges Fast-Log aus einem Prozess benötigt. Der Auswerter läuft bei der Analyse. Zum Betrieb in Studio ist kein Skript nötig. Die Werkzeuge geben ausschließlich ausgewählte Zähler, zulässige Kategorien und berechnete Werte aus. Rohlogs können trotzdem sensible Inhalte enthalten und bleiben privat.

## Welcher Teil einer Runde Zeit kostet

`Q4R_TRACK71` schlüsselt die bereits mit `Q4R_ROUND68` vermessene Zeit nach Anfrage, Quelle und tatsächlicher Breite auf. Die Quellen `mtp`, `short`, `long`, `mixed` und `consensus` bleiben getrennt. Es kommen keine zusätzlichen Gerätesynchronisationen hinzu.

| Feld | Messgrenzen |
|---|---|
| `pre_us` | Beginn der Angebotswahl nach dem Start des Beobachters bis zum Eintritt in den Zielaufruf. Enthält je nach Quelle Wörterbuch, Draft und Aufbau der Zeilen. |
| `target_us` | Zielaufruf einschließlich der vorhandenen Synchronisation für die Ausgabe. Die Messung kann Wartezeit für bereits in der Queue liegende Arbeit enthalten. |
| `post_us` | Ende dieser Synchronisation bis zur Übernahme der Entscheidung durch den spekulativen Zustand. Enthält Prüfungen, Nachführung und Sampling. Die nachfolgende Ausgabe an den Client ist separat. |
| `mapped` | Vollständig zugeordnete Einzelaufrufe mit passender Zeilenzahl und monotonen Zeitstempeln. Aufgeteilte Ansichten und Wiederholungen derselben Rechnung sind ausgeschlossen. |
| `n0` bis `n5` | Anzahl Runden mit genau dieser bestätigten Präfixlänge. Die Summe ist die Rundenzahl, die gewichtete Summe die Zahl bestätigter Vorschläge. |

Nur bei vollständiger Zuordnung müssen die drei Zeiten zusammen die ganze gemessene Rundendauer ergeben. Bei Teilmengen fehlt der Gesamtanteil der Zielrechnung im Bericht. Eine Runde bestätigt zusätzlich zum angenommenen Präfix eine Korrektur oder ein Bonustoken. Daher verwendet die Kostenrechnung `rounds + kept`. Für den echten Durchsatz zählt weiter `gen − 1` je Antwort. Stopps, einzelne Ziehungen und Arbeit außerhalb der Prüfung können die Werte auseinanderlaufen lassen. Der Zeitanteil einer Runde ist kein Anteil an der gesamten Serverlaufzeit.

## Entwurf und Wörterbuch

`Q4R_DIST71` ergänzt die kumulativen Zähler `Q4R_DIST70` je Besitzer und Rechenweg. Der Auswerter verwendet die jüngste passende Momentaufnahme. Eine Ausgabe erfolgt zusätzlich, wenn der Server seine normale Statistik druckt. Ein abgebrochener Prozess kann weiterhin die letzten Ereignisse verlieren.

- `fetch_us` umfasst den Abruf von Logits und Metadaten bis zur Auswahl des Samplers. Die Zeit kann vorherige Gerätearbeit enthalten.
- `select_us` umfasst die Prüfung der Kette, die Kandidatenvorbereitung und die Werteprüfung. Nur bei `Q4R_RANK71` ist der neue SIMD-Weg für mindestens eine dichte Zeile belegt.
- `sample_us` reicht bis zur vorbereiteten Kandidatenliste und kann den unmittelbaren Hidden-Abruf enthalten. Die abschließende probabilistische Ziehung und die Verifikation liegen außerhalb dieses Intervalls.
- `late_us` umfasst die nachgeholten Hidden-Abrufe fortgesetzter optimierter Entwürfe. Der Zähler `continued` aus der Partnerzeile nennt deren Anzahl.

Diese Hostzeiten liegen innerhalb anderer Intervalle. Die Kandidatenzahl misst weder die Größe eines Gerätetransfers noch die Geschwindigkeit des vollständigen Ausgangsprodukts. `Q4R_COPY71` weist [Korrekturen und alternative Fortsetzungen](copy71.md) aus. Für den tatsächlichen Ertrag bleiben die bestätigten direkten und gemischten Vorschläge maßgeblich. Eine Umleitung zählt noch nicht als Treffer.

## Beobachter

Die zusätzliche Lernprobe verbindet den Zustand der Zielzeile 0 mit dem Embedding des ersten bestätigten Vorschlags und den echten Scores der Zielzeile 1. Vorher müssen die Positionen, die Reihenfolge der vollständigen Batchansicht und das akzeptierte Präfix stimmen. Die Prognose für die aktuelle Entscheidung ist bereits ausgewertet. Das Training beeinflusst keine Auswahl. Pro Runde kommt höchstens ein solches Paar hinzu. Bei nur einem Kandidaten gibt es keine Auswahl zu lernen. Der Beobachter markiert diesen Fall mit `single=1`. Das bisherige Budget von 48 Runden und 35 ms bleibt eine Startbedingung. Bereits laufende Arbeit kann die Zeitgrenze überschreiten.

Die [Windows-Probe](synthetic.json) verarbeitete 875 zusätzliche Übergänge und übersprang fünf Anfragen mit nur einer möglichen ID. In den zwölf vergleichbaren Prozessen stieg die Zahl bewertbarer Vorhersagen von 436 auf 610. Die Zahl der allein vom Beobachter erzielten Treffer blieb bei null. Diese kontrollierte Reihe ist kein Nachweis für aktives JIT-Drafting.

## Werkzeuge für die spätere Messung

- `python verification/test71/field71.py LOG` wertet einen vollständigen Prozess aus. Alte Logs ohne Test71-Kennung bleiben `INCOMPLETE`. Widersprüchliche Zähler, numerische Fehler und ungültige Zuordnungen liefern keine gültige Zeitwertung. Unbeobachtete Pfade bleiben als Hinweis sichtbar. Für Check gilt `exclude_check`.
- `python verification/test71/series71.py A1 B1 B2 A2 A3 B3` prüft optional zeitlich geordnete Paare aus Base und Fast desselben Builds für den ersten Neun-Bilder-Prompt. Die Reihenfolge jedes Paares wechselt. Der Vergleich prüft den vollständigen Positionsverlauf, einschließlich Cache, Textgrenzen, Bildpositionen und Bildgrößen. Wiederholte identische Logdateien, ungültige Einstellungen und abgebrochene Prozesse werden abgewiesen. Negative Zeitdifferenzen bedeuten weniger Zeit für Fast.
- Die Serie zeigt Median, Spanne und Abweichung jedes Paares. Unter drei Paaren oder bei überlappenden Spannen der Prefill-Zeit bleiben mehr Messungen nötig. Passende Größen beweisen keine gleichen Eingabeinhalte. Der Profilvergleich isoliert keinen einzelnen Kernel. Bildqualität, Werkzeugwirkung, TTFT und Leistungsaufnahme müssen gesondert beurteilt werden.
