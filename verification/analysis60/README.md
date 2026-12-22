# Test60 · Reproduktion und Auswertung

[Baurezept](../../research/test60) · [Studio-Betrieb](../../docs/BUILD60.md) · [Prüfstatus](../../docs/STATUS.md) · [Feldversuche](../../docs/BENCHMARK_PROTOCOL.md) · [Strix-Quellen](../../docs/STRIX60.md)

## Herkunft und Umfang

Test60 basiert auf dem [letzten dokumentierten Test59-Stand](https://github.com/Griggelor/Qwen4-Rulith/tree/d2977d1036a57eb5c4b41e93f0ff77616e550d41). Die 132 Einträge des Test59-Inventars wurden gegen die auf dem festgeschriebenen Rulith-Stand rekonstruierte Quellfassung geprüft. Test60 ändert sieben bereits erfasste Dateien und nimmt zehn weitere ins Inventar auf. Im neuen [Inventar](../../research/test60/expected.json) stehen 142 Dateien. Die [Stufe](../../research/test60/stage.py) prüft das vollständige vorige Inventar vor der Anwendung des [Patches](../../research/test60/engine.patch). Alle vorherigen Bauanweisungen bleiben erhalten.

Die [Windows-HIP-Pipeline](../../.github/workflows/test60.yml) baut acht DLLs und verwendet den versionierten Starter und die Laufzeit aus dem bestehenden Verfahren. Sie testet das entpackte Ergebnis. Der [Quellen-Replay](../../.github/workflows/test60-host.yml) überträgt den auf Windows gebildeten Unterschied samt Prüfsumme nach Linux, wendet ihn auf den festgeschriebenen Stand an, kontrolliert alle Inventareinträge und prüft das Laufzeitverhalten auf der CPU. Die [gesonderten Langtests](../../.github/workflows/test60-vision.yml) verwenden synthetische Gewichte und reale Bildkodierung. Die [Paarprobe](../../.github/workflows/test60-tiny.yml), [Wiederholungsprobe](../../.github/workflows/test60-guard.yml) und [Nano-Zulassungsprobe](../../.github/workflows/test60-admission.yml) verwenden separate temporäre Quellbäume. Keine ihrer Sonderzulassungen geht ins Studio-Paket ein.

## Prüfungen ohne Zielgerät

In einem auf Test60 aufgebauten Quellbaum `engine` ab Projektwurzel ausführen. Die ersten drei Befehle benötigen Linux und g++ mit aktivierten Assertions. Der vollständige Replay benötigt den gesamten Engine-Quellbaum. Für die spätere Geräteauswertung ist nur Python erforderlich.

```bash
python3 verification/analysis60/units.py engine
python3 verification/analysis60/queues.py engine
python3 verification/analysis60/replay.py engine
python3 verification/analysis60/report.py --test
python3 verification/analysis60/experiments.py --self-test
```

| Kontrolle | Was sie prüft | Was offen bleibt |
| --- | --- | --- |
| [Nano-Prefill](prefill60_test.cpp) | 2.064.392 Kombinationen von acht Eingabegrößen und 4.096 bis 262.144 Cacheplätzen. Zusätzliche Prüfungen an Grenzen, explizite Vetos, lückenlose Abdeckung und Speichergrenzen für geplante Fälle. | Gerätewahl, tatsächlicher Spitzenverbrauch, numerische und zeitliche Wirkung. |
| [W1](w1.cpp) und [ausgelesener HIP-Code](queues.py) | 26.577 Verteilungen, darunter Einzel-Hotspots und 17 bis 2.048 Zeilen mit zehn Routen. Vergleich der alten W2-Reihenfolge, der beiden disjunkten W1-Listen und freier Deskriptoren. Zweite Prüfung durch sequenzielle Wiedergabe der drei Synchronisationsphasen des Produktionscodes mit ASan und UBSan. | Wellen-Synchronisation, Gerätezugriffe, Arithmetik, Auslastung und reale Zeit. |
| [Flash](policy60.cpp) | Start, Proben, gesperrte Alternativen, veraltete Tickets, Druck, Aufstieg einer schnelleren Quelle und feste Medienbreiten. | Echte Akzeptanz und Zeit pro Antwort. |
| [Nano](nano60_test.cpp), [Grenzen](boundary_test.cpp) und [Echtzeitpfad](realtime_compile.cpp) | Steuerung, feste Breiten, Verlauf ohne Medien und ungültige Platzhalter. | Reale Studio-Freigabe, vollständige lange Folgeanfragen und probabilistische Qualität. |
| [Muse](muse.cpp), [Werkzeugansicht](toolview.cpp), [Kopierpfad](copies.py) | Positionen, Abbruch, Zähler über sieben, genaue Zuordnung von Tokens zu Zeilennummern, zusammenhängende Kandidaten, Zurücksetzen nach Ablehnung. | Ausreichend lange echte Treffer und tatsächlich gesparte Zeit. |
| [Zuordnung](proof.cpp) und [HTTP](tools.py) | Lokaler Server mit synthetischem Modell und eigener Werkzeugvorlage. Zwei Aufrufe, eindeutige Ergebnisse, leere Fortsetzung, Streaming, Folgefrage, fehlende oder doppelte Ergebnisse, Metadaten, explizites Flag und Abschaltung. | Die neun ursprünglichen Anfragen sind mangels vollständiger Eingaben nicht rekonstruierbar. Der Test führt keine externen Werkzeuge aus. |

## Flash-Entscheidungen isolieren

[Programm](probe_cases.cc) und [vollständige Tabelle](probe_cases.csv) testen die beiden echten Controller in einer künstlichen Situation. Jeder Schritt gibt genau ein Token aus. Die billigste Quelle kostet 50 Einheiten, alle übrigen 100. Ist DFlash2 am günstigsten, gelten 50 für Breite eins und 90 für seine übrigen Breiten. In allen Fällen sind Breiten eins bis drei verfügbar, sofern kein Druck simuliert wird. Die Zahlen sind dimensionslos und dienen ausschließlich dazu, Erkundungsdauer und Fehlentscheidungen zu erkennen.

```bash
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all -Iengine/tools/server verification/analysis60/probe_cases.cc -o probe
./probe > probe.csv
diff -u verification/analysis60/probe_cases.csv probe.csv
```

| Günstigste Quelle | 64 Runden, Test59 → Test60 | 512 Runden, Test59 → Test60 | 2.048 Runden, Test59 → Test60 |
| --- | ---: | ---: | ---: |
| Zielmodell | 3.800 → 6.350 | 30.400 → 36.800 | 121.600 → 118.400 |
| MTP | 3.750 → 3.300 | 28.950 → 26.650 | 115.350 → 106.650 |
| DFlash2 | 4.510 → 6.350 | 30.830 → 37.450 | 121.070 → 118.730 |

Die MTP-Annahme hilft im gleichartigen Fall. Kurze Abschnitte mit schnellerem Zielmodell oder DFlash2 verlieren hier Zeit. Darum beim Vergleich sowohl die erste als auch die komplette Antwort erfassen. Unter Druck bleiben die DFlash2-Spalten für beide Varianten null. Ein Vorteil in künstlichen Kosteneinheiten ist kein Nachweis für mehr Tokens pro Sekunde.

## Private Feldmessungen

[report.py](report.py) verarbeitet lokale Textlogs in zeitlicher Reihenfolge. Die Ausgabe enthält zugelassene Zähler und feste Kategorien. `flash60` trennt die Quellen je Anfrage, `choice_blocks60` zählt Entscheidungen über die Breite, `shadow60` summiert verfügbare lange Kopien. `tool_events60` zählt nur die beiden neuen HTTP-Ereignisse. Serverneustarts werden getrennt. `catchup_us` ist eine Teilmenge von `us`. Die Zeitwerte pro Quelle dürfen nicht als vollständige Wartezeit ausgegeben werden.

```bash
python verification/analysis60/report.py server.log
```

[experiments.py](experiments.py) erweitert die [bisherige lokale Versuchsanordnung](../analysis59/EXPERIMENTS.md). Im dortigen Kommando `analysis59` durch `analysis60` ersetzen, Varianten ausdrücklich über `--variant` auswählen. Eine Serie besteht aus lokalen vollständigen Chat-Anfragen mit unverändertem Modell, Sampling, Projektor und Werkzeughistorie. Die Reihenfolge wechselt zwischen Wiederholungen. Bei festem Seed deterministische Gleichheit nur für dafür qualifizierte Fälle bewerten. Offenen Seed bei realistischer Temperatur separat prüfen. Keine echten Verläufe, Screenshots, Gewichte oder Dateipfade in Git oder Actions einstellen.

| Familie | Neue Vergleiche | Auswertung |
| --- | --- | --- |
| Alle drei | `default`, `baseline59` | Neuer Server mit aktiven bzw. deaktivierten Test60-Eingriffen. Den originalen Test59-Ordner zusätzlich als echte Kontrolle nutzen. |
| Flash | `dual59`, `images59`, ältere feste Breiten | Getrennte Kontrollen für Paarbetrieb und Bildverlauf. Mit dem Speichervergleich `vram` zusätzlich Platzierung und wirksame Vorschläge nachweisen. |
| Nano | `target`, `nano1`, `nano2`, `nano3`, `lookup_off` | Tatsächlich angeforderte Breiten und Cachetiefe kontrollieren. Fehlende Belege oder eine gekappte Breite disqualifizieren den isolierten Vergleich. |
| Nano HIP | `prefill_trace`, `pair54`, `w1` | Diagnose separat. `trace_only` und `enqueue_only` gehen nicht in die belastbaren Zeitvergleiche ein. |
| Muse | `cost_off`, `tool_view`, `fence`, `trace_off` | Auswertung nach Dateidifferenz, neuer Implementierung und normalem Text. Lauf ohne ausgewählte Werkzeugvorschläge ist kein Test ihres Zeitgewinns. |

[device.py](device.py) ergänzt die Windows-Serien um `--policies auto test60-off` und prüft im letzten Start das Banner. Die mitgelieferten CPU-Kontrollen erfordern keine Radeon. Der normale Betrieb in Studio erfordert keines dieser Hilfsprogramme.
