# Test63 · Prüfstand vom 23.12.2026

[Anwendung und Grenzen](../../docs/BUILD63.md) · [SHA-256 und Pakete](../../docs/PORTABLE.md) · [Messmatrix](metrics/matrix.json) · [Auswerter für lokale Serverlogs](metrics/README.md)

## R6 · F32-Projektion und Zeitfenster

[HIP und MTMD](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51405086081) · [Windows-Server](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51406496135) · [CPU-Referenzen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51410885784) · [Windows-Paket und Scans](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51410885721) · [Ergebnisse](../../docs/TEST63R6.md) · [Paketdaten](../analysis63/complete-r6.json)

Die [Bauprüfung](r6/package.py) bindet das ursprüngliche R5-Archiv und die beiden nativen Eingaben an ihre Workflow-Läufe und Hashes. [Projektion](r6/projection.py) prüft die volle Matrix auf Windows-CPU. [HTTP-Test](r6/chain.py) prüft Struktur und Status der Bildfolge sowie den anschließenden Textbetrieb. Die Bildinhalte beurteilt der Feldtest. Die Radeon-Prüfung ist eine getrennte Entwicklerkontrolle auf einer geeigneten Maschine mit entpacktem Archiv. Für Studio reicht der [normale Start](../../docs/START_HERE.md).

```powershell
py -3 verification/test63/r6/projection.py Complete/hip hip
```

Der Befehl erzeugt ausschließlich synthetische Werte und vergleicht zwei geschützte Durchläufe je MMB-Einstellung mit F32. Ein dritter Kindprozess erfasst den ungeschützten Kontrollpfad. Die Änderung der Umgebung gilt nur für die Kindprozesse. [Lokale Messwerkzeuge](metrics/README.md) trennen Form, Zeilen, Expertenposition, Zeitfenster und Medien.

## R5 · Pixtral auf Windows

[Gerätelauf R4](../../docs/FIELD63R4.md) · [Bereichsschutz und Grenzen](../../docs/TEST63R5.md) · [Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51391739180) · [Artefaktdaten](../analysis63/complete-r5.json)

| Ergebnis | Nachweis |
|---|---|
| PASS | [59 Tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51391290001) in acht Gruppen einschließlich 22 Auswertetests. |
| PASS | [Unverändertes R4](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51390260396) mit endlichen Eingangsdaten. Die [Testbilder](r5/overflow_http.py) platzieren einen Ausreißer an Index 3 oder 449. Jeweils genau diese Zeile hat 128 NaN. Mit denselben als F32 gespeicherten Werten sind alle Zeilen endlich. |
| PASS | R5 meldet in beiden Fällen jeweils 256 Überlaufkandidaten bei einem Spitzenbetrag von 147.455,609 vor und null nach der letzten FFN-Abwärtsmatrix. Je 109.696 Bildwerte ohne absolute Abweichung zur F32-Kontrolle. Dasselbe Ergebnis beim Vergleich des kleinen Kontrollsignals mit R4. |
| PASS | [Neun Bilder](r5/chain.py) in einer Anfrage. R4 bricht nach zwei erfolgreichen Bildern an Index 449 des dritten Bildes ab. R5 verarbeitet 7 × 857 und 2 × 509 Zeilen einschließlich der MTP-Übergaben. Gesunde Folgetextanfragen in beiden Prozessen. |
| PASS | [Bildtrenner](r5/test_break.py) mit absichtlich NaN-haltigem Arbeitsbereich im ursprünglichen Ausdruck. Direkte Wiederholung liefert alle 25 Trennzeilen exakt und verändert keine der 832 Bildzeilen. |
| PASS | R4-Prüfungen für reguläre und absichtlich ungültige Projektionen, Wiederholungen, defektes Ziel und Draft, Kontext, Vorlagen, 148 Werkzeugfälle, acht Startprofile, Übersteuerung und Rücknahme. |
| PASS | ZIP nach erneutem Download gegen GitHub-Digest und Neuaufbau geprüft. 335 Dateien und 334 Einzelprüfsummen. Nur mtmd.dll, START_HIER.txt und portable-manifest.json unterscheiden sich von R4. 23 x64-Module und 4.324 lokale Importsymbole geprüft. Alle 1.119 exportierten Namen bleiben erhalten, vier weitere Namen sind explizit geprüft. Kein mitgelieferter Verbraucher bindet MTMD über Ordinalzahlen. Dynamisches Laden ist nur teilweise geprüft. |
| PASS | Defender (Signaturen 1.467.136.0) prüfte Archiv, Verzeichnis, drei Hostmodule und MTMD. ClamAV 1.5.5 (Datenbank 28220) prüfte 336 Dateien einschließlich ZIP. Beide ohne Fund. Die Datenbankaktualisierung konnte keinen lokalen clamd-Dienst benachrichtigen. Der eigenständige clamscan lud die Datenbank und prüfte alle 336 Dateien. |
| PASS | [Studio-Feldlauf](../../docs/FIELD63R5.md) mit echten Gewichten auf gfx1151. Zehn Bildübergaben, sieben reguläre Antworten und vom Nutzer bestätigtes Verständnis des Zusatzbilds. [Auswertung](../analysis63/field63r5.py) · [Messwerte](../analysis63/field63r5.json). |
| FAIL | Drittes Bild auf der GPU mit 4.096 ungültigen Werten nach der letzten FFN-Abwärtsprojektion. Die CPU übernimmt erfolgreich bis einschließlich Bild 9. |
| PASS | [61 Tests nach dem Feldlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51397227405), davon 24 Metriktests. Die Startprofile mit fester und automatischer PP-Auswahl bleiben getrennt. |
| NOT_RUN | Firefox, HIP-Parität, umfassende Bildqualität, kalte 131.072 Positionen und gepaarte Leistung. |

Der [erste Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51391201826) bestand den numerischen Vergleich und stoppte beim historischen Vorlagentest. Dieser erwartete den ursprünglichen Syntaxfehler auch von R4. R4 enthält die Parserkorrektur bereits. Der wiederholte Lauf verwendet das festgelegte ursprüngliche Complete für diese Negativkontrolle und R4 für Bilder, Tokenfolgen und Präfixvergleich. Kein Laufzeitmodul wurde dafür geändert.

## R4 · Archiv

[Host](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51382343391) · [Paket und Scans](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51384851551) · [CPU-Prüfungen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51384851605) · [Archivnachweis](../analysis63/complete-r4.json) · [Erläuterung](../../docs/TEST63R4.md)

| Ergebnis | Prüfung |
|---|---|
| PASS | 56 Tests in acht CPU-Gruppen, darunter 19 Auswertetests. Die [Bildauswertung](metrics/vision_r4.py) liest auch Teilprotokolle. |
| PASS | [Zehn isolierte Fälle](r4/test_retry.py) unter GCC und MSVC mit schnellen Gleitkommaoptionen. Fehler in Zeile 3, zwei Blöcke in Reihenfolge, kontrollierter Wechsel, kein erneuter Wechsel nach CPU-Fehler, Vergleich, Veto und F16/F32-Proben. |
| PASS | [HTTP über die ausgelieferte EXE](r4/vision_http.py) mit synthetischem Nano, kleinem Pixtral, Patch-Merger, Bildumbruch und PNG. 512 × 416 und 464 × 272 ergeben 857 und 509 Projektorzeilen. Kontrollierter CPU-Lauf und angeforderter Offload ohne verfügbares GPU-Gerät. Bei ungültiger Projektormatrix HTTP 500 vor dem ersten Bild-Decode, null Ausgabetokens, bereinigter Slot und gesunde Textanfrage. Bei angefordertem Offload lädt der Test einen zweiten CPU-Projektor. |
| PASS | [Acht Vorwahltests](r4/controls.py) für getrennten und integrierten Kopf, unbekannten Aufbau und explizite Einstellungen. Vergleich alter und neuer Tokenfolgen bei Kaltstart, Präfixnutzung und Neuberechnung. Ziel-, Draft-, Kontext-, Slot-, Sampling-, Template- und Rücknahmetests sowie 148 kontrollierte Werkzeugfälle. |
| PASS | ZIP-SHA-256, 335 Dateien, 334 Einzelprüfsummen, 23 x64-Module und 4.324 lokale Importsymbole geprüft. Vom ursprünglichen Complete weichen Starter, zwei Host-DLLs, Einstiegstext und Manifest ab. Die übrigen 330 Dateien einschließlich HIP, MTMD, Kpacks und Lizenzhinweisen sind bytegleich. Die Prüfung deckt dynamische Ladevorgänge nur teilweise ab. |
| PASS | Microsoft Defender 1.467.136.0 ohne Fund in fünf Prüfungen. ClamAV 1.5.5 mit Datenbank 28220 ohne Fund in 336 Dateien einschließlich Archiv. Die Benachrichtigung eines lokalen clamd-Dienstes scheiterte beim Datenbankupdate. Der eigenständige clamscan hat die aktualisierte Datenbank geladen und den Scan beendet. Keine Garantie für Browserreputation oder Sicherheit. |
| NOT_RUN | Firefox, Unsloth Studio, echte Gewichte und Bilder, separater gemischter Batchpfad im Feld, echter HIP-Fehler mit CPU-Erholung, GPU-Parität und Durchsatz. |

Beim 509-Zeilen-Vergleich meldeten die beiden CPU-Kontexte für 65.152 Werte maximal 3,0524 × 10⁻⁷ absolute Abweichung und 4,4862 × 10⁻⁸ RMS. Der Vergleich prüft den Messpfad. Die beiden gültigen Bildblöcke meldeten jeweils `equal=1` für die Übergabe an MTP. Bei den Negativfällen waren 128 von 128 Werten der ersten Zeile NaN.

Der erste [Prüflauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51384461911) stoppte nach dem gültigen ersten Bild an einer fehlenden optionalen CLIP-Logzeile. Der neue Test liest die Server-Geräteliste und prüft Offload-Konfiguration und vorhandene CLIP-Meldungen. Die Hostdateien blieben gleich.

## R3 · Gerätetest nach Auslieferung

[Befund und Einordnung](../../docs/FIELD63R3.md) · [Prüfer](../analysis63/field63r3.py) · [Aggregierte Zähler](../analysis63/field63r3.json)

Der Prüfer bestätigte die beiden unterschiedlichen Logs in der Reihenfolge Bildlauf, Textlauf. Sechs Gegenproben mit doppeltem bzw. vertauschtem Eingang sowie geänderter Fehlerzeile, Kopie, Tokenzahl oder Löschmeldung wurden abgewiesen. Die folgende Tabelle bezieht sich auf den Bau vor dem Gerätetest.

## R3 · Zielzustand, Kontext und erneute Nutzung

[Diagnose](../../docs/TEST63R3.md) · [Hostlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51361524900) · [Paketlauf und Scans](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51363914699) · [Paketnachweis](../analysis63/complete-r3.json)

| Ergebnis | Prüfung |
| --- | --- |
| FAIL vor Korrektur | [NaN an Position 32, danach Position 0 des gesunden Prompts](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51361182148). [Gegenprobe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51361659925) mit und ohne Drafter. Kein Feldartefakt aus diesen Läufen. |
| PASS | [Freigabeprüfung für Zahlen und Positionen](r3/test_rows.py) mit simulierten NextN-Ausgaben, 857 und 509 Bildzeilen sowie 521 Textzeilen zu je 3.072 Werten, NaN, ±Inf, falsches Layout, falsche Position und veränderte Kopie. Optimierte Builds mit GCC und MSVC. |
| PASS | [HTTP-Fehlertests](r3/test_target.py) auf dem Windows-Server mit künstlicher Einbettung oder defekter Ausgabeprojektion, mit und ohne MTP, jeweils mit und ohne Streaming. Null Ausgabetokens bei Fehler, Speicherung abgewiesen. Beim Streaming kann der Fehler als Ereignis im HTTP-200-Stream mit internem Code 500 erscheinen. Nach defekter Einbettung dieselbe gesunde Antwort wie zuvor und kein Cachetreffer. Alte und gekürzte Snapshots abgewiesen, gesunde Slots wiederhergestellt. 521 Eingabetokens bei 512 Plätzen mit HTTP 400 abgewiesen. |
| PASS | [Getrenntes Ziel und separater Kopf](r3/split.py), synthetisch auf CPU. Letzte Zeile 520 von 521 absichtlich ungültig. Anschließend 16 Ausgabetokens mit je 39 Draft-Vorschlägen, Temperatur und Top-p jeweils 1/1 sowie 0,7/0,95 bei Top-k 0 und Min-p 0,01. Fester Seed und Ausschluss der künstlich beschädigten Eingabe-ID in der Ausgabe. Kein Vergleich mit realen Gewichten. |
| PASS | [Defekter Draft bei gesundem Ziel](recovery/fault.py), identische Ausgaben wie ohne Draft. [Startparameter, sechs Headerfälle und Tokenvergleich](r3/controls.py) bei Tiefe 0 und 3, kalt, Präfixnutzung und Neuberechnung. Headerfälle prüfen die Vorwahl vor erwartetem Ladefehler ohne Tensoren. |
| PASS | [Originale Chatvorlage](template/regression.py), 148 kontrollierte Werkzeugfälle mit isolierten Daten, Rauchtest und Rücknahme. |
| PASS | 335 Dateien und 334 Manifest-Prüfsummen, beide Kpacks, 23 x64-PE-Dateien und 4.321 lokale Importsymbole geprüft. Alle Dateien nach dem Download mit der erwarteten Zusammensetzung abgeglichen. Die statische Prüfung deckt dynamisches Nachladen nur teilweise ab. |
| PASS | [Defender](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51363914699/job/158692902209) 1.1.26110.10 mit Signaturen 1.467.136.0 ohne Fund bei ZIP, entpacktem Verzeichnis und drei neuen Windows-Modulen. [ClamAV](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51363914699/job/158692902131) 1.5.5, Datenbank 28220, 336 Dateien, null Funde. Beide Läufe bestätigten denselben ZIP-Digest wie der erneute Download. Keine Garantie für die Einstufung durch andere Dienste. |
| NOT_RUN | Reale Bilder, große UD-Q4_K_XL- und Q8_0-Gewichte, gfx1151, Geräteparität, Qualitätsbeurteilung, echter 130k-Kaltlauf, Leistung und erneute Browserprüfung am Zielsystem. |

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
