# Test39 · Muse Glimmer 1.5 und Mistral Nano

20. Dezember 2026 · [Windows-ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50563890630/artifacts/17339714578) · [Studio-Anleitung](TEST39_STUDIO.md) · [Prefill-Analyse](TEST39_PREFILL.md) · [Test38 auf der 8060S](TEST38_RESULTS.md) · [Messprotokoll](BENCHMARK_PROTOCOL.md)

**Experimentelle gemeinsame Windows-Engine für gfx1151.** Muse kann nun eine belegte Fortsetzung aus dem Chat verwenden und den DFlash-2-Entwurf dieser Runde sparen. Verifikation und Freigabe bleiben beim Zielmodell. Nano kann für passende Folgefragen einen schwachen Zeitstartwert nutzen. Das Ziel von 1.000 bis 2.000 neuen Eingabetoken pro Sekunde ist offen. Die letzte Gerätemessung stammt aus Test38.

## Die sieben Arbeitspunkte

| Bereich | Umsetzung | Entscheidender Nachweis am Gerät |
| --- | --- | --- |
| 1. Muse-Grenzen | Laufzeit, Slot-Tabelle, Initialisierung, Restplatz und Ziel-Batch gemeinsam anwenden. Ein konsistenter Wert für Speicherreservierung und Vorschlag. | `raw_runtime`, `raw_table`, `chosen`, tatsächliche Breite in `Q4R_ROUND36` |
| 2. Muse-Regler | Beobachteter Ertrag je Mikrosekunde für direkte DFlash-2-Runden. Konstante nichtkausale Blockgröße. | Zeit und Token je Breite, Anteil der Suchrunden, komplette Antwortzeit |
| 3. Nano-Folgefragen | Gleiche Grammatik zulassen, einmaligen Zeitstartwert eng begrenzen, Ablehnungsgründe ausgeben. | `Q4R_NANO39` und `Q4R_NANO38 reset=1` einschließlich `widths` |
| 4. Gemeinsames Lexikon | Bei längeren Kontexten reichen zwei widerspruchsfreie Beobachtungen. | Angenommene Token je geprüfter Runde und Kosten von Suche plus Verifikation |
| 5. Muse mit DFlash-2 | Exakte Suche, Lexikon und Phrasen sind alternative Vorschlagsquellen pro Runde. | Getrennte Quellenbilanz, Greedy-Parität, Wiederanlauf nach Ablehnung |
| 6. Zielrechnung und Prefill | Muse-KV-Abkürzung, Nano-MMB-Versuch, GPU-Zeitleiste und zwei separat vorbereitete HIP-Experimente. | Kalte neue tok/s, Promptzeit bei Cachetreffern, Ziel-Decode ohne Assistent, Speicher und Ergebnisse |
| 7. Graph-Wiederverwendung | Weniger Wechsel durch Gruppen gleicher Breite, Entfall der Diffusionsrechnung bei Direktvorschlägen, Stichproben mit Ablehnungsgrund. | `Q4R_GRAPH_REUSE39` je Familie, Graphart und Form. Kein allgemeiner Mehrfachcache. |

[Quelländerungen](../research/test39/engine.patch) · [Breitenregler](../research/test39/muse39.h) · [Staging](../research/test39/stage.py) · [Paketbau](../research/test39/build.py) · [Windows-Workflow](../.github/workflows/test39.yml)

## Muse

Test38 prüfte bei 6.719 DFlash-2-Runden jeweils drei Token. Auch mit vier oder sechs geladenen Positionen blieben die Laufzeitgrenze und die aktive Tabelle auf drei. Der Server kann die Absicht des Managers nicht aus dem Zahlenwert erkennen. Deshalb hebt Test39 diese Werte nur auf explizite Bestätigung über `Q4R_MUSE39_SYNC_DEFAULTS=4` an. Gültig für ein erkanntes Muse-Paar mit einem Slot, freigegebenem Profil, geladenem und angefordertem Maximum ab vier. Nur der Wert drei wird angehoben. Null und kleinere absichtliche Grenzen bleiben erhalten. Ein `POST /strix/spec` hat ab dem folgenden Schritt Vorrang vor der Startbehandlung des Laufzeitlimits, auch wenn erneut drei gesendet wird. Die Slot-Tabelle bleibt eine eigenständige Obergrenze.

Die operative Prüfbreite ist höchstens das Minimum aus geladener und angeforderter Breite, Laufzeit- und Tabellenlimit, weiterer Serverauswahl, Restplatz und Ziel-Batch minus Anker. Unterhalb des erforderlichen Minimums gibt es keinen Vorschlag. Das Kürzen der Projektion aus Test38 bleibt erhalten. Der nichtkausale Decoder sieht weiterhin alle konfigurierten Positionen.

### Adaptives Verfahren

- Für textbasierte, regulär gesampelte Muse-Anfragen mit einem Slot und Standard-Seed werden legale Breiten von mindestens eins bis höchstens sieben untersucht. Der bisherige DFlash-Regler darf nicht gleichzeitig aktiv sein. Die Steuerung ist an `Q4R_PROFILE` und `STRIX_SPEC_ADAPT` gebunden. Fest gesetzte Seeds und Greedy umgehen den neuen Regler.
- Eine Auswahl hält normalerweise vier Schritte. Bei einer geänderten Obergrenze wird sofort gekürzt. Nach einem Breitenwechsel verwirft der Regler die erste geeignete Messung. Er strebt drei Messungen an, begrenzt anfängliche Versuche pro Breite auf zwölf und probiert später regelmäßig erneut. Nach der Anlaufphase wird jeder 32. Auswahlblock für eine wechselnde Probe verwendet. Das Auswahlkriterium ist der Quotient aus mittlerem geprüftem Ertrag und mittlerer gemessener Zeit mit 3 % Abstand beim Vergleich.
- Beobachtet wird die Zeit vom Vorschlag bis zum Ergebnis der Zielprüfung. Der Ertrag umfasst angenommene Vorschläge und das zusätzliche Zieltoken. Dieser interne Wert ist keine vollständige Ausgaberate. Chat-Vorschläge, Wiederholungen nach Wiederherstellung und EOG-Abschluss liefern dem DFlash-Regler keine Beobachtung. Nullzeiten, Werte ab zwei Sekunden und nach vier Beobachtungen Extremwerte über dem Dreifachen des Mittels werden verworfen. Gleichmäßige zweite Last kann trotzdem die Wahl beeinflussen.
- Bei neuer Aufgabe, anderem Kontextbereich oder geändertem Kürzungszustand wird der Regler zurückgesetzt. `Q4R_MUSE39_LEARN` protokolliert ausgewählte Stichproben. Maßgeblich für die Gesamtbilanz sind die vollständigen Rundenzähler. Für feste Breite `Q4R_MUSE39_ADAPT=0` verwenden.

## Chat-Lexikon

Die Suche arbeitet auf der bestätigten Tokenfolge der laufenden Anfrage einschließlich mitgelieferter Chat-Historie. Es gibt keinen zusätzlichen persistenten Speicher, kein externes Lernmodell und keine gesonderte Aufzeichnung interner Gedanken. Steuer- und Endezeichen unterbrechen Kandidaten. Der gemeinsame Index prüft zuerst einen exakten Kontext. Ohne exakten Treffer darf das Lexikon über Kontexte der Länge zwei bis fünf vorschlagen. Fehlt auch dort eine Fortsetzung, folgt die Phrasensuche. Ein abgelehnter Treffer einer stärkeren Quelle wird nicht durch eine schwächere umgangen.

Ab drei Kontexttoken gelten zwei identische Beobachtungen bei insgesamt genau zwei Beobachtungen als ausreichend. Sonst bleiben mindestens drei Treffer, 75 % Anteil und mindestens der doppelte Zähler der Alternative erforderlich. Exakte Suche und Lexikon bieten maximal drei Token an, Phrasen maximal zwei. Die Suche wird schrittweise auf dem vorhandenen Verlauf aufgebaut, mit 16.384 Positionen für den anfänglichen Aufbau. Negative Rückmeldung löst eine kurze Pause der betreffenden Quelle aus.

Bei Muse übergibt der Server einen Kandidaten für genau eine Runde an den DFlash-Treiber. Er überspringt den Diffusionsblock, erzeugt keine künstliche Vorschlagsverteilung und verwendet die reguläre Zielprüfung. Die Verarbeitung der Zielmerkmale und die Behandlung von Ablehnungen bleiben im vorhandenen Treiber. Bei einer ungeeigneten Anfrage oder fehlendem Treffer greift die normale Steuerung. Der gemeinsame Pfad erfordert eine einzelne Textanfrage ohne Bildprojektor, Audio, synthetische Wahrscheinlichkeiten, feste Seeds oder backendseitiges Sampling. Eine Greedy-Anfrage mit Standard-Seed darf das Lexikon verwenden.

| Öffentliche Textprobe | Positionen | Angebote Test38 → 39 | Korrektes erstes Element | Passende Präfixelemente / alle vorgeschlagenen |
| --- | ---: | ---: | ---: | ---: |
| Studio-Anleitung | 1.125 | 235 → 248 | 192 → 202 | 418/586 → 445/623 |
| Implementierungsdokument | 3.544 | 208 → 223 | 154 → 163 | 274/478 → 293/505 |

[Reproduktion](../verification/analysis38/sources.py) mit den beiden gestagten Quellständen und aktivierten Zusatzquellen. Die Probe benutzt eine feste Wort- und Satzzeichenabbildung auf öffentlichen Projektdokumenten. Sie misst zusätzliche Abdeckung. Bei der ersten Probe bleibt die Präzision des ersten Elements praktisch gleich, bei der zweiten sinkt sie leicht. Echte Modelltoken, Verifikationszeit und Antwortqualität sind gesondert zu prüfen.

## Nano

Nur die Schätzung der Kosten einer Breite kann von der vorherigen Anfrage stammen. Eine geeignete Breite erhält genau eine schwache Zeitbeobachtung. Treffer, Vorschlagstoken, Grammatik- und Samplerzustand werden nicht übertragen. Ein aktiver Grammatik-Sampler ist kein pauschaler Ausschluss mehr. Typ und Inhalt, verzögerte Aktivierung, Auslöser, geschützte Token, Generationspräfix, unbegrenztes Reasoning mit gleicher Einstellung und weitere Samplingparameter müssen übereinstimmen. Änderungen, Logit-Bias und LoRA sperren den Übergang. Der Slot muss einen vollständigen, exakt fortgesetzten Verlauf behalten haben. Ein gekürzter, reparierter oder abgebrochener Lauf reicht nicht aus.

| Wert in `reason` | Bedeutung des gesetzten Bits |
| ---: | --- |
| 1 / 2 / 4 | Funktion aus / kein geeigneter Abschluss / Wiederholung nach Wiederherstellung |
| 8 / 16 / 32 | Konfiguration nicht bestätigt / Promptcache aus / keine reine Textfolge |
| 64 / 128 | Anderer Slot / gespeicherte Länge fehlt oder ist verändert |
| 256 / 512 | Kein längerer Verlauf / vollständiges passendes Präfix nicht nachgewiesen |
| 1.024 / 2.048 / 4.096 | Inaktiver Regler / anderer Kontextbereich / anderer Samplingmodus |
| 8.192 / 16.384 / 32.768 | Andere Obergrenze / Kürzung / Übernahme bereits verbraucht |

Bits addieren sich. Die ersten zehn werden beim Start erfasst, die übrigen beim Regler-Reset. Ist die Konfiguration bereits ungeeignet, wird der Präfixvergleich ausgelassen. Bit 512 bedeutet dann fehlenden Nachweis. Es ist kein Beweis für geänderten Text. Erst `prior=1` und `widths>0` zusammen belegen die Übernahme eines Zeitwerts.

## Graphen und Rechenpfade

Der frühere DFlash-Befund mit 58 fehlenden Wiederverwendungen und 0,986 ms medianer Host-Bauzeit rechtfertigt keinen Eingriff in die Speicherlebensdauer. Der Scheduler hält nur die aktive Belegung gültig. Ein inaktiver Ergebnisgraph kann nach einer Neuplanung veraltete Speicherverweise enthalten. Eine Wiederverwendungsprüfung kann zudem Eingaben neu binden. Test39 überspringt daher keine Sicherheitsprüfung und prüft keinen inaktiven Graphen auf Verdacht. Die Diagnose erfasst begrenzt je Modellfamilie, Ziel-/Entwurfsrolle und Größenklasse die aktive Belegung, Form, Ausgaben, Sampler, Merkmalsabgriffe oder den ersten widersprechenden Eingabetyp.

| Option | Standard und Wirkung |
| --- | --- |
| `Q4R_MUSE_CHAT39=0` | Deaktiviert die regulär aktive Muse-Suche. DFlash-2 bleibt erhalten. |
| `Q4R_SHADOW32=1` | Führt die Suche zur Beobachtung aus. Kein Chat-Vorschlag geht zur Prüfung. Suchzeit fällt an. |
| `Q4R_NANO_LEX37=0` und `Q4R_NANO_PHRASE37=0` | Schalten beide Zusatzquellen für Nano ab. Die exakte Suche kann weiterlaufen. |
| `Q4R_NANO_LEARN38=0` | Schaltet das zusätzliche Nano-Lernen ab. Die bisherige Auto-MTP-Steuerung bleibt gesondert konfiguriert. |
| `Q4R_GRAPH_REUSE39=1` | Separater Diagnoselauf. Die Stichproben erlauben keine Hochrechnung auf eine vollständige Trefferquote. |
| `Q4R_MUSE_STORE39=1` | Separater, standardmäßig inaktiver KV-Versuch beim Muse-Prefill. |
| `Q4R_NANO_MMB39=gfx1151` | Separater Versuch mit möglicher Änderung der Zwischenarithmetik. Nur auf der vorgesehenen GPU und ohne abweichende Zusatzoptionen prüfen. |
| `Q4R_GPU_TRACE39=1` | Eigener HIP-Diagnoseprozess mit zusätzlichen Synchronisationen. Vorhandene `STRIX_GPU_TIMELINE*`-Werte werden nicht überschrieben. |

[Zeitanteile, Grenzwerte und isolierte HIP-Experimente](TEST39_PREFILL.md). Der normale Test braucht keine Schalter. Sämtliche genannten Optionen sind Umgebungsvariablen des Prozesses. Die Hardwareprofile ändern weder Modellgewichte noch Quantisierung. Qwen4 Q8_0 und Flash-Next bleiben Regressionstests. Es gibt keinen eigenen Qwen4-Q4-Zweig. DeepSeek bleibt eingefroren.

## Reproduktion und Prüfung

| Nachweis | Ergebnis |
| --- | --- |
| [Build-Commit](https://github.com/Griggelor/Qwen4-Rulith/commit/6e96ec43adec8de856b8c170a5db3f3d524f08a1) | `6e96ec43adec8de856b8c170a5db3f3d524f08a1` auf `test39-muse-nano-hip`. Die Dokumentation verweist auf diesen Binärstand. |
| [Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50563890630) | PASS. Windows x64, gfx1151. [Gesperrte Quellen und Toolchain](../source-lock.json). Rulith-Rezept `d878c07985f02e554767f16305b27e32f7e2035a`, Engine `a789d30647934854d4c35743a88fe3278cea4937`, TheRock / ROCm `10.2.0a20260925`. |
| [GitHub-Artefakt](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50563890630/artifacts/17339714578) | `Test39-Studio-gfx1151.zip` · 260098385 Bytes · SHA-256 `e35e5db4d200a888a17c860360582519291cd43d12053ef962f06e644ad70861` |
| Inneres Archiv | `Qwen4-Rulith_Portable_gfx1151_Test39-Studio.zip` · 260098177 Bytes · SHA-256 `140358e8072d1e1254bdf3ffd68cff5b91dc0d95fab599138ce948f69ff6ec21` |
| [Unabhängige Prüfung](../verification/analysis39/package.py) | PASS. Äußerer Digest, 598 Dateien plus Manifest, Größen und Hashes, unveränderte Elternbelege, alle elf Änderungen am gestagten Quellstand, Paketmarker und Ausschluss der isolierten Testbibliothek. Die verifizierte HIP-Bibliothek von Test38 blieb unverändert. |
| Inventar und Abhängigkeiten | Geändert sind `START_HIER.txt`, `hip/llama-common.dll`, `hip/llama-server-impl.dll`, `hip/llama.dll` und `hip/mtmd.dll`. Hinzu kommen `licenses/test38-manifest.json` und `licenses/test39-source.json`. Die Lizenzdateien bleiben erhalten. 795.745.498 Bytes entpackt einschließlich Manifest. Die Paketprüfung erfasst in `hip` 23 x64-PE-Dateien mit 4.275 lokalen Importsymbolen, in `ds41` 23 mit 4.321. Dynamisches Nachladen ist nur teilweise getestet. |
| [Erster Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50562990515) | FAIL beim optionalen Muse-Cachepfad mit 16 Zeilen. Der vorher angemeldete Ausgabeindex hatte keinen Puffer, da die Ausgabeauswahl entfiel. Kein Artefakt veröffentlicht. [Korrektur](https://github.com/Griggelor/Qwen4-Rulith/commit/6e96ec43adec8de856b8c170a5db3f3d524f08a1) vor dem vollständigen Wiederholungslauf. |
| [Produktionsserver, synthetische Gewichte](../verification/test39/muse_store39_parity.py) | PASS. Vier Paare mit physischem Batch 16 und 32 sowie Flash Attention an und aus, jeweils mit und ohne Cache-Abkürzung, Erst- und Folgeanfrage. Identische Greedy-Token und Aktivierungsnachweis. Die kleine Muse-Paarprüfung verwendet die Abkürzung nicht. |
| [Native isolierte Muse-Paarung](../verification/test39/native.py) | PASS. Unveränderte Produktionsprüfung weist ein inkompatibles Paar ab. Nur die getrennte Testbibliothek erlaubt die kleinen Formen. Pro Betriebsart drei Anfragen mit je 32 Ausgabetoken. Greedy-IDs in live, shadow und seed identisch mit dem Zielmodell. Im Samplingtest wurde die erste der drei Anfragen auf Top-k 1 begrenzt. Die zwei folgenden Anfragen nutzten die reguläre Auswahl ohne festen Seed. Für Sampling werden Pfad und Zähler geprüft. |
| Weitere Windows-Regressionen | PASS. Nano AR, MTP und Rücknahme, Muse mit gemischter Annahme und Ablehnung, Projektionsgrenzen, Übertragung, inkling2, Argumentparser. Die alten DFlash-Tests isolieren die bisherige Route durch Abschalten der neuen Chat-Suche. |
| [Lokale Reglerprüfung](../verification/analysis39/policy39.cpp) | PASS für 1.679.616 Kombinationen von Grenzen und alle sieben simulierten Zeitsieger. PASS für 74 [Muse-Routingfälle](../verification/test39/verifier39.py) und 102 Ausschlüsse. Zusätzliche lokale C++-Prüfung mit AddressSanitizer und UndefinedBehaviorSanitizer bestanden. LeakSanitizer konnte unter der Prozessverfolgung nicht laufen. |
| [Auswertung](../verification/analysis39/test_evidence39.py) | PASS für sechs neue und elf bisherige Protokolltests. Die fünf ursprünglichen Test38-Prozesse bleiben fehlerfrei auswertbar. |
| Radeon 8060S mit echten Modellen | NOT_RUN. Keine Aussage zu Test39-Geschwindigkeit, Meta- oder Grammatikfällen mit Originalgewichten, belegter Viererbreite, Gleichheit unter Sampling, 200K-Kontext oder zusätzlicher GPU-Last. |

### Quellenbilanz der isolierten Windows-Anfragen

| Modus | Vorschläge in Token | Angenommen | Prüfungen | Erfasste Quellen |
| --- | ---: | ---: | ---: | --- |
| live | 82 | 43 | 50 | dflash2, lexicon, lookup, phrase |
| shadow | 150 | 41 | 52 | dflash2 |
| seed | 150 | 41 | 52 | dflash2 |
| sample | 113 | 18 | 73 | dflash2, lexicon, lookup, target |

Die Rundensummen der Vorschlagsquellen stimmen jeweils mit den Anfragen überein. Reine Zielschritte tragen keine Vorschläge bei. Diese künstlichen Zahlen dienen der Funktionsprüfung. Sie lassen keine Prognose zu, wie schnell die realen Modelle laufen.

Die [Protokollauswertung](../verification/analysis39/evidence39.py) erweitert die bisherigen Bilanzprüfungen um die neuen Freigaben, Breiten, Ablehnungsgründe, Graphstichproben und Zeitmessungen. Die folgenden Befehle sind für die Entwicklung bestimmt.

```bash
python verification/test39/replay.py work/rulith/src/llama.cpp g++
python verification/analysis38/sources.py work/rulith/src/llama.cpp g++
g++ -std=c++17 -O2 -Iwork/rulith/src/llama.cpp/tools/server verification/analysis39/policy39.cpp -o policy39
./policy39
python -m unittest discover -s verification/analysis39
python verification/analysis39/evidence39.py PROCESS.log
```

Der Windows-Workflow verwendet den gesperrten Compiler und baut Server, gemeinsame Bibliothek und Modellkern gemeinsam. Einzelne DLLs nicht mit älteren Paketen mischen. GitHub meldet für dieses Artefakt eine reguläre Aufbewahrung bis zum 19. Januar 2027.
