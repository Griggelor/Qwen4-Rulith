# Test46 bis Test48 · Entwicklung für Flash Next, Muse und Nano

**Entwicklungsstand vor dem Echtsystemtest.** Die drei Quellstufen bauen auf dem archivierten [Test45](TEST45.md) auf. Ein gemeinsames Windows-Paket wird aus der letzten Stufe gebaut. [Prüfstand](STATUS.md) · [Roadmap](ROADMAP.md) · [Vergleichsanforderungen](REGRESSION45.md)

| Stufe | Änderung | Grenzen |
| --- | --- | --- |
| [Test46](../research/test46/engine.patch) | Gekoppelte und kurze Wörterbuchsuche bei aktiver Echtzeitsteuerung, Stichproben bei Fehlschlägen für TLAR, einzeln zuschaltbare frühere Regler und [Nano-Zeitwerte](NANO46.md) | Bestehende Zulassung für Sampler und Modelle bleibt erhalten. |
| [Test47](DEPTH47.md) | Längere exakte Kopien bei Greedy-MTP und einzelnem Flash-DFlash2 mit eigenem Prüfbudget | Nur mit ausdrücklicher Freigabe. Flash Dual bleibt bei drei. |
| Test48 | [Residenter Präfixindex](PREFIX48.md), [Gather für DFlash](GATHER48.md) und [verzweigte Referenzprüfung](BRANCH48.md) | Einzelversuche. Die Referenzprüfung läuft außerhalb der ausgelieferten Engine. |

Die Schalter gelten pro Serverprozess. Ein frischer Prozess ohne zusätzliche Versuche liefert die Vergleichskonfiguration. Die früheren Quellstände und Pakete bleiben eigenständig verfügbar.

## Test49 · getrennte Versuche

- `Q4R_MATCH49=1` nutzt für exakte Treffer im Einzelbetrieb die bestehende Auswahl nach Trefferklasse und verifizierter Ausbeute. Die Echtzeitsteuerung liefert die Vergleichsrate. Ein abgelehnter Treffer gilt nicht als Fehlschlag für TLAR. Nur eine Entscheidung bestimmt die Kopiertiefe. `Q4R_MATCH49` meldet Entscheidungen, Ablehnungen und bestätigte Prüfungen.
- [Nano-Q8_0](Q849.md) liest ausgewählte Zeilen. [Nano-Masken](MASK49.md) übertragen Positionen für die vorhandene GPU-Expansion. Beide Versuche sind standardmäßig aus.
- Bei der kurzen Suche wird die Entfernung wieder aus der tatsächlichen Fundstelle bestimmt.
