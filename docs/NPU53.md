# Test53 · Aufteilung einer Prefill-Projektion

[Änderungen an der Engine](../research/test53/engine.patch) · [Sitzung](ORT53.md) · [Scheduler-Test](../verification/test53/projection.cpp) · [Quantisierte Kontrollen](../verification/analysis53/encoded.cpp)

## Geräte und Zulassung

Das Windows-Paket läuft ohne NPU. Für die zusätzliche Arbeitsteilung muss bereits eine geeignete AMD-Laufzeit verfügbar und deren Bibliothek über `Q4R_ORT52_DLL` ausdrücklich als vertrauenswürdiger lokaler absoluter Pfad angegeben sein. Der Server lädt keine Laufzeit aus dem Netz. Er fordert Vitis AI an und verbietet das Ausweichen des Anbieters auf die CPU. Eine reine CPU-DLL reicht nicht. Eine erfolgreiche Registrierung sagt noch nichts über die Unterstützung der einzelnen FP32-Matrixmultiplikation. Die tatsächliche Gerätebelegung ist zusätzlich beim Anbieter zu prüfen.

| Einstellung | Verhalten |
| --- | --- |
| Kein Pfad oder kein passender Anbieter | Normaler Zielgraph. |
| Pfad vorhanden, `Q4R_NPU53` fehlt oder ist `auto` | Automatische, lokal begrenzte Erprobung nach numerischer Prüfung. |
| `Q4R_NPU53=probe` | Referenz und Gegenrechnung. Nach drei erfolgreichen Prüfungen endet diese Reihe ohne Aufteilung. |
| `Q4R_NPU53=0` | Test53-Aufteilung aus. |
| `Q4R_NPU52` ausdrücklich gesetzt | Vorrang der bisherigen [Test52-Semantik](GRAPH52.md), einschließlich der Null. |
| `Q4R_TEST53=0`, `Q4R_PROFILE=0`, `Q4R_PERF_AUTO=0` oder `Q4R_COMPAT45=1` | Keine neue Aufteilung. |

Der Eingriff ist auf eine normale Q- oder QKV-Projektion in Block 0 beschränkt. Zulässig sind Flash Next mit Breite 2.560 und 48 Stammschichten, Muse mit 6.656 und 52 Schichten oder Nano mit 3.072 und 41 Schichten. Text, ein Slot und eine eindeutige Sequenz, ein passendes GPU-Gerät, KQV-Offload, zusammenhängende Eingaben, lesbare Gewichtszeilen und eine unveränderte Standardmultiplikation sind erforderlich. MTP-Kontext, Training, LoRA, Pipeline-Parallelität, gemischte Eingaben, ersetzte Multiplikationen, rotierte EXL3-Pfade und NVFP4 bleiben außen vor. Die Eignung des DFlash2-Kopfes und der Projektion sind unabhängig.

Die Eingabebreite ist auf 16.384 beschränkt. Der Microbatch hat 16 bis 512 Zeilen in Vielfachen von acht und insgesamt höchstens 4.194.304 Eingabewerte. Die Ausgabe hat 96 bis 32.768 Spalten. Die Sitzungen arbeiten mit gleich großen Blöcken zu 8, 16 oder 32 Zeilen. Bei größeren tatsächlich verarbeiteten Microbatches läuft die normale GPU-Rechnung. Es gibt keine automatische Änderung der Batch- oder Kontextgröße.

## Ablauf

1. **Referenz** misst drei vollständige Graphen mit Synchronisation. Der erste Lauf zählt als Aufwärmung. Die kleinere der beiden übrigen Zeiten dient als konservativer Vergleich.
2. **Prüfung** behält die vollständige Ausgabe. Für alle Zeilen berechnet die NPU die ersten 64 Spalten. Die GPU berechnet auch den späteren Rest und den vorgesehenen Ersatzblock. Beide Teilbereiche sowie das NPU-Ergebnis müssen in drei aufeinanderfolgenden Prüfungen endlich und bitgleich mit der jeweiligen Referenz sein. Bereits ein Fehler sperrt diese Konfiguration.
3. **Aufteilung** startet die Arbeit mit einer eigenen Eingabekopie asynchron. Der normale Graph berechnet nur die restlichen Spalten. Ein zweiter Knoten wartet auf den Auftrag und die Engine setzt die Spalten wieder zusammen. Der vollständige GPU-MatMul ist in diesem Graphen nicht erreichbar. Tatsächliche zeitliche Überlappung hängt von den Backends ab. Transfers und Synchronisation können den Vorteil übersteigen.
4. **Regelung** vergleicht die geglättete Graphdauer mit der Referenz. Das Gewicht der neuesten Messung ist 25 Prozent. Drei aufeinanderfolgende Werte ohne mindestens zwei Prozent Zeitvorteil beenden den Versuch. Nach mindestens vier Aufteilungen mit zuletzt mehr als zehn Prozent geglättetem Vorteil kann die Breite einmalig auf 128 Spalten wachsen, sofern die gesamte Breite mindestens 192 ist. Vor deren Nutzung folgen drei neue Prüfungen. Nach 16 Aufteilungen auf einer Breite werden Referenz und Prüfung erneuert.
5. **Ausfall** während der Aufteilung führt zur Nachberechnung der fehlenden Spalten auf einer separaten Instanz desselben nativen Geräts mit der ursprünglichen Gewichtskodierung. Ein zweites Versagen dieser Wiederherstellung ist fatal. Der Server darf keine unvollständige Ausgabe weiterreichen. Bei einer Abweichung im Prüfmodus liegt das vollständige Ergebnis bereits vor.

Der Zustand gehört zum jeweiligen Graph-Ergebnis. Geräte-, Gewichtsobjekt-, Zeilen- oder Ausgabeanzahlwechsel verwerfen ihn beim Aufbau der nächsten geeigneten Projektion. Es gibt keinen dauerhaften Vertrauensstatus und keine Übertragung auf andere Modelle. Ein Zustandswechsel verhindert die Wiederverwendung einer veralteten Graphform. Die Gewichte des Modellobjekts gelten während seiner Laufzeit als unveränderlich. Die erste Übergabe übernimmt und dequantisiert nur die benötigten Gewichtszeilen. Ein gespeicherter Eingabebereich und ein offener Auftrag sind an die Lebensdauer dieses Zustands gebunden.

## Aussagekraft und Nachweis

`Q4R_NPU53_PROVIDER` meldet die Registrierung. `Q4R_NPU53_GRAPH` benennt Phase, Zeilen, Spalten, Sitzungswiederverwendung, nächstes Ziel und Zeiten in Mikrosekunden. `exact=1` ist ein bestandener Vergleich, `0` ein fehlgeschlagener, `-1` bedeutet hier ohne Vergleich. `Q4R_NPU53_RECOVER` zeigt den Versuch der nativen Nachberechnung. `prepare_us` umfasst die Vorbereitung im Startknoten, `worker_us` den Auftrag und `wait_us` die Restwartezeit. Diese Zeiten können sich überlappen. `graph_us` umfasst den synchronisierten Modellgraphen einschließlich Transfers im Graphen. Tokenisierung, Graphaufbau, Zuteilung und komplette Antwortzeit liegen außerhalb. Die Vergleiche sind Heuristiken, weil sich auch die Kontextbelegung ändern kann.

Ein endliches, aber falsches Ergebnis in einer Aufteilungsrunde wird ohne laufende Gegenrechnung möglicherweise nicht bemerkt. Prüfungen späterer Runden können vorherige Ausgaben nicht korrigieren. Für den Geräteversuch zuerst `probe` mit identischen Eingaben und einem unabhängigen GPU-Lauf einsetzen, danach automatische Aufteilung gegen vollständige Greedy-Ausgabe, Fortsetzung, Endzeit und Speicher messen. Auch die Teilung muss tatsächlich im Protokoll auftauchen. Bei geänderten Gewichten, Quantisierung oder Treibern neu prüfen. [Eingaben](CASES52.md) und [Benchmarkprotokoll](BENCHMARK_PROTOCOL.md) bleiben verbindlich. Ein CPU-Test liefert keine NPU-Leistungszahl.
