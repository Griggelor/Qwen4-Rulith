# Test54a und Test54b · Nano in der gemeinsamen Studio-Engine

[Prüfstand](STATUS.md) · [Paket und Prüfsummen](PORTABLE.md) · [Prefill im Detail](PREFILL54.md) · [Reproduktion](../verification/analysis54/README.md) · [Roadmap](ROADMAP.md)

Beide Versuche gehören zum selben Windows-x64-Bau für gfx1151. Ein Prozess ohne Test54-Schalter behält die Auswahl aus [Test53](TEST53.md). Die vier GGML-Bibliotheken werden zusammen mit den vier Modell- und Serverbibliotheken neu übersetzt. Die früheren Pakete, Bauvorschriften und Test53-Profile bleiben erhalten. Tests mit den tatsächlichen Flash-Next-, Muse- und Nano-Gewichten in Studio stehen aus.

## Nachweise vom 21. Dezember 2026

| Prüfung | Stand | Aussage |
| --- | --- | --- |
| [Windows-Vollbau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766448048) und [Paket](PORTABLE.md) | PASS | Vollständiges Studio-Archiv, acht neue DLLs, Launcher, Standardprofile, neun Test54-Profilfälle, Checkpoints, Batch und MTP |
| [Linux mit genauem Windows-Quellstand](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50769058726) | PASS | Planer, Masken, echte GGML-Referenzen, Kernelauszüge mit simulierten Gerätefunktionen sowie bisherige Kontrollen |
| [Windows-CPU](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766447946) und [isoliertes ONNX](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766448343) | PASS | Synthetische Server, zwei Flash-Drafter einzeln im CPU-Lader, 16 Kontrollläufe, 512 Tokens, Rückfall bei Abweichung |
| [Separate Geräteproben](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50767347866) | PASS für die Übersetzung | Drei Objektdateien, getrennt vom Lieferumfang |
| [Vergleich der sechs Pakete](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50772652598) | PASS auf CPU | Synthetische Muse- und Nano-Ausgaben, Nano F16 und Q8_0 mit und ohne MTP, neue Prefill-Schalter auf CPU |
| Radeon, NPU, Zielmodelle und Studio | NOT_RUN | Keine Aussage zu Durchsatz, Speichermaximum oder Geräteparität |

## Aktivierung

Vor dem Start des Studio-Prozesses setzt `Q4R_TEST54=1` die acht Schalter der ersten beiden Gruppen auf 1, wenn das bestehende Test53-Profil einen passenden lokalen Nano-Textlauf erkennt. Ein bereits gesetzter Einzelwert bleibt stehen. Einträge im Serverprotokoll mit `Q4R_PROFILE54` dokumentieren die Anforderung. Der Backend-Dispatch prüft separat die tatsächliche Form, Speichertypen und Gerätebedingungen. Für den ersten Vergleich mit Test53 alle individuellen Test54-Variablen entfernen und das Sammelprofil weglassen. Wer nur einen Pfad prüfen will, setzt ausschließlich dessen Variable.

`Q4R_TEST54=0` sperrt die Profilvorgaben und die beiden neuen Attention-Schalter. Ein direkt gesetzter anderer HIP-Einzelschalter kann unabhängig davon wirken. `Q4R_PROFILE=0`, `Q4R_TEST53=0` und `Q4R_COMPAT45=1` verhindern die automatische Wahl des Sammelprofils. Für einen vollständigen Rückfall alle Test54-Einzelschalter entfernen und den Prozess neu starten. Flash Next und Muse erhalten keine Test54-Vorgaben. Einzelne manuell gesetzte Kernelregler prüfen nur Formen. Bei solchen Versuchen Modelle in getrennten Prozessen betreiben.

| Test | Schalter mit Wert 1 | Tatsächlicher Umfang |
| --- | --- | --- |
| 54a | [Q4R_MTP_NORM54](DECODE54.md) | Zwei unabhängige MTP-Eingangsnormalisierungen mit 3.072 Werten in einem Start |
| 54a | [Q4R_NANO54_GDP](GDP54.md) | GDP-Ausgang bei ein bis vier Zeilen |
| 54a | [STRIX_NANO_ROUTER_RANK54](ROUTER54.md) | Auswahl von zehn aus 512 Experten bei ein bis acht Zeilen |
| 54a | [Q4R_NANO_SPARSE54](SPARSE54.md) | Vollständig leere Q8_1-Gruppen im passenden MXFP4-Down-Matvec überspringen |
| 54b | [Q4R_NANO_PREFILL54](PREFILL54.md) | Gebänderte direkte Attention auf ausgewählten F16- oder Q8_0-Cachezeilen |
| 54b | [Q4R_NANO_PRUNE54](PREFILL54.md) | Vollständig verdeckte Kacheln des Indexers überspringen |
| 54b | [Q4R_NANO_PAIR54](EXPERT54.md) | Gemeinsame Expertenarbeit für Up und Down bei 17 bis 2.048 Zeilen |
| 54b | [Q4R_NANO54_GDP_PREFILL](GDP54.md) | GDP-Ausgang bei fünf bis 32.768 Zeilen, auch für längere Verifikation |

### Zwei getrennte Versuche

- [Q4R_NANO_OVERLAP54](OVERLAP54.md) legt eine latente und eine gemeinsame Q8_0-Projektion auf zwei Streams. Nur für ein Token, passende Speicherbereiche und direkte Ausführung. Die Wartezeit des Hosts kann den Vorteil aufheben. Für die Diagnose Graphen deaktivieren. Die parallel gestarteten Projektionen sind ein Teil des Expertenpfads.
- [Q4R_NANO_SCREEN54_SHADOW](SCREEN54_SHADOW.md) prüft eine Kandidatenauswahl nach der vollständigen Berechnung des Q8_0-Ausgabekopfs. Zusätzlich ist `GGML_CUDA_DISABLE_GRAPHS=1` erforderlich. Die Logits für Sampling, Grammatik und API bleiben vollständig. Ein Überspringen der kompletten Ausgabeprojektion bleibt bis zum Nachweis einer sicheren Schranke für die tatsächliche GGML-Reihenfolge offen.

Beide Versuche sind vom Sammelprofil ausgenommen. `Q4R_NANO54_TRACE=1` protokolliert den Plan sowie direkte Attention- und Indexer-Aufrufe. `STRIX_NANO_ROUTER_RANK54_DEBUG=1` ergänzt die Router-Meldung. Die übrigen Kandidaten melden den ersten Start oder die erste Größenklasse. Beim Aufzeichnen eines Graphen belegt das Einreihen weder dessen Abschluss noch jede Wiedergabe. Die normale Messung erfolgt ohne diese Diagnoseoptionen.

## Abgrenzung zur Referenz

Die Untersuchung von [Gufo 2263](https://github.com/gufo-org/gufo/pull/2263) bezieht sich auf [360a72a1](https://github.com/gufo-org/gufo/tree/360a72a1462a43c08fa9a17caffe5874ece1e629/src/models/nemochonk_nano). Das Overlay nutzt eigene Implementierungen auf den vorhandenen Rulith- und GGML-Operatoren. Die Fusion des GDP-Ausgangs lässt die Rekurrenz unverändert. Eine einzelne geräteweite Fusion sämtlicher GDP-Schritte und der vollständige Ersatz des Ausgabekopfs sind keine freigegebenen Eigenschaften dieses Baus. Gufo-Zahlen gelten nicht als Messwerte für Rulith.

Für Flash Next bleiben EXL3-Lader, MTP, DFlash2 und Dualversuch erhalten. Muse behält die bisherigen Wörterbuch- und Draftverfahren. Die NPU-Zulassung und Gegenrechnung sind unverändert. Eine der synthetischen Muse-Projektionen wich auf CPU wie bei Test53 ab. Das Modell übernahm die native Referenz und die ausgegebenen Tokens blieben gleich. Eine reale NPU ist damit weiter ungeprüft.
