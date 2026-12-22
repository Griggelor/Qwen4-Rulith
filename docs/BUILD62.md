# Test62 · Nano in Unsloth Studio

[Pakete und Prüfsummen](PORTABLE.md) · [Prüfstatus](STATUS.md) · [Prüfungen](../verification/test62/engine/README.md) · [Roadmap](ROADMAP.md) · [Auswirkungsanalyse vor dem Bau](PLAN62.md)

## Was zuerst ausprobieren

Ziel ist ein verlässlicher Nano-Agent auf der Radeon 8060S. Die beiden Test61-Logs zeigen einen Slot, 2.048er Batch und Microbatch, F16-KV, aktive Flash Attention, eingebettetes MTP, Projektor und zwei gesetzte Draft-Tabellen. Diese Kombination begründet die Auswahl der Versuche. Die [erste Feldserie](FIELD62.md) bestätigt den aktiven PP-Pfad und die adaptive Variante in getrennten Läufen. Nano-PP ist für lange Chats der aussichtsreichste weitere Versuch.

1. Das Studio-Vergleichspaket in ein eigenes Verzeichnis entpacken, einschließlich der inneren ZIP. In Studio `hip` auswählen, `.kpack` direkt daneben belassen. Modell, Projektor, Sampler, Bildhistorie und KV-Formate beibehalten. Kein Skript und keine zusätzliche Installation.
2. Zuerst eine kurze Kontrollantwort. Dann im frisch gestarteten Server denselben langen Chat ab derselben Stelle laden. Auf mehrere hundert normale Ausgabetokens, intakte Antwort und korrektes Bildverständnis achten. Reine Text-, Bild- und Werkzeugläufe separat führen.
3. Jeweils nur das Paket wechseln. Für den kalten Aufbau zuerst Standard gegen PP prüfen. Dann für die Ausgabe Standard gegen MTP. Bei einem Fehler zurück zum Standard oder zum [vorigen Paket](BUILD61.md). Für harte Freigaben mindestens drei wechselnde Paare mit gleichem Leistungsprofil, Netzbetrieb und vergleichbarer Temperatur. Noch keine produktiven Schreiboperationen als Benchmark.
4. Eine Variante zählt nur mit passendem Nachweis aus dem letzten Serverprozess. Ein Log mit dem Startmarker allein ist kein Ausführungsbeleg. Bei fremden Umgebungswerten zuerst die wirksame Konfiguration vergleichen.

| Variante | Eigener Eingriff | Ausführungsnachweis |
| --- | --- | --- |
| Test62-Studio | Gemeinsame Änderungen, keine Vorwahl eines Versuchs | `Q4R_TEST62` mit der in [PORTABLE](PORTABLE.md) genannten Build-ID. `Q4R_MTP62 dense=1` belegt die Zeilenkopie. |
| Test62-Nano-PP | Fordert ausschließlich `Q4R_NANO_PREFILL62=1` an | `Q4R_VARIANT62 profile=PP` und `Q4R_NANO_PREFILL62 dispatch=1`. Dieser zweite Marker ist der erste erfolgreiche Eintritt in den HIP-Dispatch. Er belegt weder alle Schichten noch die numerische Parität. |
| Test62-Nano-MTP | Fordert ausschließlich `Q4R_NANO_TABLE62=1` an | `Q4R_VARIANT62 profile=MTP`, `Q4R_NANO62` mit `active=1`, Modellvorschläge und wirksame Breiten prüfen. MTP war schon in Test61 aktiv. Neu ist die Erlaubnis zur Anpassung unter den Tabellenlimits. |

Die beiden Zusatzausgaben verwenden denselben Server und dieselben acht neu kompilierten DLLs wie die Vergleichsausgabe. Der jeweilige Einstiegspunkt setzt genau eine bisher ungesetzte Variable für den gestarteten Prozessbaum. Die geprüfte Test26-Profilsteuerung, die ursprüngliche Windows-Befehlszeile, die Prozessverwaltung und `q4r-pathfix.exe` bleiben erhalten. `set=0` bedeutet keine Änderung, `requested=1` ist die wirksame Anforderung vor den Engine-Prüfungen. Kein globaler Eintrag in Windows. `Q4R_TEST62=0` nimmt die neuen Eingriffe zurück. Ein komplettes Test61-Paket bleibt die Referenz für einen binären Rückvergleich.

## Was geändert wurde

### Prefill

Für geeignete Nano-MQA-Schichten berechnet der Server Scores und die zugehörigen Top-k-IDs für mehrere kleinere Attention-Abschnitte gemeinsam. Jeder Abschnitt liest seinen Ausschnitt aus demselben ID-Tensor. Die Sichtbarkeit jeder ausgewählten Position kommt aus der echten Maske. Auch bei weniger als 2.048 sichtbaren Zellen bleiben gesperrte Positionen gesperrt. Lehnt das Gerät den direkten Gather ab, wird die bisherige maskierte Berechnung aufgebaut.

| 2.048 Zeilen, 131.072 Zellen, K=2.048, 16 Query-Köpfe | Indexer | Attention | Einordnung |
| --- | ---: | ---: | --- |
| Bisheriger Maskenplan | 4 | 4 | 512 Zeilen pro Abschnitt, anderer Rechenweg |
| Früherer Gather-Versuch `Q4R_NANO_PREFILL60=1` | 43 | 43 | 48 Zeilen je Abschnitt bis auf den Rest |
| Test62-Nano-PP | 16 | 32 | 128 Zeilen für den Indexer, 64 für Attention |

Gezählt werden geplante Graphabschnitte je Schicht. Die Anzahl physischer GPU-Kernel und die Dauer sind offen. Die Schätzung beträgt 174.063.616 Byte je Gruppe bei 192 MiB Planungsgrenze. Sie berücksichtigt Scorewerte, IDs, gleichzeitig benötigte Masken und lokale Hilfsdaten. Zwischenstände benachbarter Graphknoten, Modell, KV, Graphreservierung und Backend-Arbeitsbereiche können zusätzlich Speicher benötigen. Eine erste Kalkulation mit elf Gruppen unterschätzte die Masken des Rückfalls.

Zulässig sind einzelne Sequenzen, echtes GPU-Offloading der Attention, F16 für beide KV-Bänke, ein KV-Kopf mit Dimension 256, korrekte Strides und Ausrichtung sowie ein passender Flash-Attention-Pfad. Ältere explizite Vetos bleiben wirksam. Kein Abschneiden des Verlaufs, keine Änderung der Bilder, Quantisierung oder Zahl gewählter Zellen. `Q4R_NANO60_TRACE=1` zeigt zusätzlich Plan, Graph und Rückfall. Diese ausführliche Diagnose bleibt beim Leistungsvergleich aus.

### Generierung

- Der eingebettete Nano-MTP-Kopf darf bei 2 bis 64 dichten Zeilen aus einem einzigen Slot die bereits synchronisierten Zielwerte in einem Block kopieren. Der letzte Zeiger muss zur Adresse im zusammenhängenden Puffer passen. Andernfalls bleibt der Einzelabruf. `Q4R_NANO_ROWS62=0` deaktiviert die Abkürzung.
- Der freigegebene Nano-Regler darf unter der bestehenden Rücksetzprüfung überflüssige Sampler-Kopien vermeiden. `Q4R_NANO_CLONE62=0` nimmt die neue Anforderung zurück. Ein explizites `Q4R_SKIP_SAMPLER_CLONE` bleibt vorrangig. Die Zähler `clone_kept` und `clone_skipped` zeigen die Entscheidung. Bereits ältere Profilpfade können ebenfalls Kopien vermeiden.
- Bei unbekannter Herkunft der Tabellen bleibt die Automatik im Standard gesperrt. `unknown_table_shadow` ist eine Sperrmeldung. Das MTP-Paket lässt den Regler unter den vorhandenen Limits arbeiten. QScale bleibt ein Veto. Andere Obergrenzen ergeben sich aus Initialisierung, Anfrage, Laufzeit, Tabelle und Restbudget. Die neue Regel erlaubt bis zu drei Modellvorschläge. Kopiervorschläge sind separat zu betrachten. Veränderte Laufzeitgrenzen, Replay und auffällige Wiederholungen sollen das Lernen nicht verfälschen.
- `Q4R_NANO62 decision` und `execution` sind auf die ersten 32 Beispiele je Kategorie begrenzt. Ein Vorschlag kann kürzer als angefordert sein. Für den gesamten Lauf die Abschlusszähler und Breitenstatistiken verwenden. `Q4R_NANO_ROWS62` und `Q4R_NANO_CLONE62` betreffen verschiedene Kopien.

### Werkzeug- und Bildverläufe

Die serverseitige Abschlussprüfung aus [Test61](BUILD61.md) bleibt aktiv. Bei einer abgewiesenen Folge von Assistentennachrichten meldet `Q4R_HTTP62` die Route, den Grund und die Nachrichtenanzahl. Keine Argumente oder Nutzdaten in diesem Marker. Der Server fasst Nachrichten nicht eigenmächtig zusammen. Die aus [Studio #24800](https://github.com/unslothai/unsloth/pull/24800) abgeleitete Gegenprobe prüft die Budgetanfrage separat von Chat-Generierung und Responses-Konvertierung. Ein HTTP 400 bei der Platzschätzung belegt keine fehlgeschlagene Speicherung. Ebenso belegt ein freigegebener Tool Call allein keine Speicherung. Maßgeblich sind Ziel, zurückgelesener Inhalt, unveränderte Metadaten und genau eine Wirkung.

Flash Next erhält über den gemeinsamen Bildpfad `Q4R_IMAGE62`. Die Zeit im Callback für die spekulative Nachführung ist bereits in der Bildverarbeitung enthalten und wird nicht erneut addiert. Es ist Hostzeit ohne zusätzliche Synchronisation. Keine Umstellung von Bildverarbeitung, Draft-Modell oder Flash-Profil. Muse bleibt zurückgestellt.

## Getrennte Diagnosen für die Entwicklung

| Schalter | Verwendung und Abbruchkriterium |
| --- | --- |
| `Q4R_GPU62=1` oder `2` | Bereits vorhandene GPU-Zeitstempel pro Dispatch. Modus 1 wählt Graphen ab 512 Zeilen im ersten Knoten, Modus 2 jede 64. passende Ausführung unter 64 Zeilen. Das erste Tensorformat ist nur ein Näherungswert für die Phase. `STRIX_GPU_TIMELINE` hat Vorrang. |
| `Q4R_NANO_FENCE62=1` | Ab 512 Zeilen Wartezeiten am Ziel und nach dem MTP-Auftrag getrennt messen. Kein Geschwindigkeitslauf. `get_us` und `draft_submit_us` enthalten Hostarbeit. `copy_us` enthält auch die umgebende Verwaltung. |
| `Q4R_NANO_TOPK62=2` und `GGML_CUDA_DISABLE_GRAPHS=1` | Entwicklungsprobe für geordnete IDs auf der GPU. Vergleicht jede gewählte Zeile gegen den bestehenden Radixpfad. Bei einer Abweichung wird das Referenzergebnis zurückkopiert, der Versuch für den Prozess gesperrt und der Lauf verworfen. Ohne abgeschaltete Graphen Rückfall. |
| `Q4R_NANO_TOPK62=1` | Ungeprüfte Zeitvariante erst nach erfolgreicher Geräteparität verwenden. In keinem Paket vorgewählt. |

Der geordnete Top-k-Vergleich mit abgeschalteten Graphen gehört in einen separaten Entwicklungsprozess. Das ausgelieferte Profil `auto-mtp` verweigert widersprechende Graphvorgaben bereits im Profilstarter. Für die drei Studio-Pakete diesen Schalter ungesetzt lassen.

Die GPU-Zeitstempel unterbrechen den normalen Ablauf. Kategorien werden dem ersten Operator einer Fusion zugerechnet. Die Messung verwendet die Zeitbasis des eingebauten Backends, meldet den Markeraufwand separat und ist auf den beobachteten Stream beschränkt. Keine Addition mit CPU-Zeit, keine Bewertung von unvollständigen oder rückläufigen Stichproben. Bei aktivierter GPU-Diagnose nur einen Prozess und einen Slot messen.

Im neuen Top-k-Versuch bildet jeder der 1.024 Threads den zweitgrößten geordneten Schlüssel seiner Spalten. Das Minimum dieser 1.024 Werte ist eine garantierte untere Schranke für Platz 2.048. Nur strikt kleinere Schlüssel entfallen. Gleichstände bleiben erhalten. Dies gilt für die interne ganzzahlige Ordnung einschließlich der vorhandenen Sentinel-Regel. Beschränkt auf markierte Nano-Indexer, 32er Wellen, RDNA 3.5 und 65.536 bis 131.072 Spalten. Der Versuch spart keine FP32-Scorematrix. Das Verfahren kann bei ungünstigen Verteilungen auch zusätzliche Zeit kosten.

[Referenzvergleich und nächste Schritte](STRIX62.md) · [Messprotokoll](BENCHMARK_PROTOCOL.md)
