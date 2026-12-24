# Test68 · Ein Paket für Nano auf gfx1151

[Studio](START_HERE.md) · [Paket und Prüfsumme](PORTABLE.md) · [Roadmap](ROADMAP.md) · [49 Arbeitspakete](COVERAGE68.md)

## Ein Lauf für die Diagnose

Das Testpaket ist ein expliziter Radeon-Versuch. Fast ist vorgewählt. Es aktiviert bei lokal erkanntem Nano die kompatiblen Test67-Versuche und fordert die Test68-Varianten an. Die Produktivfreigabe bleibt von realen Gerätevergleichen abhängig. Dieselbe Datei erlaubt über den äußeren Ordner einen separaten Prüflauf. Das vermeidet einen Wechsel zwischen verschiedenen DLL-Ständen.

Für den ersten Lauf den bisherigen Nano-Stamm in UD-Q4_K_XL, separaten Q8_0-MTP-Kopf, Bildprojektor, GPU-Offload und einen Slot verwenden. Die Bildprojektion bleibt bei BF16 und FP32-Akkumulation. Nach einem frischen Start ohne übernommene Slots eine durchgehende Logdatei vom Modellstart bis zum Ende aufheben.

1. Zunächst einen frischen Text mit mindestens zwei vollen 2.048er-Blöcken verarbeiten. Batch und Microbatch je 2.048. Für die Blockauswertung zählt die serverseitige Tokenzahl einschließlich Vorlage. Ein nachfolgender kurzer Dialog prüft die Präfixwiederverwendung.
2. Im selben Server den kurzen Chat mit der vorformulierten Antwort und dann den langen Werkzeugverlauf ohne produktive Schreibaktionen wiederholen. Die automatische Wörterbuchzulassung braucht Sampling mit positiver Temperatur, Standard-Seed und aktivem spekulativem Sampling. Einen expliziten Seed für die adaptive Messung weglassen.
3. Neun Bilder und das nachgereichte Bild separat prüfen. Reihenfolge, Bildantwort, Wiederholungen und die folgende Textantwort beurteilen. Bei Unstimmigkeiten abbrechen und das vollständige Log aufbewahren. Vor Weitergabe auf private Inhalte prüfen.

Für einen **optionalen numerischen Vergleich** Studio und den Server vollständig schließen. Den Ordner, der `hip` und `.kpack` enthält, exakt `Test68-Check` nennen und dessen `hip` erneut in Studio auswählen. Der Starter schaltet die Graphen aus und fordert die Test67-Referenzvergleiche mit den neuen P1/P2-Kandidaten an. Keine Geschwindigkeitswertung. Der Ordnername `Test68-Control` erhält die PAIR54/W1_60-Geometrie ohne die neuen Kernel und ohne die zusätzliche Dreiersuche. Jeder andere Ordnername wählt regulär Fast. Keine Datei verändern oder kopieren.

Eine vorhandene Prozessvorgabe `Q4R_RADEON67` hat Vorrang vor dem Ordnernamen. Alte Variablen aus den Test67-Versuchen deshalb entfernen, besonders `Q4R_TRIAL67`, `Q4R_RADEON67` und `GGML_CUDA_DISABLE_GRAPHS`. Auch dessen Wert 0 kann die Graphaufzeichnung sperren. Der [Starter](../verification/test68/launcher68.py) schreibt ausschließlich in die eigene Prozessumgebung. Die ursprüngliche GGUF-Erkennung, Job-Zuordnung und Argumentweiterleitung bleiben erhalten.

## Was geändert wurde

| Bereich | Implementierung | Grenze des Nachweises |
|---|---|---|
| P1 | Vier benachbarte Gruppen bearbeiten denselben Gewichtsblock für verschiedene Tokenblöcke. Q8_0, 512/1.024/2.048 Zeilen. | Die Reihenfolge der Teilprodukte bleibt gleich. Die tatsächliche Cachewirkung muss die Radeon zeigen. |
| P2 | Wave32-Präfixsummen teilen die Expertengruppen in kurze und volle Listen ein. Beide Produkte lesen die kompakte Liste. W2 überspringt die letzte Barriere, wenn kein weiterer Block folgt. | Bei 2.048 Tokens 3.332 statt 6.656 Byte für die Liste vor Poolrundung. Check baut die unabhängige Referenzliste zusätzlich auf. |
| P3 | Der Server lernt die Kosten zweier gültiger Aufteilungen der letzten 2.049–4.095 Textpositionen. | Nur gleicher Start und gleiche Restlänge, keine Übertragung auf fremde Längen. Kein dauerhaftes Profil. |
| L1, R0–R2 | Falls kein exaktes Suffix ab vier Tokens greift, prüft die Zusatzsuche ein Suffix von drei Tokens mit zwei unabhängigen bestätigten Vorkommen. | Höchstens zwei übereinstimmende Folgetokens. Der bisherige Verifizierer bleibt zuständig. Zwei direkt aufeinanderfolgende vollständige Fehlschläge der Zusatzsuche stoppen sie für die Anfrage. |
| A1/A3, Z1/Z2 | Auswertung von Zeitfenstern, Runden, GPU-Stichproben, Wiederverwendung und Abbrüchen aus demselben Prozesslog. | Ein einzelner Verlauf zeigt Engpässe und fehlende Ausführung. Ein kausaler Geschwindigkeitsvergleich erfordert identische Gegenläufe. |

[HIP-Implementierung, Größen und Prüfer](../verification/test68/hip68.md) · [Planer](../verification/test68/pp68.h) · [Einbindung](../verification/test68/pp68.py) · [Dreiersuche](../verification/test68/consensus68.inc) · [Verifikation und Zulassung](../verification/test68/host68.py)

### P3 im Einzelnen

Bei einem neuen zulässigen Rest bleibt zunächst die bisherige Aufteilung mit einem ersten 2.048er-Block bestehen. Die Alternative lässt am Ende 1.024 oder 2.048 Zeilen übrig. Beispiel bei 4.600 tatsächlich verarbeiteten Positionen und einem ersten 2.048er-Block. Die verbleibenden 2.552 Zeilen werden entweder in 2.048 und 504 oder in 1.528 und 1.024 aufgeteilt. Die Reihenfolge, Gesamtzahl und Obergrenze bleiben gleich.

Pro exakter Kombination aus Startposition und Restlänge werden im selben Server zunächst sechs vollständige Paare von Teilblöcken in der Reihenfolge A, B, B, A, A, B gemessen. Dabei ist A die bisherige Aufteilung. Nur die beiden zugehörigen Blöcke werden zur Kalibrierung synchronisiert. Die Alternative kommt somit bereits in den Probemessungen zum Einsatz. Erst nach drei Messungen je Aufteilung entscheidet der Median. Alle Zeiten müssen innerhalb von ±20 % des jeweiligen Medians liegen und B muss mindestens 5 % weniger Zeit brauchen. Sonst bleibt A. Nach 14 Entscheidungen ohne Messbarriere folgen zwei Auffrischungen. Die Tabelle umfasst 16 Einträge und wird beim Modellladen zurückgesetzt.

Medien, abweichende Batches, relevante Checkpoint- und Gesprächsgrenzen, ungültige Reihenfolgen oder eine manuelle Test67-Tabelle sperren die automatische Entscheidung. Unvollständige Blockpaare trainieren den Planer nicht. Ohne passende Wiederholungen kann ein realer Chat ausschließlich die Referenz liefern. Für 4.096 oder 131.072 Positionen in lückenlosen 2.048er-Blöcken gibt es keinen umzuverteilenden Rest. Der Textvergleich bleibt mit und ohne Cache separat zu führen.

### Wörterbuch

Es zählen bestätigte, durch die bisherige Tokenprüfung gefilterte Positionen. Die Zusatzsuche nutzt zwei Positionsverweise je Tabellenplatz, insgesamt höchstens 512 KiB zusätzlich. Hash-Treffer werden immer an den drei Token-IDs überprüft. Die Fortsetzungen müssen positiv übereinstimmen und dürfen sich weder mit dem nächsten Vorkommen noch mit dem aktuellen Suffix überschneiden. Nicht bestätigte Kandidaten gelangen nicht über diese Suche ins Wörterbuch. Steuermarken und Medien bleiben Grenzen. Eindeutige Fortschritte der älteren Suche haben Vorrang. `Q4R_DICT68` zählt eine Teilmenge von `Q4R_DICT66`. Diese beiden Werte niemals addieren.

## Log lesen

| Signal | Aussage |
|---|---|
| `Q4R_TEST68 profile=Fast requested=1 pp=1 hip=1 dict=1 log=1` | Profilschalter gesetzt. Bei `Q4R_RADEON67_SKIP` waren die bisherigen Regeln maßgeblich. |
| `Q4R_MEMORY63`, `Q4R_WIDTH66`, `Q4R_LIMIT64` | Kleinste beobachtete Reserve und größte lokale Belegung je Phase, Breitenzulassung, Kontext- und Microbatch-Grenze. Fehlende Messwerte werden ausgelassen. Die Stichproben sind keine durchgehende Spitzenmessung. |
| `Q4R_GATE68` und `Q4R_ADMIT66` | Modell- und Anfragezulassung getrennt. Bei fehlender Suche Kopf, Offload, Slotzahl, Tabellen, Sampling, Medien und Seed prüfen. |
| `Q4R_TILE68` | Aufruf oder Sperrgrund für P1/P2. Ein Treffer je Formklasse genügt für den Marker. Ein Layout-Hinweis kann auch von einer eigenständigen Projektion stammen. Ein späterer erfolgreicher Aufruf bleibt möglich. |
| `Q4R_CHECK67`, `Q4R_HEAD67`, `Q4R_GDP67`, `Q4R_INDEX67` | Im Check-Lauf passende Formen und Vergleichsergebnisse prüfen. Erstere brauchen `equal=1` für qkv und paired. Beim Kopf `mismatches=0`, bei GDP und Index `checked=1`. Keine Ergebnisse für nicht ausgeführte Formen unterstellen. |
| `Q4R_PP68` und `Q4R_BLOCK68` | Plan, Sperrgrund, tatsächlich gesehene Blöcke und synchronisierte Messungen. Bei `sync=0` handelt es sich um Hostzeit einschließlich möglicher Wartezeiten. |
| `Q4R_ROUND68` | Breite, Runden, komplett abgelehnte und vollständig angenommene Ketten sowie Zeit von der zugelassenen Suche bis zur Zielverifikation. Nur erfasste Runden. Bei mixed enthält kept auch das MTP-Präfix. |
| `Q4R_DICT66`, `Q4R_DICT68`, `Q4R_MIX67` | Direkte Annahmen, Anteil der Dreiersuche, erreichte und übernommene Wörterbuchenden nach MTP. |
| `Q4R_PERF66`, `Q4R_IMAGE64` | Wartezeit für NextN, Hidden-Zeilen und Logits sowie Bildbatches, GPU-Pfad und Rettungsversuche. |
| `Q4R_END68` und `Q4R_END55` | Anfrageabschluss mit Prompt, Cache, Generierung, Annahmen, Zeiten, Kürzung und Rücknahme. Bei Konflikten verwirft der Auswerter die Zeitwertung. |

Für den normalen Test genügt das vollständige Studio-Serverlog. Zur lokalen Entwicklung stehen [Auswerter](../verification/test68/field68.py) und [Zeitzuordnung](../verification/test68/timeline68.py) bereit.

```sh
python verification/test68/field68.py server.log
```

Unter `per_request` stehen die abgeschlossenen Einzelanfragen mit PP/TG, Cache, gegebenenfalls Kontextgrenzen, Anzahl der Verifikationen und Kosten pro Verifikation. `timings` summiert die Werte je Fallgruppe, bevor daraus Raten gebildet werden. `steps_per_verification` teilt die Zahl der Folgetokens durch die gemeldeten Verifikationen. `ms_per_verification` nimmt die gesamte Generierungszeit derselben Anfragen als Zähler. Bei fehlendem oder nullwertigem Nenner gibt es keinen Quotienten. Die Werte hängen auch von Schritten ohne Entwurfsmodell ab. Die Test62-Kontrolle reproduziert 2.826 Folgetokens in 1.321 Verifikationen, rund 68,904 ms pro Verifikation und 31,05 Ausgabetokens/s.

Vollständig aus dem Cache geladene Anfragen mit null neuen Promptpositionen bleiben in den Gruppen `text_cached`, `tools_cached` oder `media_cached` enthalten. Ihre Ausgabezeit und die Treffer des Wörterbuchs zählen. Die Prompt-Rate bleibt leer. Für teilweise wiederverwendete Text- und Werkzeugprompts stehen die Gruppen `text_reuse` und `tools_reuse`. Bei fehlendem END55 gilt die Anfrage als unvollständig.

Unter `per_request[].dictionary` sind Zulassung und vollständige Zähler zusammengeführt. `outcomes` zählt den jeweiligen Befund einmal pro auswertbarer Anfrage.

| Befund | Was prüfen |
|---|---|
| `admission_unknown`, `missing_summary` | Fehlende Marker, Modellzulassung und vollständige Logdatei |
| `fixed_seed`, `sampling_off`, `other_veto` | Seed, spekulatives Sampling, übrige Bedingungen wie Medien, mehrere Antworten oder andere Verfahren. Bei mehreren Sperren wird nur der erste erkennbare Grund benannt. |
| `shadow`, `no_search`, `no_match` | Reine Beobachtung, Zahl der Suchversuche, Länge und Grenzen des bestätigten Textes |
| `matched_no_offer` | Treffer ohne gestartete Kette. Zurückgestellte Treffer sowie Ablehnungen durch die Kostensteuerung prüfen. |
| `no_copy_accepted` | Übernommene MTP-Präfixe, erreichte Wörterbuchenden, verifizierte und abgelehnte Kopiervorschläge |
| `accepted` | Direkte und gemischte Annahmen getrennt mit den Kosten je Schritt vergleichen |

Der Bericht enthält feste Kategorien und Zahlen. Er gibt keine Prompts, Token-IDs oder Dateipfade aus. `INVALID` bedeutet widersprüchliche Daten oder einen Fehler. `INCOMPLETE` zeigt fehlende Nachweise. `OBSERVED` bestätigt eine Beobachtung und ist keine Gerätefreigabe. Hinweise und fehlende Kernelmarker immer separat prüfen. Abbruch, Kürzung, Rücknahme und fehlende Zeitphasen werden getrennt ausgewiesen. Für TG zählen die Generierungsschritte nach dem ersten aus dem Prompt gezogenen Token. Die in `verified_rounds` verwendeten Schritte sind angenommene Vorschläge plus eine Zielziehung pro Runde. Das ist eine lokale Kostenkennzahl.

GPU-Intervalle werden nur bei gleicher Stichprobennummer und Zeilenzahl sowie genau einem passenden Zeitfenster zugeordnet. Die Anteile beziehen sich auf die beobachteten Intervalle. W1 und W2 sind Teil der Expertenzeit. Fusionen werden beim ersten Operator gezählt. Weder Graphaufrufe noch diese Stichproben beweisen einen bestimmten Gewinn im Gesamtverlauf. Ein Vergleich mit demselben Server, derselben Vorlage, demselben Cachezustand und identischen Ausgabegrenzen bleibt für Leistungsangaben erforderlich.

## Rücknahme und weitere Arbeit

`Q4R_HIP68=0` lässt die Test67-Kernel im Fast-Profil bestehen. `Q4R_DICT68=0` deaktiviert die Zusatzsuche und `Q4R_PP68=0` die automatische Restplanung. Einzelne Vorgaben, die vom gewählten Profil abweichen, werden als solche gemeldet. `Q4R_TEST68=0` unterbindet die neuen Startervorgaben und Test68-Änderungen. Für einen direkten Versionsvergleich das unveränderte [Test67-Paket](RADEON67.md) im getrennten Prozess verwenden.

Live-DFlash-2, die kompakte Ausgabe zum Host, der Router-Frühstart, die Überlappung der letzten Arbeitswelle und das Einsparen der Hidden-Nachführung sind weiter offen. Die Messdaten unterstützen die Priorisierung. Keine Änderung der Samplerverteilung oder der Kontextgrenzen ist Teil dieser Runde.

## Messungen mit künstlichen Eingaben

Der [isolierte Windows-CPU-Server](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51570812501) wurde mit einer kleinen Modellform und einer dafür angepassten Zulassung gebaut. Dieser Server ist vom Paketbau ausgeschlossen. [Prüfung der Antworten](../verification/test68/probe_http.py) · [Prüfung der Logzähler](../verification/test68/field_fixture.py) · [Summen](../verification/test68/fixture.json)

* 12 Prozesse und 152 Anfragen, darunter neun vollständige Cachetreffer. Bei acht Anfragen verhinderte der feste Seed die Zulassung, sechs maßen ausschließlich im Schattenbetrieb. In 138 gezielt konstruierten Fällen wurde mindestens ein direkter oder gemischter Wörterbuchvorschlag ganz oder teilweise übernommen. Bei der zusätzlichen Dreiersuche wurden in zwei gezielt vorbereiteten Anfragen jeweils zwei von zwei vorgeschlagenen Tokens übernommen. Bei der ersten Analyse fehlte die zweite Runde wegen des vollständig aus dem Cache geladenen Prompts. Der Auswerter hat dafür jetzt einen eigenen Regressionstest.
* In den Zeitklassen wurden 496 MTP-Runden, 216 kurze und 626 lange direkte Runden, zwei Runden der Dreiersuche und 56 gemischte Runden erfasst. Das sind 1.396 Runden mit erfassten Kosten. Breite und Art der Kette beeinflussen die Zahl der Schritte. Die Summen sind keine Annahmequoten.
* Für die gezielt passenden MTP-Ausgaben wurden nach einem und nach zwei Entwurfstokens je alle 16 passenden ersten Ketten vollständig übernommen. Die Probe mit konkurrierenden Ausgaben blieb bei 20 bzw. 0 vollständigen ersten Ketten aus je 32 Aufgaben wie in Test67. Die Testdaten begünstigen jeweils bestimmte Wege. Eine realistische Erfolgsquote im kurzen Chat lässt sich daraus nicht ableiten.

### Kosten des Wörterbuchaufbaus

[CPU-Vergleich](../verification/test68/seed68.py) · [Sieben Wiederholungen](../verification/test68/seed_observations.json). Je Lauf gab es zwei Aufwärmpaare und 14 in der Reihenfolge wechselnde Messpaare je Länge. Der Referenzvergleich prüft je Durchlauf 512 Abfragen der bisherigen Suche je Länge, einschließlich der vorgeschlagenen IDs. Gegenüber Test67 blieben diese Treffer in der Stichprobe gleich.

| Positionen | Median der sieben Zeitdifferenzen Test68 minus Test67 | Spanne |
|---:|---:|---:|
| 4.096 | +217,5 µs | +92 bis +341 µs |
| 131.072 | +925,5 µs | +529 bis +9.195 µs |
| 262.144 | +946,5 µs | −388 bis +8.712 µs |

Je Wiederholung wird die Differenz der beiden Mediane gebildet. Auf dieser Linux-CPU kostet der zusätzliche Index im Median Zeit. Die Streuung ist erheblich. Ob sich das lohnt, entscheidet die eingesparte Generierungszeit. Deshalb im Feld `seed_us`, `search_us`, zusätzliche übernommene Tokens und die gesamte Antwortzeit gemeinsam betrachten. Die Werte beziehen sich nur auf den Indexaufbau. Kein Rückschluss auf GPU-Prefill oder Endgeschwindigkeit.

Lokale Wiederholung des Wörterbuchtests mit AddressSanitizer und UBSan bei abgeschalteter Lecksuche, weil LeakSanitizer unter ptrace abbricht. Die [GitHub-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51570812505) lief mit der regulären Konfiguration. Die CPU-Simulation des HIP-Listenaufbaus deckt drei QKV-Raster und 2.049 Lastfälle ab. Die Prüfung des Restplaners umfasst Längengrenzen, Störungen, Abbrüche, Kontextmarken, Medien und manuelle Vorgaben.

## Endprüfung des Windows-Pakets

[Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51573181105) · [Paketdaten](../verification/test68/complete.json) · [Archivprüfung](../verification/test68/verify_archive.py) · [Registerbedarf im kompilierten GPU-Code](../verification/test68/hip68.md)

| Prüfung | Ergebnis |
|---|---|
| CPU-Suite | PASS. Test66-Zulassung und bisherige Test67-Verträge einschließlich Index, GDP, gemischter Ketten und Kopf. Dazu Wörterbuch, zwei Restplaner, simulierte GPU-Listen und 15 Tests für die Logauswertung. |
| Windows-Start | PASS. 33 Starterproben, acht Fälle zur Erkennung von Nano und drei für Schalterkonflikte und Rücknahme. Dazu die neuen Profile und vererbte Einstellungen. |
| Ausgabe und Cache | PASS. Test67 und Test68 auf kleinen synthetischen Modellen bei Entwurfstiefen 0–3 identisch, einschließlich Kaltstart, Präfixwiederverwendung und Neuberechnung. 17 weitere synthetische HTTP-Varianten bestanden. |
| Bildpfad | PASS auf CPU. F32 und BF16 mit jeweils 6.815.744 exakt geprüften Ausgabewerten pro Durchlauf, Überlaufkontrollen, synthetische Bilder mit 7.017 und 91 Bildpositionen, ungültige PNG-Daten und gültige Folgeanfragen. Keine echte GPU-Ausführung. |
| Fehler und Werkzeuge | PASS. Fehlerhafte Ziel- und Entwurfszeilen, Zustandsisolation, Kontextüberschreitung und Wiederherstellung. 148 kontrollierte Werkzeugfälle mit öffentlicher Nano-Vorlage, davon 108 abgebrochene. |
| Unabhängiger Download | PASS. SHA-256, 335 Dateien, alle 334 Manifestwerte, 23 x64-Programme und Bibliotheken sowie 4.329 lokale Importsymbole geprüft. Kein entfernter Export der drei neu gebauten Bibliotheken. 329 Dateien bytegleich zu Test67. Die statische Prüfung der acht gfx1151-Symbole ergibt identische Ergebnisse für internes HIP-Archiv und fertiges Studio-Paket. |
| Scanner | PASS. Microsoft Defender ohne Fund bei sieben Prüfungen. ClamAV ohne Fund bei 336 Dateien einschließlich ZIP. [Versionen und Prüfsumme](../verification/test68/complete.json). |
| Geräteabnahme | NOT_RUN. Reale Radeon, Studio-Modell, numerische Vergleiche, Bildqualität, Zeit bis zum ersten Token, vollständige Durchsatz- und Speicherabnahme stehen aus. |
