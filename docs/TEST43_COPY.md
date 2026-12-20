# Test43 · Eigene Breite für exakte Textkopien

Die [Test42-Messungen](TEST42_RESULTS.md) zeigten für alle drei Familien eine Wörterbuchgrenze von drei. Im [Test42-Verfahren](TEST42_COPY.md) bestimmte schon ein einziger Wert von drei für Modell, Initialisierung, Laufzeit oder Slottabelle diese Grenze. Test43 verwendet positive Werte dieser vier Einstellungen als Freigabe für die exakte Suche. Die gewählte Tiefe des Modellvorschlags bleibt davon unabhängig. Null bleibt eine Sperre.

| Ziel und Verfahren | Maximale exakte Kopie | Zeilen im Ziel einschließlich Anker |
| --- | ---: | ---: |
| Flash Next mit passendem MTP und zugelassenem Sampling | 7 | 8 |
| Muse Glimmer 1.5 mit passendem DFlash-2, Greedy oder zugelassenes Sampling | 7 | 8 |
| Nano mit eingebettetem MTP und zugelassenem Sampling | 5 | 6 |

Auch bei Modell-, Laufzeit- und Tabellenwert drei darf ein belegter Texttreffer bis zu diesen Grenzen reichen. Die erste Probe nach 24 identischen Token erreicht höchstens sechs. Sieben erfordern eine erneut passende, vollständig bestätigte Fortsetzung. Kurze Treffer, Lexikon und Phrasen behalten die [bisherige Auswahl](TEST42_COPY.md). Fehlt ein passender Text, gelten die bisherigen MTP- und DFlash-Limits. Für die Kopie wird kein Modellschritt des Hilfsmodells auf eine höhere Tiefe gesetzt.

## Reservierung und Rücknahme

Beim Erstellen des Zielkontexts erkennt die Engine die drei Modellgeometrien und reserviert bei einem Slot die erforderlichen Ausgaben vor der Graphplanung. Flash Next und Nano erweitern auch ihr vorhandenes Fenster für rekurrente Zustände. Für Nano gelten weiterhin die Freigaben für GDP und die Grenze fünf. Die Einstellung wirkt daher schon beim Laden und kann den Speicherbedarf erhöhen, selbst wenn eine spätere Anfrage keine Kopien verwenden kann. Der Kontext des Hilfsmodells behält seine eigenen Ausgabelimits. Bei der Übernahme der Zielzeilen verarbeitet er Merkmale ohne zusätzliche Logitausgabe.

Der Server prüft pro Suche die realen Ausgabeplätze des Ziels, Batch, physischen Batch, Platz im Kontext und Rücksetzbarkeit beider Kontexte. Die ganze Prüfung einschließlich Anker muss in einen physischen Batch passen. Der bestehende Kontextpuffer und der Platz für den regulären Zielzug bleiben frei. Die KV-Poolprüfung berücksichtigt auch die mögliche Kopie. Bei begrenzt rücksetzbarem Zustand gilt das tatsächlich reservierte Fenster. Bei reinem Voll-Restore gilt weiterhin höchstens drei. Der Mechanismus für lokale Aufmerksamkeit und die Kontextlänge bleiben unverändert.

Nur freigegebene Einzelanfragen mit Standard-Seed gelangen auf den neuen Pfad. Flash behält Bildplatzhalter als feste Grenzen. Muse und Nano erfordern Text ohne Projektor. Die Übergabe erfolgt wie bisher bei MTP mit einer leeren Verteilung pro Token, bei DFlash-2 ohne Vorschlagsverteilungen. Das Ziel prüft bis zur ersten Abweichung. Ein vollständiger Treffer darf erst nach erneutem Abgleich einschließlich des zusätzlichen Zielzugs fortgesetzt werden. Restore verwirft den Index, Replay startet keine neue Suche. Kopien trainieren keinen Modellregler und bleiben während der Modellpause verfügbar.

## Schalter und Nachweis

| Einstellung | Wirkung |
| --- | --- |
| `Q4R_COPY43=1` oder nicht gesetzt | Eigene Grenze bei erfüllten Voraussetzungen |
| `Q4R_COPY43=0` oder ungültig | Gekoppelte Obergrenze wie Test42 |
| `Q4R_COPY43_MAX=1…7` | Zusätzliche Grenze für exakte Treffer. Ein ungültiger Wert deaktiviert die Entkopplung. |
| `Q4R_COPY42_MAX=1…7` | Frühere Grenze bleibt als weiteres Minimum wirksam |
| `Q4R_COPY42=0` | Entfernt die Test42-Erweiterung und die Entkopplung |
| `Q4R_LOOKUP32=0` | Unterbindet Wörterbuchvorschläge |
| `Q4R_SHADOW32=1` | Nur suchen und bewerten |

Für einen Vergleich die Schalter vor dem Start setzen. `Q4R_COPY43 stage=reserve` protokolliert die angefragte Modelltiefe sowie Ausgabeplätze und Rollback-Fenster des Zielkontexts. `stage=limit` meldet die erste positive und jede höhere Suchgrenze einer Anfrage. Erst `Q4R_COPY42 wide`, `wide_draft`, `wide_keep` und die Zeilen `Q4R_ROUND36 source=lookup` belegen tatsächlich verifizierte Breiten und deren Ertrag. Bei unveränderter Modellkonfiguration sollten Wiederholungen und freie Antworten getrennt mit und ohne Entkopplung verglichen werden. Dabei auch Speicherbedarf, Laufzeit der gesamten Antwort und erste Abweichung je Position erfassen.

## Prüfstand

[Staging](../research/test43/copy43.py) · [Grenzen](../research/test43/copy43.h) · [Hostprüfung](../verification/test43/copy43.py)

Auf der kombinierten Test43-Stage bestand die lokale Prüfung mit G++ und UBSan. Sie kompiliert die extrahierte Reservierung, Anfragelogik und beide Übergaben mit synthetischen Modellen. Die übernommenen Samplerprüfungen umfassen 17.920 Vergleiche, Rücksetzgrenzen und sieben Grammatikfälle. Der Test verwendet kontrollierte Verteilungen und simulierte Kontexte. Reale KV-Zustände, numerische Parität, Speicherbedarf und Geschwindigkeit auf der Radeon sind damit offen.

```sh
python verification/test43/copy43.py "$STAGE" g++ -fsanitize=undefined -fno-sanitize-recover=all
```
