# Direkte QKV-Ausgabe im Nano-Prefill

[Hintergrund zu MMB und MMQ](../test70/GPU70.md) · [Implementierung](prefill71.py) · [CPU-Prüfung](prefill71_test.py) · [Messplan](../../docs/ROADMAP.md)

## Warum diese Stelle

Beim großen Test69-Prompt entfielen 85,074 von 115,376 Sekunden auf 48 vollständige Textblöcke. Der Betrag enthält weit mehr als QKV. Wie viel davon die neue Speicherung spart, muss der Zeitvergleich ergeben. Test70 hatte drei MMB-Produkte in einem Gitter verbunden und verwendete für die Ausgabe noch die allgemeine Speicherung über geteilten Speicher.

## Genau definierte Ausnahmen

Der Versuch setzt den Test70-Pfad, `Q4R_P171=1`, den passenden Graphen und drei von MMB zugelassene Q8_0-Matrizen voraus. Es bleiben der Standardstream, keine konkurrierenden Ereignisse, gfx1151, Wave32, die Prüfung der Speicherbereiche, die zusammenhängende FP32-Ausgabe und der originale BF16-Eingang mit tatsächlichem Zeilenabstand. Die drei Produktbreiten sind 3.072, 9.216 und 4.608 bei gemeinsamer innerer Dimension 3.072. Ablehnungen wie `mixed`, `weights`, `policy` oder `storage` stehen in `Q4R_P170`. Bei drei anderen Rechenwegen entscheidet weiterhin der bisherige Dispatcher über MMQ.

| Fall | Gitter | Grenzen |
|---|---|---|
| Durch 512 teilbar | 264 × (Zeilen / 512) | Eine Gewichtskachel mit zwei benachbarten 256er-Tokenkacheln |
| Sonstige zugelassene Größe | 132 × aufgerundete Anzahl 128er-Tokenkacheln | Ungültige Zeilen lesen Nullen und schreiben nichts |
| Außerhalb 512–2.048 | Bisherige Freigaben | Bis 4.096 nur mit aktivem `Q4R_WIDE70` und entsprechendem Eingabeblock |

Es gibt keine automatische Änderung von Batch, Microbatch oder Modell. Das größere Gitter ersetzt kein Padding in der eigentlichen Eingabe. Bei 1.905 Zeilen bleiben 15 Zeilen der letzten 128er-Kachel unbesetzt.

## Speichern und Kontrollrechnung

Eine Wave32 erzeugt die Werte eines 16 × 16-Fragments in FP32. Bei Element `e` liefert die Lane die Spalte `lane & 15` und die Zeile `2*e + (lane >> 4)`. Der neue Pfad schreibt unmittelbar an die entsprechende Stelle in der 16.896 Spalten breiten Ausgabe. Die alte Zwischenablage im lokalen Speicher und die zwei Gruppensynchronisationen pro Fragment entfallen. Das entspricht 32 Synchronisationen für die breite und 16 für die schmale Variante auf Quelltextebene. Die Eingabekacheln verbleiben im lokalen Speicher. Direkte Skalarschreibvorgänge können die Einsparung teilweise aufzehren.

Check berechnet die drei dichten Referenzen mit den ursprünglichen Kachelbreiten und erweitert deren Gitter am Rand auf die volle letzte Kachel. Die Eingangsaktivierung ist identisch. Der Verbraucher erhält das Ergebnis der Referenz. Jedes abweichende FP32-Bitmuster führt zum Abbruch. Check setzt abgeschaltete Graphen voraus.

- `Q4R_P171` beschreibt die eingereihte Kachelform, die Kontrollanforderung und gegebenenfalls die Graphaufnahme. Das logarithmisch ausgegebene `calls` ist eine Untergrenze.
- `Q4R_BITS71` mit `equal=1 reference=1` bestätigt den Gerätevergleich für die angegebene Zeilenzahl.
- `Q4R_SAMPLE71 path=direct_qkv` enthält die Dauer des markierten Intervalls. Erst eine vollständige zeitliche Zuordnung zu einer Zielphase ist auswertbar. Diese Dauer liegt bereits in der Blockzeit.

## Reproduzierbare Kontrolle

`python verification/test71/prefill71_test.py` kompiliert die Speicheranweisung und die Indexformeln aus dem Generator mit UBSan. Der Test prüft 3.585 Gitter, 16.392 Größen- und Freigabeentscheidungen, 16 Dispatcher-Konfigurationen sowie 682.868.736 Bytes einschließlich unveränderter Randbereiche. Er prüft für alle vier neuen Zeitmarker Direktlauf, Aufnahme und Replay. Die Werte im Indextest sind künstliche eindeutige Kennungen. Die Prüfung umfasst keine WMMA-Arithmetik.
