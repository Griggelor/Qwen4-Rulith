# Test46 bis Test49 · Entwicklung für Flash Next, Muse und Nano

**Entwicklungsstand vor dem Echtsystemtest.** Die vier Quellstufen bauen auf dem archivierten [Test45](TEST45.md) auf. Test48 und Test49 sind getrennte Windows-Pakete. [Test50](TEST50.md) und [Test51](TEST51.md) umfassen zusätzliche Prüfungen. [Prüfstand](STATUS.md) · [Roadmap](ROADMAP.md) · [Vergleichsanforderungen](REGRESSION45.md)

| Stufe | Änderung | Grenzen |
| --- | --- | --- |
| [Test46](../research/test46/engine.patch) | Gekoppelte und kurze Wörterbuchsuche bei aktiver Echtzeitsteuerung, TLAR-Beobachtung bei Fehlschlägen, einzeln zuschaltbare frühere Regler und [Nano-Zeitwerte](NANO46.md) | Bestehende Zulassung für Sampler und Modelle bleibt erhalten. |
| [Test47](DEPTH47.md) | Längere exakte Kopien bei Greedy-MTP und einzelnem Flash-DFlash2 mit eigenem Prüfbudget | Nur mit ausdrücklicher Freigabe. Flash Dual bleibt bei drei. |
| Test48 | [Residenter Präfixindex](PREFIX48.md), [Gather für DFlash](GATHER48.md) und [verzweigte Referenzprüfung](BRANCH48.md) | Einzelversuche. Die Referenzprüfung läuft außerhalb der ausgelieferten Engine. |

Die Schalter gelten pro Serverprozess. Ein frischer Prozess ohne zusätzliche Versuche liefert die Vergleichskonfiguration. Die früheren Quellstände und Pakete bleiben eigenständig verfügbar.

## Test49 · getrennte Versuche

- `Q4R_MATCH49=1` nutzt für exakte Treffer im Einzelbetrieb die bestehende Auswahl nach Trefferklasse und verifizierter Ausbeute. Die Echtzeitsteuerung liefert die Vergleichsrate. Ein abgelehnter Treffer gilt nicht als Fehlschlag für TLAR. Nur eine Entscheidung bestimmt die Kopiertiefe. `Q4R_MATCH49` meldet Entscheidungen, Ablehnungen und bestätigte Prüfungen.
- [Nano-Q8_0](Q849.md) liest ausgewählte Zeilen. [Nano-Masken](MASK49.md) übertragen Positionen für die vorhandene GPU-Expansion. Beide Versuche sind standardmäßig aus.
- Bei der kurzen Suche wird die Entfernung wieder aus der tatsächlichen Fundstelle bestimmt.

## Schalter und Diagnose

| Einstellung | Wirksamkeit bei geeigneten Anfragen |
| --- | --- |
| `Q4R_REALTIME45=0` | Vorherige Einzelsteuerung. Die Flash-Dualsteuerung besitzt weiter einen eigenen Ablauf. |
| `Q4R_COMPAT45=1` | Vergleich der Test45-Auswahl im neuen Bau. Die zusätzlichen Verfahren sind gesperrt. Für einen unveränderten Binärvergleich bleibt das echte Test45-Paket maßgeblich. |
| `Q4R_COPY43=0` oder ungültiges `Q4R_COPY43_MAX` | Modus 2. Die Suche bleibt an die Modellgrenze gekoppelt. |
| `Q4R_COPY42=0` | Modus 1. Kurzer exakter Suffixpfad mit höchstens drei Vorschlägen. |
| `Q4R_LOOKUP32=0`, `Q4R_TEST32=0` oder gesperrte Modellfamilie | Modus 0. Die Einzelsteuerung gibt keine Wörterbuchvorschläge aus. |
| Beide Kopierstufen freigegeben | Modus 3. Die kleinere gültige Obergrenze gilt. Die tatsächlich nutzbare Breite hängt zusätzlich von Plätzen, Kontext und Rücknahme ab. |
| `Q4R_PAUSE43=1` | Bei zugelassenem Sampling für Nano-MTP oder Muse-DFlash2 nach höchstens zwei Ersttreffern in acht Modellrunden 16 Gelegenheiten ohne Kopie auslassen. Eine Kopie verbraucht keine Pause. Danach folgt eine Probe. |
| `Q4R_MUSE39_ADAPT=1` | Die Muse-Tiefenwahl gibt die Modellbreite vor. `Q4R_DRAFT42=0` wählt dabei die ältere Variante. Eine explizite Sperre von Muse39 geht vor. |
| `Q4R_ADAPT30=1` und `Q4R_EXPERIMENTAL_MTP_PRESENCE=1` | Positionsabhängige Anpassung nur bei zugelassenem Flash- oder Nano-MTP, passendem Sampler und vollständiger 64er-Historie. Eine explizite Skalierung bleibt vorrangig. Kopien trainieren den Fit nicht. |
| `Q4R_NANO46=1` | [Zeitwerte aus einer passenden vorherigen Anfrage](NANO46.md). |
| `Q4R_DEPTH47=1` | [Kopierbreite im Einzelbetrieb](DEPTH47.md). Flash Dual bleibt separat begrenzt. |

`Q4R_CONTROL46` meldet die Zulassung. `Q4R_SEARCH46` trennt übersprungene Suchen, Fehlschläge und Quelltreffer. `Q4R_ROUTE45` liefert die abgeschlossenen Runden mit angeforderter Breite, tatsächlich angebotenen und angenommenen Tokens. Die Quellen 0 bis 8 sind direkte Zielausgabe, MTP, DFlash2, exakte Kopie, Lexikon, Phrase, Skipgramm, Zähler und Suffix-Konsens. `Q4R_DISTANCE45` zählt geprüfte exakte Kopien. Die vier TLAR-Varianten bleiben Beobachter. Treffer, die lediglich aus Kostengründen oder im Shadow-Modus verworfen werden, lösen keine zusätzliche TLAR-Prüfung aus. Die alten Rundenzähler werden bei aktiver Echtzeitsteuerung nicht zusätzlich summiert.

**Vergleichsregeln.** Für denselben Fall getrennte Prozesse mit alter Einzelsteuerung, archiviertem Test45 und neuem Kandidaten verwenden. Jeweils nur einen Zusatzschalter variieren. Der [numerische Abgleich](../verification/analysis49/README.md) prüft die Rundenstatistiken gegen den jeweiligen Anfrageabschluss. Ein fest eingestellter Sampling-Seed, inkompatible Sampler, mehr als ein Slot, Medien, zu hohe Mindestbreite und Nullbudgets behalten ihre Schutzgrenzen. Die [Abnahmeliste](REGRESSION45.md) bleibt für Kombinationen ohne Modellnachweis offen.
