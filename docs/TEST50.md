# Test50 · Geteilte Projektion beim Prefill

**Forschungsversuch außerhalb des Servers.** Der [GGML-Test](../verification/test50/split.cpp) trennt einen Rechenschritt, den man unabhängig über Tokenzeilen verteilen kann. Er beantwortet zwei Fragen. Kommen die Zeilen in derselben Reihenfolge mit denselben Zahlen zurück? Wie teuer sind beide Teilaufträge einschließlich Kopieren und Warten? Hieraus folgt keine Beschleunigung eines Sprachmodells.

## Aufbau

Die Projektion verarbeitet 257 Zeilen mit je 256 Eingängen und 128 Ausgängen. Eingaben und Gewichte sind kleine, im Binärformat exakt darstellbare Brüche. Beide Teilgeräte haben eigene Graphen und jeweils eine Kopie der Gewichte. Zwei unabhängige Aufträge schreiben disjunkte Bereiche derselben Ausgabe. Der Vergleich prüft alle 32.896 Werte pro Ausgabe gegen eine skalare Referenz. Es gibt je eine Aufwärmrunde sowie sechs abwechselnde Messungen pro Schnitt. Die Zeit umfasst Eingabe, Synchronisation, Berechnung, Rückgabe und bei Teilung auch die Thread-Erzeugung. Initialisierung und Gewichtsladung sind ausgenommen.

Der [Hostlauf](../verification/test50/host.py) baut den gepinnten GGML-Code auf Linux x86-64. Der Kontrollmodus vergleicht eine CPU-Instanz mit zwei Threads und zwei CPU-Instanzen mit je einem Thread. Der reguläre Versuch sucht ein registriertes GPU- oder iGPU-Gerät und ein ausdrücklich als NPU oder XDNA bezeichnetes Beschleunigergerät. Ein beliebiger BLAS-Beschleuniger reicht nicht. Keine automatische Gerätewahl im Server. Der Test prüft die Unterstützung des Operators vor der Ausführung. Fehlende Geräte ergeben Rückgabewert 77 und bleiben als BLOCKED erkennbar.

## Ergebnisse auf dem Host

Alle drei Aufteilungen und die ungeteilten Referenzen lieferten identische Werte. Die Laufzeiten schwanken deutlich. Die Tabelle zeigt Median und Spanne in Millisekunden. Die Werte stammen aus dem zweiten, vollständig neu kompilierten Kontrolllauf.

| Zeilen je Auftrag | Ein Graph | Zwei Graphen |
| --- | ---: | ---: |
| 64 und 193 | 15,59 (10,67–20,12) | 14,91 (12,53–18,97) |
| 128 und 129 | 11,43 (9,04–23,68) | 17,73 (11,07–32,47) |
| 192 und 65 | 9,84 (6,01–22,63) | 11,78 (8,65–16,66) |

**NPU/GPU BLOCKED.** Im Kontrollbau war ausschließlich das CPU-Backend registriert. Die Prüfung sagt nichts über die Hardware des Nutzers aus. Das Windows-Paket enthält keinen neuen NPU-Treiber und keine automatische Verteilung. Für echtes heterogenes Prefill fehlen ein qualifiziertes Backend, Messungen mit den realen Matrixtypen, Transfers und Synchronisationsgrenzen im Modellgraphen sowie die Prüfung des zusätzlichen Arbeitssatzes. Eine Attention mit gemeinsamem KV-Zustand darf aus diesem Versuch keine Freigabe zur Zeilenteilung ableiten.
