# Test63 · Prüfstand vom 23.12.2026

[Anwendung und Grenzen](../../docs/BUILD63.md) · [SHA-256 und Pakete](../../docs/PORTABLE.md) · [Messmatrix](metrics/matrix.json) · [Auswerter für lokale Serverlogs](metrics/README.md)

## R2 · Feldfehler und offene Firefox-Warnung

[Gerätebefund](../../docs/FIELD63R2.md) · [Prüfer für zwei private R2-Logs](../analysis63/field63r2.py) · [Messwerte](../analysis63/field63r2.json)

[Stand der Untersuchung](../../docs/STATUS.md) · [Windows-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51346861973) · [Paketnachweis](../analysis63/complete-r2.json) · [R1 im Feld](../../docs/FIELD63R1.md)

R2 besteht [neun Präfixfälle und ungültige Zahlenwerte](recovery/unit.py) sowie den [HTTP-Test mit defektem MTP-Kopf](recovery/fault.py). Drei vollständige Antworten mit je 24 Tokens wie die Zielreferenz. Die bisherigen Vorlagen-, Werkzeug-, Einstellungs-, Präfix- und Rollbackprüfungen liefen erneut durch. Gegenüber R1 unterscheiden sich nach dem Download nur die Startdatei, die Hostbibliothek und das Manifest. Keine Gerätequalifikation.

## R1 vor dem Fehler beim ersten MTP-Vorschlag

[Test63-Nano-Complete-R1](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51342436724/artifacts/17667695504) · [Windows-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51342436724) · [Paketnachweis](../analysis63/complete-r1.json) · [Feldfehler](../../docs/FIELD63.md)

R1 prüft die [eingebettete Vorlage](template/regression.py) gegen Originalfehler und geklammerten Kontrollfall. Drei Betriebsarten mit je drei identischen Promptvergleichen und einer HTTP-Generierung, arithmetische Fälle und ungültiger Operator bestanden. Weitere 148 Werkzeugfälle mit expliziter öffentlicher Vorlage, [Vorwahl und Tokenfolgen](template/controls.py), CPU-Smoke und Nano-Rollback bestanden. Nach erneutem Download alle 335 Dateien geprüft. Nur Startanleitung, Manifest und llama-common.dll geändert. Keine Gerätequalifikation.

## Erste Ausgabe vor der Reparatur

[Test63-Nano-Complete](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51333832629/artifacts/17663690541) · [Windows-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51333832629) · [Paketnachweis](../analysis63/complete.json) · [Starter](complete/main.cpp)

| Status | Complete | Ergebnis |
| --- | --- | --- |
| PASS | Vergleich gegen das archivierte Studio | Kaltstart, Präfixnutzung und kalte Neuberechnung mit gleichen synthetischen Tokenfolgen. Zehn Vorwahlen, geerbte Werte, Einzelvetos und beide Hauptschalter getestet |
| PASS | Werkzeugkontrollen am Complete-Starter | Vier Vorschauen, 20 isolierte Speicherungen, 16 Übertragungsprüfungen und 108 gezielte Unterbrechungen. Die synthetische HTTP-Prüfung deaktiviert die Profilautomatik |
| PASS | [CPU und Auswertung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51334054622) | 53 Python-Tests, davon 16 zum Auswerter und zur Paarprüfung. Complete bleibt immer ein Diagnoselauf |
| PASS | Heruntergeladenes ZIP | Eine Ebene, 335 Dateien einschließlich beider Kernelpakete. Alle acht DLLs bytegleich. Identität des Manifests und des Starters gegen den Baunachweis abgeglichen |
| NOT_RUN | Geräteprüfung | Reale gemeinsame Aktivierung, Qualität, GPU-Zeiten, Auslagerung und Gufo-Vergleich bleiben offen |

## Ausgeführte Kontrollen der ursprünglichen Test63-Basis

| Status | Prüfung | Ergebnis und Grenze |
| --- | --- | --- |
| PASS | [Test62 neu rekonstruiert](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51317366202) und [Test63-Quellkette](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51319050056) | 152 ursprüngliche und 153 aktuelle Hashwerte. Neun geänderte Dateien, ein neuer Header. Keine Änderung der früheren Rezepte |
| PASS | [Linux-Hostprüfungen und GGML-CPU](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51321260310) | Windows-Diff auf gepinntem Upstream, Schutzregeln von Test52–62, reale GGML-Sichten. 8.192 Zellen mit 919.552 geordneten IDs und 3.678.208 Maskeneinträgen, 131.072 Zellen mit 272.384 IDs und 17.432.576 Maskeneinträgen. Der Vergleich prüft die GGML-Referenz |
| PASS | [49 Python-Tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51321733173) | Kopf 10, Experten 4, Auswahl 6, Messung 12, PP-Planer 5, Zustand und Mock 8, F0 2, Kachel 2. Dazu C++-Textvergleich unter UBSan, Python-Patchanker und rationale Verteilung |
| PASS | [D0](sampling/README.md) | Vier Originalfunktionen aus dem rekonstruierten Quellstand. Synthetische Ziehungen, Filterfolge, Delta-q, Korrektur, disjunkte Massen, Seed-Wiederholung und Gegenbeispiel mit doppelter ID |
| FAIL | [D1/H0 · Teilspalten](head/README.md) | Synthetischer Kopf 262.144 × 3.072, 1.536 Vorzeichenspalten, Maximum bei 1.024 und 2.048 Kandidaten verfehlt. Vollständige Gitter treffen in diesem einen Fall. Exaktes Nachrechnen der Liste genügt nicht zum Erhalt der Zielverteilung |
| PASS | [F0-Metadaten](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51319241185) | [81 Formen und Offsets](f0/README.md), BF16, fünf Blöcke, externe Sollprüfsumme. Kein vollständiger Gewichtshash vor Ort |
| PASS | [Windows-Einlass und Trace](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51321733372) | Kleine, nur für die CPU-Zulassung angepasste Testkopie mit Projektor. Tabellenbreiten, QScale, Rücknahme, Aus-Zustand und Veto. Ein beobachteter Lauf mit 96 Tokens, 176 Vorschlägen, fünf akzeptiert, 89 Verifikationen und einem direkten Schritt. Phasen 0–4 und vier Schattenmeldungen. Modell- und Gerätetimings unzulässig |
| PASS | [Windows-CPU, Jinja und HTTP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51321733201) | 24 native Fälle je Tiefe 0 und 3. 148 kontrollierte Aufrufe mit vier Vorschauen, 20 isolierten Speicherungen, 16 Transportprüfungen und 108 gezielten Unterbrechungen. Fünf MCP-Fälle mit Neustart und Rücklesen. Logitvergleich, PNG, Präfix, erneutes Bild, 7.225/7.359 Textpositionen, 130.000 synthetische Textpositionen plus zwölf Ausgaben und kurzer Folgefall. Keine 131.072er Gerätequalifikation |
| PASS | [Windows HIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51318714682) | Auslieferungsbau mit ROCm 10.2.0a20260925, acht neue DLLs, Prüfung des entpackten Pakets, Profile, Nano-Rollback, Batch, Cache, Prozessneustart und zwei Sequenzzustände. Lokal alle 335 Einträge einschließlich Manifest, 23 PE-Dateien und 4.318 lokale Importverweise erneut geprüft |
| PASS | [Statische Prüfung der HIP-DLL](../analysis63/INDEX_ISA.md) | 32 bzw. acht ausgerichtete WMMA-Fundstellen je Funktion. LDS 16.644 → 4.096 Byte. VGPR bei F16 134 → 177, bei F32 207 → 166. Keine vollständige Disassemblierung und keine Laufzeitmessung |
| PASS | [Unabhängiger Archiv- und Variantenvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737134) | Standard erneut heruntergeladen, sechs neue Starter mit Einzelveto und beiden Hauptschaltern geprüft. Je Variante nur drei geänderte Dateien. Sieben entpackte Pakete mit denselben synthetischen Tokenfolgen bei Kaltstart, Präfixnutzung und Neuberechnung. Zusätzlich 148 kontrollierte HTTP-Aufrufe über den Duo-Starter mit deaktivierter Profilautomatik. Keine HIP-Ausführung des kleinen CPU-Modells |
| PASS | [IndexCheck](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737294) | Exportprüfung und zwei CPU-Kontrollen aus dem fertigen Archiv. Die 92 Gerätefälle wurden nicht ausgeführt |
| NOT_RUN | Windows Studio, reale Gewichte und AMD Radeon 8060S | Keine GPU-Parität, keine reale Speicher- oder Leistungsmessung, kein bestätigter Gufo-Vergleich, keine geprüfte produktive Werkzeugwirkung |
| BLOCKED | Aktive Mischkette, neuer Sampler, externe Gewichte und allgemeine Freigabe | Fehlende Geräte-, Zustands-, Lizenz- und Verteilungsnachweise. Keine produktiven Schreibversuche |

## Reproduzieren

Die [native CI](../../.github/workflows/test63.yml) führt alle vorherigen Stufen bis Test62 und anschließend [stage.py](../../research/test63/stage.py) aus. Verbindlich sind [engine.patch](../../research/test63/engine.patch) und [expected.json](../../research/test63/expected.json). Die kleineren Patch-Skripte dokumentieren isolierte Entwicklungen und werden nicht zusätzlich angewandt. Die gepinnte Distribution, der Engine-Commit und das unveränderte Studio-Grundpaket bleiben erhalten. [Native DLL-Hashwerte](../analysis63/native.json) · [GitHub-Eingaben](../analysis63/artifacts.json) · [Archivprüfung](../analysis63/archive.py) · [Starter](variants/pack.py).

Die getrennten Workflows für [CPU](../../.github/workflows/test63-cpu.yml), [Host](../../.github/workflows/test63-host.yml), [Werkzeuge und lange Kontexte](../../.github/workflows/test63-final.yml) und [Zulassung](../../.github/workflows/test63-admission.yml) verwenden Wegwerfverzeichnisse. Die synthetische Zulassung und der HTTP-Testleser gelangen nicht in die portablen Archive. Die [Paketprüfung](../../.github/workflows/test63-audit.yml) arbeitet mit einem neu heruntergeladenen, bereits gebauten ZIP und gleicht alle acht DLLs gegen den gesonderten Nachweis desselben Laufs ab. Der [Geräteprüfer](device/README.md) hat ein eigenes Archiv.

Für die numerischen Tests ab Python 3.11 mit NumPy 2.2.6 im Projektwurzelverzeichnis ausführen.

```bash
set -eu
for unit in head experts index metrics prefill replay f0 tiles
do
    python3 -m unittest discover -s verification/test63/$unit
done
python3 verification/test63/mix/test_apply.py
python3 verification/test63/mix/test_oracle.py
python3 verification/test63/metrics/analyze.py field62 verification/analysis62/field62.json
python3 verification/test63/f0/check.py
```

[R2, R4, R5 und L4](replay/README.md) · [Kachelvergleich](tiles/README.md) · [Textvergleich](mix/README.md) · [P3-Planer](prefill/README.md). Rohdaten, lokale Dateinamen, Nachrichtenverläufe und Gewichte bleiben privat.
