# Test62 · Lokale Prüfungen für die Planung

[Erste Feldserie](../../docs/FIELD61.md) · [Agent und Originale](../../docs/FIELD61B.md) · [Plan und Auswirkungsanalyse](../../docs/PLAN62.md)

Nur Analyse und isolierte CPU-Experimente. Die Programme greifen weder auf Studio noch auf einen Dienst oder eine GPU zu. Die Engine enthält diese Programme nicht. Echte Logs, Studio-Verläufe und Modelle bleiben lokal. Die folgenden Namen sind Beispiele.

## Nach dem Bau

### Gufo und Studio

[Untersuchung](../../docs/GUFO_STUDIO.md) und [isolierte Gegenprobe](gufo_studio_probe.py) vom 22.12.2026. Als eigenständigen Prozess mit Python 3.12.16, httpx 0.28.1 und Pydantic 2.13.4 geprüft. Das Argument bezeichnet die Wurzel eines [Unsloth-Checkouts](https://github.com/unslothai/unsloth/tree/28affbc99932c51de59b0bb4809c0f0a12edd060). Vier unveränderte Python-Dateien aus diesem Stand reichen aus. Ihre SHA-256 werden vor jeder Ausführung kontrolliert.

```sh
python -I verification/analysis62/gufo_studio_probe.py "$UNSLOTH_CHECKOUT"
python -I verification/test61/mcp61.py
```

Die erste Probe isoliert ausgewählte Funktionen aus den geprüften Quelltexten und registriert einen temporären Testeintrag. Sie ersetzt Anwendungsdienste, Tokenwerte und HTTP-Gegenstelle und simuliert einen Bildteil ohne Dekodierung. Ein absichtlich anderer Quellstand wurde abgewiesen. Der zweite Aufruf prüft davon getrennt das bisherige lokale Schreibmodell. Beide Prüfungen verwenden weder ein installiertes Studio noch eine laufende Gufo-Instanz.

### Test62

Für neue Test62-Logs gilt [qualify.py](qualify.py) mit [Einsatzgrenzen](../test62/engine/README.md). [Standardarchiv](package.json), [native Prüfsummen](native.json) und [Varianten](variants.json) sind in der [Paketübersicht](../../docs/PORTABLE.md) zugeordnet. Die folgenden früheren Programme sind auf Test61 und die Originalkontrollen begrenzt.

## Drei Test62-Läufe mit Bildern

[Bericht und Einordnung](../../docs/FIELD62.md) · [Aggregierte Ausgabe](field62.json) · [Skript](field62.py)

`python verification/analysis62/field62.py studio.log pp.log mtp.log`

Die Auswertung ist auf diese Feldserie zugeschnitten. Sie prüft unter anderem Bau, die drei Konfigurationen, das Sampling, die neun Bildpositionen, die Graphen, Werkzeugergebnisse im Server und die Rundensummen. Intervalle verwenden die gerundeten Fortschrittszeiten. Für die Serverfenster gelten höchstens 512 Zeilen, positive Draft-Zeit, Pause unter 50 ms und 2,95 bis 3,30 Sekunden Wandzeit. Die Zuordnung ist unabhängig von der Dateireihenfolge. Das Programm gibt keine Rohzeilen aus.

Lokal geprüft mit umgedrehter Reihenfolge und gleichbleibendem Ergebnis. Acht Gegenproben wurden abgewiesen. Sie umfassen doppelte Variante, fehlende Datei, anderen Bau, verschobene Bildposition, abgeschnittene letzte Antwort, Wiederholungsmarker, ungültiges Werkzeugergebnis und geändertes Top-k. Die fünf Tests in [test_qualify.py](test_qualify.py) bestehen weiterhin. Für andere Lastfälle gilt der allgemeine Prüfer oben.

## Auswertung

Aus dem Repository-Stamm mit Python 3 auf vollständigen lokalen Serverlogs ausführen.

```sh
python -B verification/analysis62/field.py nano-simulation.log flash61.log muse61.log
python -B verification/analysis62/field.py nano-agent.log
python -B verification/analysis62/followup.py nano-agent.log flash-original.log muse-original.log flash61.log nano-simulation.log
python -B verification/analysis62/test_followup.py nano-agent.log flash-original.log muse-original.log flash61.log nano-simulation.log
```

`field.py` prüft die Test61-Zähler. `followup.py` ist auf diese zweite Serie und die zwei passenden Test61-Vergleiche zugeschnitten. Es prüft die Anzahlen der abgeschlossenen Aufträge, Schlusszähler, Sampler, Originalpfade, Übernahme der Kontexte und die Bildgeometrie bei Flash. Die Filter für das MTP-Zeitfenster setzen die konkrete Reihenfolge der ersten Nano-Serie voraus. Der Vergleich zu Studio #24800 modelliert ausschließlich die Zahl ausstehender Nachrichten bei normaler Gruppengröße. Er spielt keine Studio-Version oder Netzwerkinteraktion ab.

**PASS lokal.** 22 reguläre Nano-Antworten, 54 Freigaben, 18 Ablehnungen. Die vier früheren Nano-Antworten enthalten eine Ablehnung. Acht absichtliche Änderungen verworfen. Die erste Kontrollrunde deckte auf, dass die Tabellenpräsenz beim früheren Nano-Lauf unzureichend geprüft wurde. Die Prüfung umfasst jetzt beide Starts. Zu den weiteren Kontrollen gehören veränderte Fehlerkategorie, Freigabe, Bildposition, Bildlänge, Originalstrategie, fehlender Abbruch und fremder Build.

## Prototypen gegen die unveränderten Test61-Header

`ENGINE61` bezeichnet den angewandten, anhand des [Test61-Inventars](../../research/test61/expected.json) geprüften llama.cpp-Quellbaum. Benötigt werden `src/nano34.h`, `src/prefill54.h`, `src/prefill60.h` und `tools/server/nano60.h`. Ohne gesetzte feste `Q4R_NANO60_WIDTH` starten. Ein C++17-Compiler genügt.

```sh
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -O2 \
  -I"$ENGINE61/src" -I"$ENGINE61/tools/server" \
  verification/analysis62/host_plan.cpp -o host-plan
./host-plan
```

Lokal zusätzlich mit `-O1 -fsanitize=undefined -fno-sanitize-recover=all` anstelle von `-O2` geprüft. Beide Varianten lieferten dieselben Summen.

| Prüfung | Resultat | Aussagegrenze |
| --- | --- | --- |
| Vorgeschlagene Freigabe und unveränderte Breitenwahl | 17.920 Kombinationen bestanden | Herkunft und sonstige Zulassungsbedingungen als Eingaben simuliert. Null im Prototyp delegiert an die alte Regel. |
| Originale Streifenplanung für neun Kontextgrößen | Bei 131.072 Zellen 4 bisherige bzw. 43 experimentelle Abschnitte. Vier ungültige Randformen abgewiesen. | Kein Nachweis für GPU-Unterstützung, Zeit oder Gesamt-VRAM. |
| Auswahl über eine untere Schranke | 30-mal dieselben geordneten IDs wie die vollständige CPU-Auswahl, 50-mal erwarteter Rückfall ohne Teilergebnis | 80 absichtlich auch ungünstige Fälle. Die Verteilung entspricht keiner Schätzung für reale Daten. Eigene CPU-Regel bei Gleichständen. |

**NOT_RUN** für Modellgewichte in den Prototypen, HIP-Kernel, Graph-Capture, Windows-Build, Studio-Einbindung, echte Aufrufweiterleitung und gepaarte Leistungsmessungen einer Test62-Engine. Test61 und die frühere CI-Historie bleiben unverändert.
