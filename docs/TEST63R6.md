# Test63 R6 · Die letzte Pixtral-Projektion auf der Radeon

[Anleitung](START_HERE.md) · [Prüfsumme](PORTABLE.md) · [R5-Feldprotokoll](FIELD63R5.md) · [Stand aller 49 Aufgaben](COVERAGE63R6.md)

## Warum der Bildchat stehen blieb

Im R5-Lauf sind die Eingaben der letzten FFN-Abwärtsprojektion bei Bild 3 noch endlich. Zwei der 20.447.232 Werte erreichen den Bereich, der bei Rundung auf IEEE binary16 überläuft. Das Maximum liegt bei 66.650. Danach sind 4.096 von 6.815.744 Ausgaben ungültig. Der nachgelagerte Projektor meldet erstmals in Zeile 413 genau 3.072 NaN. Der erste kritische Eingangspatch 1.634 gehört bei diesem Raster zu Zeile 413. Der zweite kritische GPU-Patch wurde in R5 nicht protokolliert. Patch 1.769 stammt aus der CPU-Kontrolle.

Die Meldungen `MMB_F16W` für zwei Indexergewichte setzen im [fixierten Quellstand](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/mmb.cu) den Zweiproduktmodus voraus. Der Hilfsaufruf prüft den globalen MMB-Schalter nicht. Die konkrete Kernelwahl der fehlerhaften Matrix ist damit offen. Ein F32-Tensor und der Wunsch nach F32-Akkumulation allein garantieren hier keine durchgehende F32-Rechnung.

Die [Überlaufprobe](../verification/test63/metrics/test_r6_split.py) bildet die Zerlegung in F16-Hauptteil und F16-Rest nach. Ab 65.520 kann bereits der erste Teil unendlich werden. Zwei große Aktivierungen an unterschiedlichen Patchpositionen beschädigen im Versuch jeweils alle 2.048 Ausgänge. Die direkte F32-Kontrolle bleibt endlich. Dies reproduziert das Fehlermuster und identifiziert einen konkreten riskanten Rechenweg. Der damalige Dispatch lässt sich rückwirkend nicht sicher feststellen.

## Was sich in der Engine ändert

Der [HIP-Guard](../verification/test63/r6/pixtral.cuh) verlangt die von R5 markierten Ausgaben für Aktivierung und Produkt, `ffn_out-29`, zusammenhängende F32-Matrizen, F32-Akkumulation, K 6.144, M 2.048 und mindestens zwei Patches. Der [Eingriff](../verification/test63/r6/stage_hip.py) überspringt für diese Operation die normale Fusionswahl und ruft vor MMB und dem allgemeinen BLAS-Override direkt die F32-Implementierung für SGEMM auf. Es gibt keine Sättigung der Bildwerte. `Q4R_PIXTRAL_F32_R6=0` ist der interne Gegenversuch. Für den Feldlauf bleibt der Standard aktiv.

R5-Bereichsschutz, Separatoren, CPU-Wiederholung vor Zielübergabe und Abbruch bei erneut ungültigem Projektor bleiben erhalten. Die Engine übergibt das Bild nur einmal an das Ziel. Der bestehende Zielschutz, der separate MTP-Kopf, die PP62-Vorwahl, INDEX63, GATHER63 und die bisherigen Diagnoseoptionen bleiben enthalten. Die jeweilige Freigabe und tatsächliche Ausführung hängen von Modell, Form und Einstellungen ab. Sampling, Kontext, GGUF, KV-Typen und Schemata bleiben unverändert.

Der [Server](../verification/test63/r6/stage_server.py) enthält einen separaten Versuch zur adaptiven Breite mit Q8_0-Kopf. Er bleibt standardmäßig aus. `Q4R_SPLIT_WIDTH63R6=1` fordert nur eine Prüfung der Zulassung an. Er verlangt unter anderem eindeutige Nano-Metadaten beider Modelle, eine NextN-Schicht im Kopf, einen Slot, MTP als einzige Methode, passende Grenzen, verfügbare Rollbacktiefe und die vorhandenen Profilprüfungen. Für kontrollierte Versuche gelten weiterhin die Schranken bei geänderten oder reproduzierbar gesetzten Parametern. Die neue Zulassung schaltet keine zusätzliche Kopierquelle ein.

## Was das Log beweisen kann

| Marker | Aussage |
| --- | --- |
| `Q4R_HIP63R6` | SGEMM übergeben oder im Graph erfasst, Patchzahl, Operanden, MMB-Eignung, Split-Wert und Vorhandensein eines BLAS-Overrides. Bei Wiederverwendung des Graphen kann die Meldung fehlen. |
| `Q4R_PIXTRAL63R5` | Ein- und Ausgangsgröße, Wertebereich, Anzahl ungültiger Werte. `first_patch` markiert eine F16-Überlaufgefahr, `first_nonfinite_patch` den ersten tatsächlich ungültigen Patch. |
| `Q4R_VISION63R4`, `Q4R_IMAGE57`, `Q4R_CARRY63R3` | Backend, Wiederholung, Zeilenzahl, Status und gemeinsamer Positionsstand. |
| `Q4R_SPAN63R6`, `Q4R_ROUND63` | Zeitfenster für Draft, Ziel, Übergabe und Verifikation. Runde null kennzeichnet Arbeit vor der Generation. |
| `Q4R_GRAPH63R6`, `Q4R_PRODUCT63R6`, `Q4R_GPU62` | Rücklesezeit, Geometrie, Anzahl und rohe Dauer. Die Zuordnung läuft über die gemeinsame Uhr. Asynchrone Arbeit kann außerhalb eines Hostfensters liegen. |
| `Q4R_EXPERT63` | Wiederverwendung nach Zeilen und Position im erfassten Graphen. Diese Position ist keine garantierte Schichtnummer. Die Auswertung verwirft lückenhafte Histogramme. |
| `Q4R_WIDTH63R6` | Getrennte Anzeige von erkanntem Paar, Anforderung und Zulassung. |

Im Diagnoseprofil wird je Zeilengruppe der erste geeignete Graph ausgelesen, danach jeder 64., ab 512 Zeilen jeder achte. Ab Probe 512 wird nur jede 64. Probe detailliert ausgegeben. Die Zeitmessung und die Prüfungen kosten selbst Zeit. Die [lokale Auswertung](../verification/test63/metrics/README.md) stuft sie als Beobachtungen ein.

## Abnahme auf gfx1151

1. Im frischen Prozess denselben Bildchat laden, neun Bilder und ein späteres Zusatzbild. Erwartet werden sieben Übergaben mit 857, zwei mit 509 und eine mit 91 Positionen. Zusammen 7.108. Der erste lange R5-Prompt hatte 113.322 neue Positionen. Das ist kein kalter 131.072-Test.
2. [Strukturprüfung](../verification/test63/metrics/vision_r6.py) für tatsächliche GPU-Übergabe, vollständige Werteprüfungen und überprüfte MTP-Positionen. Für den kritischen Fall muss `third_input_overflow` zusätzlich wahr sein. Das korrekte Bildverständnis ist separat zu bewerten. Eine erfolgreiche CPU-Wiederholung zählt als funktionierender Schutz und verfehlt das GPU-Ziel.
3. Entwicklerprüfung mit [synthetischen Matrizen](../verification/test63/r6/projection.py) auf der Radeon gegen dieselbe exakt darstellbare Referenz mit MMB aus und an. Die ungeschützte Variante liefert eine separate Beobachtung. Die Steuerung gilt nur für isolierte Testprozesse. Für den Studio-Test sind keine Hilfsprogramme erforderlich.
4. Zum Vergleich [Prefill](PREFILL63R6.md), [Generierung](DECODE63R6.md) und Diagnoseaufwand getrennt ausweisen. Danach die [Roadmap](ROADMAP.md) mit denselben Eingaben abarbeiten.

## Build und Gegenproben

[HIP und MTMD](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51405086081) · [Windows-Server](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51406496135) · [CPU-Referenzen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51410885784) · [Windows-Paket und Scans](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51410885721) · [Maschinenlesbarer Nachweis](../verification/analysis63/complete-r6.json)

- PASS für 109 Tests in acht Gruppen und die zusätzlichen C++-, Misch- und Headerprüfungen. Der C++-Test verwendet die eingefügten Zeit- und Zulassungsfunktionen mit simulierten Modellmetadaten.
- PASS für zwei Windows-CPU-Durchläufe mit K 6.144, M 2.048 und 3.328 Patches. Alle 6.815.744 Ergebnisse je Durchlauf sind bitgleich zur synthetischen F32-Referenz mit genau darstellbaren Faktoren. Die Eingaben enthalten positive und negative Grenzfälle.
- PASS für die Ausreißer an den Zeilen 3, 413 und 449 gegen R5. Die synthetische Bildkette über HTTP dekodiert zehn Bilder mit 7.108 Positionen und korrekter Textfolge. Das kleine Modell bleibt von der echten Nano-Breitenwahl ausgeschlossen.
- PASS für Fehler vor Zielübergabe, Rücknahme, separate Köpfe, Template, Werkzeuge, Unterbrechung sowie den synthetischen Vergleich mit R5 ohne Draft und mit Tiefe drei. Der erzwungene GPU-Fehler im Wiederholungstest verwendet ein simuliertes Backend.
- PASS für den Rückvergleich des heruntergeladenen ZIPs mit dem unabhängigen Zusammenbau. Alle 335 Inhalte stimmen überein. Unter 23 Windows-Binärdateien sind 4.324 interne Imports aufgelöst. Die 1.001, 1.123 und 10 bisherigen Exportnamen von Server, MTMD und HIP bleiben erhalten. Nur diese drei DLLs, Starttext und Manifest unterscheiden sich von R5. Die Prüfung deckt dynamisch geladene Abhängigkeiten nur teilweise ab.
- Defender und ClamAV meldeten beim identischen Archiv und den entpackten Dateien keinen Fund. Browserbewertung und spätere Signaturen können abweichen. Bei Warnung abbrechen.
- NOT_RUN für realen R6-Studio-Lauf, gfx1151-Parität, reale Bildqualität, Geschwindigkeit und gepaarten Gufo-Vergleich. Keine Freigabe als Leistungsgewinner.
