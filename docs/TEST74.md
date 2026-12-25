# Test74 · Kurze Nano-Graphen auf Windows HIP

[Start](START_HERE.md) · [Roadmap](ROADMAP.md) · [Paket](PORTABLE.md) · [Unveränderte Test73-Versuche](TEST73.md)

## Ziel

Bei wiederverwendeten kurzen HIP-Graphen untersuchen, ob eine einmalige Statusabfrage im aufrufenden Thread die Ausgabe beschleunigt. Die [Strata-Beobachtung](https://github.com/Niko1221/Strata/pull/11268) stammt von einem anderen Ausführungspfad mit Hilfsthread. Ein identischer Wartezyklus ist in Rulith nicht belegt. Zweite Frage ist der Aufwand der bisherigen GPU-Zeitstempel. Sie werden bei aktivierter Messung bereits beim Aufbau des Graphen erfasst und mit ihm erneut ausgeführt. Nur die Auslesung erfolgt stichprobenartig. Eine niedrigere Ausleserate allein entfernt die Arbeit aus dem Graphen nicht.

**Vergleichsbasis.** Test71 erreichte in seinem langen Abschnitt 32,36 Folgetokens/s. [Nachrechnung](ROADMAP.md#hip-unter-windows--24122026) und [Feldbefund](FIELD71.md). Bis zum ersten Gerätepaar sind keine Prozentangaben zum Gewinn aus Test74 belegt. Die Optimierungen aus Test73 bleiben beidseits aktiv. Server, Sampler, Kopierwahl, Breitensteuerung, Bildpfad, Slotformat, direkte Ladevorgaben und mitgelieferte Laufzeitbibliotheken haben die Test73-Fassung.

## Auswahl

Ein Paket. Den Server vor jedem Wechsel schließen, den äußeren Ordner umbenennen und in Studio dessen Unterordner `hip` wählen. Alte Umgebungsoptionen können die Auswahl übersteuern. Nur vollständig kontrollierte Prozesse vergleichen.

| Ordner | query | metrics | Wirkung |
| --- | ---: | ---: | --- |
| normaler Entpackname | 1 | 0 | Fast. Kurze Zielgraphen beim Replay einmal abfragen. Keine zusätzliche GPU-Timeline. |
| Test74-Base | 0 | 0 | Wie Fast ohne Abfrage. Primäre Kontrolle. |
| Test74-Markers | 0 | 1 | Wie Base mit GPU-Zeitstempeln und Expertenzählern. Kein synchrones Rücklesen dieser Daten. |
| Test74-Timing | 0 | 2 | Messmodus aus Test73 mit stichprobenweisem Auslesen und Protokollierung. |
| Test74-Check | 0 | 0 | Numerische Gegenprüfungen, Graphen aus. Von Zeitvergleichen ausgeschlossen. |

Der [Starter](../verification/test74/launcher74.py) prüft Nano über die bisherigen Modellmetadaten. `Q4R_QUERY74` akzeptiert 0 oder 1, `Q4R_METRICS74` die Werte 0, 1, 2. Die Übernahme geerbter Werte wird getrennt ausgewiesen. Abweichende manuelle Einstellungen gehören in eine separate Diagnose. Unter anderem haben ein eigener STRIX-Zeitplan, wiederholte oder übersprungene Dispatches und explizite Graphensperren Vorrang. `Q4R_VETO74` zeigt diesen Konflikt an. Der alte Schutz gegen eine erzwungene Graphensperre in Fast bleibt erhalten.

Die Ordner Test74-QKV72, Test74-Copy72, Test74-MTP72, Test74-Grid, Test74-NoDict, Test74-MTP1 bis Test74-MTP3 und Test74-Control übernehmen die in [Test73](TEST73.md) beschriebenen Einzeloptionen. Der Name Test73-Base bleibt für den alten Test72-Pfad reserviert. Test74-Timing führt die Messung wie Test73 aus, enthält aber weiterhin die neuen Host-Zähler. Für die unveränderte Referenz das alte Archiv benutzen.

## Tatsächlicher Pfad

1. [HIP-Änderung](../verification/test74/hip74.py). In der bestehenden GDP-Fusion auf gfx1151 werden nur erfolgreiche Projektionen gezählt. Mindestens zwei Treffer mit gleicher Zeilenzahl 1 bis 4 im selben Durchlauf qualifizieren einen kurzen Graphen. Beim Aktualisieren wird die Information auf der jeweiligen Graphinstanz ersetzt, auch durch null. Direkte Durchläufe und Erststarts nach Aufnahme erhalten keine Abfrage. Eine einzelne Draft-Projektion, fehlende Fusion oder eine andere Zeilenzahl reicht nicht.
2. [Hostcode](../verification/test74/replay74.inc). Im Wiederverwendungspfad direkt nach dem erfolgreichen Graphstart genau eine Abfrage auf demselben Stream. Kein Polling und kein zusätzlicher blockierender Wait. Bei hipErrorNotReady den möglichen Reststatus abholen. Abweichende Fehler bleiben über die bestehende HIP-Fehlerbehandlung sichtbar. Ein noch beschäftigter Stream ist ein normaler Ausgang.
3. Der Backend-Code kennt keine Anfragephase. Kurze Promptreste können dieselbe Projektionsform haben. Die Zuordnung zum Decode erfolgt deshalb separat über die Zeitfenster und die Zeilenzahl des Servers. Die Zähler umfassen alle qualifizierten Kurzgraphen des jeweiligen aufrufenden Threads.
4. Die erste beobachtete Rückkopie oder Synchronisation bedeutet den Eintritt in den entsprechenden Backend-Aufruf auf demselben Thread und Kontext. Interne Operationen, andere Threads, die tatsächlich verstrichene Wartezeit und GPU-Leerlauf werden daraus nicht abgeleitet. Ein dazwischen beobachteter weiterer Graph beendet die Zuordnung.

## Auswertung

`Q4R_TEST74` steht für die Auswahl. `Q4R_REPLAY74` berichtet die ersten drei und jeden 64. Aufruf je Kategorie. Phase 0 bezeichnet direkte Berechnung, 1 die Ausführung nach Aufnahme und 2 die Wiederverwendung. `Q4R_OTHER74` enthält keine bestätigten kurzen GDP-Graphen. Bei ausbleibendem Replay zuerst die Profilwahl, Graphenfreigabe, Fusion und Form prüfen.

- ready + busy muss in Fast der Zahl der Wiederverwendungen entsprechen. In Base, Markers und Timing sind beide null. r1 bis r4 müssen zusammen die Replay-Zahl ergeben. Die letzte Stichprobe ist eine Untergrenze.
- Der [Auswerter](../verification/test74/field74.py) ordnet nur den konkreten Zeitstempel einer Replay-Meldung einem eindeutigen, fehlerfreien Target-Fenster derselben Breite und einer gemappten Runde zu. Deltas seit der vorherigen Meldung bleiben unzugeordnet. Offene, kalibrierte, abgebrochene und wiederhergestellte Anfragen liefern keinen regulären Nachweis. Unvollständige Logs, Kontrollen und abweichende Optionen nicht als Leistungsergebnis werten.
- Markers verzichtet absichtlich auf die Rückgabe der Gerätedaten. Eine Ausführung jedes einzelnen Markers ist damit nicht überprüfbar. Timing zusätzlich mit [gpu73.py](../verification/test73/gpu73.py) prüfen. Die deaktivierte GPU-Timeline betrifft auch andere Formen einschließlich Prefill. Serverzeiten und adaptive Regler bleiben aktiv.

Im Repository ausführen, sofern Logs zur Auswertung vorliegen.

```sh
python verification/test74/field74.py Fast.log
python verification/test74/field74.py A1.log B1.log B2.log A2.log A3.log B3.log
python verification/test73/gpu73.py Timing.log
```

Der Paarvergleich übernimmt die [Test73-Kontrollen](../verification/test73/field73.md). Nur Base gegen Fast, Base gegen Markers oder Markers gegen Timing. Baseline ist jeweils der zuerst genannte Modus. Gleiche Modell- und Bilddateien, Last, Speicherzustände und Leistungsgrenzen extern sicherstellen. Der bestehende Studio-Test verlangt stochastisches Sampling und automatischen Seed. Manuell gesetzte Seeds sind für die bisherige automatische Pfadauswahl kein gleichwertiger Lauf. Die Serie verlangt gleiche Ausgabelängen, passende technische Geometrie, drei wechselnde Paare und keine doppelten Messungen. Identische Eingabeinhalte und Tokenfolgen lassen sich aus anonymen Logs allein nicht belegen. Vor einer Übernahme zusätzlich reproduzierbare Tokenparität im separaten Gerätetest sowie echte Aufgabenkorrektheit prüfen.

## Reproduktion und Grenzen

- [Build](../.github/workflows/test74-hip.yml), [unabhängiger Quellabgleich](../.github/workflows/test74-source.yml), [Starter](../.github/workflows/test74-launch.yml) und [Komplettpaket](../.github/workflows/test74.yml). Die HIP-Quellen durchlaufen die komplette vorherige Patchfolge. Die zusätzlichen zwei Dateien werden gegen die bereits geänderten Fassungen aus Test63 und Test73 geprüft.
- [Statuscode-Tests](../verification/test74/test_hip74.py) mit simulierten HIP-Aufrufen, zwei Threads und 30 Kombinationen, [Logtests](../verification/test74/test_field74.py) und [Übergabe echter C++-Ausgaben an den Auswerter](../verification/test74/test_stream.py). Diese Prüfungen benötigen keine installierten Gewichte.
- Der erste Bau stoppte korrekt an einem Vergleich mit dem ursprünglichen statt dem bereits bearbeiteten Graph-Header. Der endgültige Prüfschritt nutzt das Test63-Inventar. Eine weitere Gegenprobe erwartete bei einer erzwungenen Graphensperre zunächst nur ein Veto. Der ältere Starter beendet den Start in diesem Fall bereits mit einem Konflikt. Die Probe prüft diese Ablehnung.
- [Fast auf der 8060S mit Bildfolge](FIELD74.md) beobachtet. Isolierter Zeitgewinn, tatsächliche Werkzeugwirkung und vollständige numerische Geräteparität bleiben offen. Weder ein neuer Kernel noch eine allgemeine Änderung der HIP-Wartepolitik wurde eingeführt. Für spätere Upstream-Beiträge Messaufwand und Replay-Abfrage getrennt behandeln.
