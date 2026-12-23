# Test63 Complete R1 · Nano auf der Radeon 8060S

23.12.2026 · [Start](START_HERE.md) · [Roadmap](ROADMAP.md) · [Zahlen](../verification/analysis63/field63r1.json) · [Prüfung der drei privaten Eingaben](../verification/test63/recovery/field.py)

Alle drei Prozesse kamen über die [bisherige Jinja-Fehlerstelle](FIELD63.md) hinaus. Der gemeinsame Server und der Complete-Starter melden dieselben Kennungen wie vor dem Austausch der Hostbibliothek. Die Zuordnung zu R1 folgt aus dem Testablauf. Ein individueller DLL-Hash ist in diesen Logs nicht enthalten.

## Kalter Bildlauf

- Ein Slot mit 262.144 Plätzen, Batch und Microbatch 2.048. Nano UD-Q4_K_XL mit separatem Q8_0-MTP-Kopf, F16-KV, Projektor. Temperatur 0,7, Top-k 0, Top-p 0,95, Min-p 0,01. Kein übernommener Präfix.
- 115.132 Positionen, davon 7.017 aus neun Bildabschnitten (7 × 857 und 2 × 509). Alle neun Bild-Callbacks mit Status 0. Die Positionszahl ist kleiner als die 134.073 aus [Test62](FIELD62.md). Identische Inhalte und eine bestimmte Ursache der Differenz sind nicht belegt.
- Gruppierter Prefill mit echtem Aufruf, 64 Zeilen, 4.096 Zellen, k=2.048. Letzter Fortschrittszähler 114.611 bei 1.053,75 Tokens/s. Nach weiteren 521 Positionen liegt ein Checkpoint bei 115.132 vor. Vom Start des Prompts bis zum ersten Draft vergehen rund 111,37 s, entsprechend ca. 1.034 Positionen/s einschließlich Nebenarbeit. Abschließende Promptstatistik und erfolgreiche Ausgabe fehlen.
- Der erste MTP-Schritt meldet den gepackten Indexer mit einer Zeile und 115.200 Zellen. Dann bricht `common_sampler_spec_draw_q` in `common/sampling.cpp` an `GGML_ASSERT(n > 0)` ab. Dort zählt n die endlichen Logits ab dem Anfang der Kandidatenliste. Der Aufrufer hat den ersten Eintrag bereits verwendet. Ein nicht endlicher erster Wert ist daher besonders plausibel. Welche Werte vorlagen, steht im Log nicht. Top-k 0 bedeutet hier keine zusätzliche Begrenzung.
- Kein Beleg für Speichermangel oder einen konkreten fehlerhaften Kernel. Ein Dispatch direkt vor dem Abbruch beweist keine Verursachung. Die numerische Integrität des Zielpfads bleibt zu prüfen. Den separaten Kopf, den letzten übergebenen Zustand, den Bildübergang und den Indexer bei derselben Geometrie in kontrollierten Vergleichen isolieren.

## Kurze Läufe nach dem Abbruch

Die drei Antworten haben jeweils 5.763 Promptpositionen, Temperatur 1, Top-k 0, Top-p 1, Min-p 0,01 und keine Präsenzstrafe. Kein neuer Bildabschnitt. Die zwei späteren Prozesse enden nach erfolgreicher Freigabe und Speicherung im Leerlauf. Welcher Clientmechanismus den Neustart oder das Abschalten ausgelöst hat, ist im Serverlog nicht festgelegt.

| Modus | Präfix | Neu | Generiert | Vorschläge | Annahmen | Prüfungen mit Vorschlag | Tokens/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Zielmodell allein | 0 | 5.763 | 291 | 0 | 0 | 0 | 30,22 |
| MTP | 2.048 | 3.715 | 406 | 825 | 130 | 275 | 24,02 |
| MTP | 5.763 | 0 | 339 | 684 | 110 | 228 | 24,04 |

Die Zielausgabe liegt in drei Fenstern zwischen 29,96 und 30,54 Tokens/s. Im dritten Prozess sind `owner=mtp`, separater Kopf, feste Breite 3 und `controller_denied` belegt. Über beide Antworten kamen 743 Folgetokens in 30,921 s, entsprechend 24,03 Tokens/s. Das sind hier rund 20,5 % weniger als bei reiner Zielausgabe. Unterschiedliche Präfixe und freie Ausgaben, keine wiederholten gepaarten Aufgaben. Ein direkter Vergleich mit [Gufo bei 115k](GUFO63.md) wäre irreführend.

- 240 von 1.509 vorgeschlagenen Tokens wurden angenommen (15,90 %). Die 503 Runden lieferten 329-mal null, 125-mal einen, 32-mal zwei und 17-mal drei Treffer. Die dritte Position wurde in 49 Runden erreicht und 17-mal angenommen. 17/503 beschreibt ihren Beitrag je Runde, 17/49 ihre bedingte Annahme.
- 1,477 Folgetokens pro Runde bei 61,47 ms. Um bei derselben Ausbeute 30,22 Tokens/s zu erreichen, dürfte eine Runde höchstens 48,88 ms dauern. Bei unveränderter Dauer wären 1,858 Folgetokens je Runde nötig. Das ist eine Budgetrechnung. Ob Kürzen tatsächlich hilft, erfordert Breiten 0/1/2/3 unter identischen Bedingungen.
- In den fünf protokollierten Zielgraphen mit vier Zeilen gilt `mask=8 compact=0 fused=0`. Bei k=2.048 erfordert die kompakte Route viermal 2.048 Zellen. Die sichtbaren Graphen liegen mit 5.888 oder 6.144 Zellen darunter. Kein Nachweis eines direkten Gather-Aufrufs. Die einzeiligen `off_or_veto`-Meldungen beantworten die Frage nach vier Zeilen nicht.

## GPU-Stichproben und nächste Versuche

Median der Zeitfenster auf dem GPU-Stream in ms. Zuordnung nach Zeilen und Knotenzahl, keine exakte Kopplung an einzelne Runden. Fusionen werden dem ersten Operator zugeordnet. Die Diagnose synchronisiert an Messpunkten. Keine Addition der Mediane zur gemessenen Rundenzeit.

| Form | Proben | Spanne | Dichte Produkte ohne Kopf | Experten | Kopf 262.144 × 3.072 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ziel allein, 1 × 1.485 Knoten | 4 | 31,24 | 18,23 | 4,76 | 3,70 |
| Verifikation, 4 Zeilen, 1.473 Knoten | 8 | 41,11 | 18,66 | 12,52 | 3,79 |
| Draft, eine Zeile, 50 Knoten | 6 | 4,66 | 0,44 | 0,17 | 3,82 |
| Draft, eine Zeile, 55 Knoten | 17 | 4,65 | 0,45 | 0,17 | 3,77 |

Der Ausgabekopf beansprucht rund vier Fünftel der beiden Draft-Stichproben. Bei der Verifikation steigt vor allem die Expertenzeit. Deshalb D1/H0 zuerst am Draft-Kopf prüfen und E0 mit tatsächlich vierzeiligen Expertenhistogrammen ergänzen. Die erfassten 23 Histogramme im MTP-Prozess haben je eine Zeile. Keine Aussage über die Expertenüberschneidung bei vier Zeilen. Zielkopf, Zielverteilung und Verifikation bleiben erhalten.

## R2-Schutz

[Änderung](../verification/test63/recovery/recovery.patch) im Nano-MTP-Treiber für einen Slot und einen Kopf. Rohlogits bzw. Backend-Liste vor dem Sampler und die geordneten Kandidaten vor Verwendung prüfen. Ungültige Vorschläge werden nicht gezogen. Bereits gültige Teile bleiben mit ihren zugehörigen Verteilungen für die normale Prüfung erhalten. Bei leerem Vorschlag übernimmt die reguläre Zielausgabe. Bis zum nächsten Antwortbeginn werden keine weiteren MTP-Vorschläge erzeugt. Die Zustandsfortschreibung des Draft-Kontexts läuft weiter. Die Geschwindigkeit kann deshalb von einem Start ganz ohne Draft abweichen.

`Q4R_MTP63R2 guard=1` bestätigt den Schutz. `pause=1` nennt Stufe, Fehlerklasse, Kandidatenzahl, Position, gültige Präfixlänge und eine Kontrolle des letzten übernommenen Zustands. Die ursprüngliche Quelle der ungültigen Werte bleibt offen. Der Schutz garantiert weder numerisch gültige Ziellogits noch eine Beschleunigung bei gültigen, aber wenig hilfreichen Vorschlägen.

## Kontrolle des Schutzes

[Windows-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51346861973) des ausgelieferten Servers mit einem [kleinen künstlichen GGUF](../verification/test63/recovery/fault.py). Nur die abschließende Norm des MTP-Kopfes erhielt NaN-Werte. Bei Temperaturen 0,7, 1,0 und 0 erzeugte derselbe Prozess jeweils 24 Tokens ohne ungültige Vorschläge. Alle drei Ausgaben stimmten tokenweise mit der Zielreferenz überein. Nach jeder neuen Anfrage löste der Schutz erneut aus. Die HTTP-Bereitschaft blieb erhalten. Diese Prüfung bildet die Fehlerklasse mit synthetischen Gewichten auf CPU nach. Die genaue Ursache auf dem Gerät mit separatem Kopf bleibt zu bestimmen.
