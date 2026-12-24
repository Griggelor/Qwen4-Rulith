# Test70 auf gfx1151

[Stand nach dem Feldlauf](../../docs/FIELD69.md) · [Roadmap](../../docs/ROADMAP.md) · [Quellgenerator](hip70.py) · [Prüfung der Abbildungen](test_hip70.py) · [Statischer Prüfer](hip70_isa.py)

## Welche Messlücke der Versuch schließt

Test69 meldete die Auswahl für die gemeinsamen QKV-Produkte im Prefill, bei 2.048 Zeilen fehlte aber ein passender Startmarker. Die bisherige Zusammenfassung über MMQ scheidet schon dann aus, wenn eine Projektion für MMB zugelassen ist. Bei eingeschaltetem MMB sind die passenden Q8_0-Projektionen standardmäßig ab 512 Zeilen zulässig. Der Test69-Lauf hat den Wert der geerbten MMB-Einstellung nicht protokolliert. Die vermutete Ursache muss deshalb am neuen Lauf geprüft werden.

Ein bloßes Vorziehen von MMQ würde im MMB-Fall auch die Rechengenauigkeit ändern. MMB rechnet mit BF16-Operanden und FP32-Summen, MMQ quantisiert die Aktivierung für das Ganzzahlprodukt. Test70 fasst deshalb die drei Produkte innerhalb von MMB zusammen, sobald alle drei dafür infrage kommen. Die Modellgewichte und die Auswahl von MMB für andere Operatoren bleiben erhalten.

## P1 · Eine gemeinsame Ausgabe im Prefill

- Das Profil setzt `Q4R_P170=1`. Das bisherige P1-Profil, die Geräteprüfung auf gfx1151 mit Wave32, die Prüfung der fünf zusammengehörigen Graphknoten, ihre Speicherbereiche und die lokalen, zusammenhängenden Gewichte sind Voraussetzung. Der erste abgewiesene Schritt erscheint je Größenklasse und Grund begrenzt im Log.
- Zulässig sind 512, 1.024 und 2.048 Zeilen. Für 4.096 braucht es zusätzlich `Q4R_WIDE70=1`. Die Eingabe hat 3.072 Spalten. Q, K und V haben 3.072, 9.216 und 4.608 Ausgabespalten. Alle drei Gewichte müssen Q8_0 sein. Bei nur teilweise passender MMB-Auswahl wird die neue Fusion ausgelassen. Bei null zugelassenen Projektionen prüft der bisherige MMQ-Pfad selbst die Eignung.
- Die neue Berechnung verwendet die ursprüngliche BF16-Aktivierung mit ihrem echten Zeilenabstand und dieselbe WMMA-Reihenfolge über die innere Dimension. Ein Gitter mit 264 × (Zeilen / 512) Arbeitsgruppen schreibt direkt in den Endpuffer mit 16.896 Spalten. Zwei benachbarte Gruppen lesen dieselben Gewichtszeilen für jeweils 256 Eingabezeilen. Pro Gruppe fallen 55.296 Byte statischer gemeinsamer Speicher an.
- Die vorherige dichte MMB-Rechnung verwendet für Q und V die 128×128-Kachel, für K die 128×256-Kachel. Das gemeinsame Gitter verwendet für alle drei die größere Kachel. Weniger Zwischenkopien und das Wiederverwenden von Gewichten sind die erwarteten Vorteile. Die größere Kachel kann den Registerbedarf erhöhen. Über den Nutzen entscheidet die volle Blockzeit bei gleicher Präfixtiefe.
- Im Prüfprofil laufen die drei bisherigen MMB-Produkte mit ihren ursprünglichen Kachelgrößen auf derselben vorbereiteten Aktivierung. Die Referenz wird in den Endpuffer kopiert und jede FP32-Bitfolge auf dem Gerät verglichen. Eine Abweichung bricht die Prüfung ab. Zusätzlich zum Endpuffer fallen bei 2.048 Zeilen 132 MiB für den Versuch und 72 MiB für die größte Referenzprojektion an, bei 4.096 jeweils das Doppelte. Der Zeitvergleich erfolgt separat.

## G1 · QKV für die Ausgabe

`Q4R_GDP70=1` nutzt für zwei, drei oder vier Zeilen die bestehende einmalige Q8_1-Eingabequantisierung. Die drei Produkte erhalten ein gemeinsames Gitter mit 4.224 Gruppen aus vier unabhängigen Waves. Jede Wave bearbeitet genau eine Gewichtszeile. Die Zuordnung zu den Blöcken, die Dot-Produkte und die Reduktionsreihenfolge folgen dem bisherigen Wave32-Pfad für Q8_0. Der Einzeilenfall bleibt bei der bisherigen Auswahl. Eine ausdrücklich angeforderte Parallelvariante oder eine Vorgabe für `STRIX_MMVQ_SK` hat Vorrang.

Das Prüfprofil vergleicht gegen drei getrennte Produkte samt unabhängiger Eingabequantisierung. Die Referenz bleibt im Ausgabepuffer. Bei Abweichung wird der gemeinsame Pfad gesperrt. Die ursprünglichen Schutzbedingungen für Graphaufzeichnung und Prüfläufe bleiben bestehen.

## P2 · Packung für breitere Aufgaben

Die interne Arbeitsliste verwendet jetzt 9 Bit für den Experten, 16 für die erste Route und 6 für die Zahl gültiger Zeilen minus eins. Ein Bit bleibt frei. Erzeuger und beide Verbraucher wechseln gemeinsam in allen Profilen von Test70. Der frühere 15-Bit-Start reichte bei zehn Routen pro Zeile nur bis 3.276 volle Zeilen. Für 4.096 Zeilen sind bis zu 40.960 Routen erforderlich.

Bei höchstens 512 Experten ist die Zahl der Kacheln durch `ceil(Routen / 64) + 511` beschränkt, bei 4.096 Zeilen also durch 1.151. Die Zahl der kurzen Kacheln beträgt höchstens 512. Die beiden Teilsummen der parallelen Präfixbildung passen damit weiterhin in je 16 Bit. Der Vollpfad für 2.048 Zeilen braucht weiterhin 833 Wörter einschließlich zweier Zähler, wenn das ursprüngliche Paarprofil greift und keine Kontrolle aktiv ist.

Ab 3.277 Zeilen würde die übliche Heuristik bei zehn Routen pro Zeile und 512 Experten eine Kachelbreite von 128 wählen. Das bisherige gemeinsame W1/W2-Verfahren setzt dagegen Breite 64 voraus. Deswegen treffen jetzt Graphprüfung und Speicherplanung über dieselbe Funktion `q4r70_pair_extra` die Entscheidung für 2.049 bis 4.096 Zeilen. Die Breite steht schon vor der ersten Konfigurationsprüfung und der Reservierung der zusätzlichen Spalten fest.

Die Erweiterung gilt nur für den passenden Graphen aus sieben Knoten auf gfx1151 mit Wave32, 16er-Restkacheln und zugelassenem MXFP4/Q8-Paar. Sie benötigt `Q4R_WIDE70`, `Q4R_PACK69`, `Q4R_HIP68`, `Q4R_NANO_P2_67` und `Q4R_NANO_PAIR54` jeweils auf 1. Vorgaben für die Kachelbreite, N5, die MMQ-Präzision oder eine abgeschaltete Stufe stoppen die Erweiterung. Die bisherigen Form-, Geräte-, Graph- und Speicherprüfungen bleiben wirksam.

| Zeilen | Routen | Gitterhöhe | Kapazität | Wörter Fast | Wörter Check |
|---:|---:|---:|---:|---:|---:|
| 2.048 | 20.480 | 320 | 831 | 833 | 1.664 |
| 4.096 | 40.960 | 640 | 1.151 | 1.153 | 2.304 |

Die Arbeitspuffer des gemeinsamen Produkts bei 4.096 Zeilen im Fast-Profil umfassen 47.195.136 Byte für den quantisierten Eingang, 188.752.896 Byte für die verdeckten Werte, 329.984 Byte für die Routen und 4.612 Byte für die gepackte Liste. Hinzu kommen mögliche Rundung im Speicherpool und Hilfsspeicher der Sortierung. Check braucht für den Ausgabevergleich zusätzlich 120 MiB sowie 4.604 Byte mehr für die Referenzliste.

Die Einstellungen für Batch und Microbatch bleiben unverändert. Für einen Versuch bei 4.096 müssen beide Werte die Größe erlauben. Die effektiv eingestellten Größen stehen in `Q4R_MEMORY43_SERVER`. Ein explizites Speicherlimit, eine Präfixwiederverwendung, Bilder oder Zwischenspeicherung können die aktuelle Form verkleinern. Den tatsächlich eingereihten Block belegt `Q4R_PACK70`. Die Erweiterung gilt nicht für 5.632 Zeilen.

## Meldungen im Feld

| Marker | Aussage |
|---|---|
| `Q4R_P170` | `path=mmb enqueue=1` bedeutet, dass die neue Fusion eingereiht wurde. `path=mmq` übergibt die Entscheidung an den alten Pfad. Für dessen Start gilt weiter `Q4R_P1_67`. `mmb` zählt die bis zur Entscheidung zulässigen Teilprodukte. |
| `Q4R_GDP70` | Ein gemeinsames Gitter für alle drei Bänder. Die ergänzende GDP67-Zeile beschreibt die einmalige Eingabequantisierung. |
| `Q4R_PACK70` | Erster breiter Aufruf der gepackten Expertenliste. Der Start bei üblichen Blockgrößen erscheint weiterhin als `Q4R_PACK69`. |
| `Q4R_CHECK70` | Getrennte Referenzprüfung für `mmb` und `gdp`. Die erste Übereinstimmung pro Form sowie jede Abweichung werden protokolliert. |
| `Q4R_SAMPLE70` | Eine zusammengefasste Gruppe von GPU-Zeitintervallen mit Graphnummer, Stichprobe, erster Zeilenzahl, Ausführungsmodus, Pfad, Anzahl und Bruttomikrosekunden. |

Die Zähler `calls` in den Startmarkern werden bei Zweierpotenzen ausgegeben. Bei Graphaufzeichnung zählen sie den Aufbau. Für die beobachtete Ausführung sind die Stichproben aussagekräftiger. Der Code nutzt die vorhandene GPU-Zeitmessung ohne weitere Zeitstempel im Kernel oder zusätzliche Synchronisation im Fast-Profil. Der bisherige Diagnoseaufwand bleibt Teil der Antwortzeit.

Über `sample` und `graph` lassen sich die Gruppen mit den bisherigen Zeitdaten verbinden. `mode=direct` steht für direkte Ausführung, `capture` für den Start nach Aufbau oder Aktualisierung und `replay` für die Wiederverwendung des Graphen. `mmb` und `mmq` kennzeichnen die jeweiligen QKV-Fusionen im Prefill. `gdp`, `serial` und `parallel` trennen die drei Varianten während der Ausgabe. `pack` umfasst die gemeinsame Expertenarbeit im Prefill. `w1`, `w2` und `stripes` kennzeichnen Expertenintervalle im Decode, `vision` die markierten BF16-Projektionen. Ein Intervall mit verschiedenen Markierungen wird als `mixed` gezählt.

Zeitintervalle können mehrere Kernel und Kopien enthalten. Sie sind Teil der bisherigen Graphzeiten. Die Anteile dürfen diesen Zeiten nicht noch einmal zugeschlagen werden. Ein fehlender Stichprobeneintrag ist kein Nachweis einer Sperre. Für die Gesamtwertung zählen alle Verifikationen und die komplette Antwortdauer.

## Prüfung und Grenzen

1. `python verification/test70/test_hip70.py` verwendet g++ mit C++20 und UBSan. Der C++-Test führt den erzeugten Zulassungscode mit nachgebildeten Gerätefunktionen aus. Er prüft 14 P1-Profilkombinationen, acht MMB-Masken und unzulässige Formen, Speicher- und Gerätezustände. Die P2-Zulassung wird mit 16 Profilkombinationen für jede Größe von 1 bis 8.192 Zeilen geprüft. Die Koordinatenprüfung umfasst alle vier MMB-Größen und die vollständige GDP-Abbildung für 2–4 Zeilen bei drei simulierten Vektorbreiten. Der Coroutine-Test prüft 4.097 Packungen samt Randfällen und Listengrenzen. Die Zeitmessung wird für direkte Starts, Aufzeichnung und Wiederverwendung synthetisch geprüft. Doppelte Markierungen, gemischte Intervalle und unvollständige oder rückläufige Zeitstempel sind eigene Fälle. Die Tests ersetzen weder die HIP-Rechnung noch einen Paritätsvergleich mit echten Modellwerten.
2. Der Quellgenerator prüft die vier Eingangshashes und die vier erzeugten Dateien vor dem Schreiben. Beim zusätzlichen MMB-Quelltext wird ein möglicher CRLF-Zeilenumbruch vorher vereinheitlicht. Die übrigen Quellen stammen aus der festgelegten Test69-Kette.
3. `python verification/test70/hip70_isa.py ARCHIV` liest aus der gepinnten HIP-Bibliothek die eingebetteten gfx1151-Objekte, Symbole, Register, statischen Speichergrößen und dekodierbaren Instruktionen. Erforderlich sind Python, msgpack und LLVM 19. Diese Prüfung weist keine physische Geräteausführung nach.
4. Geräteparität, Registernutzung unter Last und reale Endzeiten bleiben bis zum Test auf der Radeon offen. Zum Vergleich mit unverändertem Maschinencode dient das originale Test69-Paket.

## Nativer Windows-Bau

Der [HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51594444596) ist bestanden. Die [Quell- und Binärprüfsummen](hip.json) stimmen mit dem Download überein. Das [gfx1151-Protokoll](hip70_isa.json) erfasst die sieben bisherigen Kernelpaare sowie die folgenden Wave32-Funktionen. Die erste interne Fassung vor dem Abgleich der 64er-Kachelwahl hatte dieselben untersuchten Gerätesymbole und Codeprüfsummen. Ins Testpaket geht ausschließlich der spätere Bau ein.

| Funktion | Vektorregister | Skalarregister | Statischer Gruppenspeicher in Byte | Dekodierbare Stellen im Code |
|---|---:|---:|---:|---|
| Gemeinsames QKV in MMB | 249 | 22 | 55.296 | 64 BF16-WMMA mit FP32-Summen |
| Bisheriges MMB 128 × 128 | 158 | 29 | 36.864 | 32 BF16-WMMA mit FP32-Summen |
| Bisheriges MMB 128 × 256 | 248 | 33 | 55.296 | 64 BF16-WMMA mit FP32-Summen |
| GDP mit 2 Zeilen | 28 | 16 | 0 | 12 DOT4 |
| GDP mit 3 Zeilen | 35 | 16 | 0 | 18 DOT4 |
| GDP mit 4 Zeilen | 43 | 16 | 0 | 24 DOT4 |
| Bitvergleich | 4 | 10 | 0 | Vergleich |

Für diese sieben Funktionen melden die Metadaten keine Registerauslagerung und keinen festen privaten Speicher. Die neue QKV-Fusion benötigt gegenüber der kleinen MMB-Kachel 91 zusätzliche Vektorregister und 18.432 Byte mehr Gruppenspeicher. Bei Q und V kann dieser Mehrbedarf den Vorteil der eingesparten Zwischenkopien begrenzen. Aus den statischen Instruktionsstellen lassen sich weder dynamische Ausführungshäufigkeit noch Laufzeit ableiten.
