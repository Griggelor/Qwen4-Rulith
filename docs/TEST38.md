# Test38 · Muse Glimmer 1.5 und Mistral Nano

20. Dezember 2026 · [Studio-Anleitung](TEST38_STUDIO.md) · [Test37 auf der 8060S](TEST37_RESULTS.md) · [Messprotokoll](BENCHMARK_PROTOCOL.md) · [Stand](STATUS.md)

**Test38 ist ein experimentelles Windows-Paket für Strix Halo.** Muse kann Rechenarbeit bei ungenutzten DFlash-2-Ausgaben einsparen. Nano beginnt mit kürzeren MTP-Vorschlägen und kann bei passenden Folgefragen frühere Laufzeiten berücksichtigen. Das Chat-Lexikon und die Phrasensuche werten mehr vom verfügbaren Chat aus. Beide Modelle nutzen dieselbe HIP-Engine. Für den ersten Gerätetest sind G2 und N3 mit Folgefragen am aussagekräftigsten.

## Ausgangslage und Entscheidung

[Die Test37-Serie](TEST37_RESULTS.md) ergab bei Muse 13,35 tok/s ohne und 21,23 tok/s mit DFlash-2. Nano erreichte 28,50 tok/s ohne und 30,90 tok/s mit Auto-MTP. Die beiden Nano-Auto-Prozesse liefen beide mit Maximum drei. Es waren unterschiedlich lange Antworten mit jeweils höchstens einem kalten Prefill. Diese Werte dienen der Orientierung. Die [ersten 46 Antworten aus Test38 auf der Radeon 8060S](TEST38_RESULTS.md) sind getrennt nach Modell, Konfiguration und beobachteter Last ausgewertet.

| Beobachtung in Test37 | Änderung in Test38 | Was auf dem Gerät zählt |
| --- | --- | --- |
| Muse erzeugte fünf Zeilen und übergab drei Vorschläge | Grenzen getrennt ausweisen und nur benötigte Zeilen projizieren | Quelle der Grenze, ausgeführte Breiten, Zeit und Ergebnis mit drei bzw. vier Vorschlägen |
| Nano erreichte bis zur Prüfentscheidung 31,32 / 31,15 / 28,73 tok/s bei Breite eins / zwei / drei | Erst kurze Breiten untersuchen und seltenere Tiefen später erneut messen | Gesamte Antwortzeit, Breitenverteilung, Zeit nach einer Folgefrage |
| 52 übernommene Token aus exakter Suche, 12 aus Lexikon, 2 aus Phrasen | Größerer Ausschnitt, weniger Verdrängung, rollende Prüfung | Zusätzliche angenommene Token gegenüber Suchzeit und vergeblichen Prüfrunden |
| Im Ziel-Decode lagen rund 80 % der gemessenen Rundenzeit bei Muse und 79 % bei Nano | Optionaler Zeitvergleich für konkrete Matrixgrößen | Engpass mit einem separaten GPU-Profil bestätigen |

## Muse · ganze Attention, begrenzte Projektion

Der [Server](../research/test38/engine.patch) ermittelt die nutzbare Breite aus Nutzerwunsch, initialisierter Breite, Laufzeitlimit, passender Slot-Tabelle, gewählter Breite, verbleibenden Positionen und Ziel-Batch abzüglich eines Platzes für die Zielziehung. Die [Obergrenze](../research/test38/muse38.h) kann bei Unterschreiten des Minimums auf null fallen. Der bisherige zusätzliche Versuch mit einer höheren Breite bei Sampling darf diese Grenze bei Muse nicht umgehen. Test38 erzwingt keine vierte Position.

`Q4R_MUSE38_LIMIT` protokolliert die ersten vier Entscheidungen und danach jede 128. Entscheidung im Thread. `runtime` enthält die Laufzeitgrenze, `table` die ausgewählte Tabellengrenze, `selected` den vorgelagerten Vorschlag des Servers und `chosen` die endgültige Obergrenze. `2147483647` bedeutet hier unbegrenzt. `Q4R_ROUND36 source=dflash2` zeigt die tatsächlichen Prüfrunden. Ein niedriger Wert am Antwortende kann am Restbudget liegen.

Der nichtkausale Decoder verarbeitet weiterhin sämtliche Zeilen des Rauschblocks. Jede Zeile kann frühere Positionen beeinflussen. Erst hinter dieser Berechnung schneiden wir die Eingabe für den Ausgabekopf und den Selektor zu. Die bekannte Ankerposition und die ungenutzten Endpositionen werden für das kompakte Ausgabeformat aufgefüllt. Die Präfixlänge geht in die Entscheidung zur Wiederverwendung des Graphen ein. Decoder-KV und die Prüfung durch das Zielmodell bleiben vollständig.

Bei fünf Zeilen und drei prüfbaren Vorschlägen entfallen gegenüber Test37 **eine von vier Projektionen** und die zugehörige Selektorarbeit. Daraus lässt sich keine prozentuale Verkürzung der Gesamtlaufzeit ableiten. Bei vier Vorschlägen bleibt die Projektion aus Test37 aktiv. Der neue Pfad verlangt das zugelassene Muse-Paar, kompakten Transport, eine Sequenz, passende zusammenhängende Daten und kompatible Ausgaben ohne angeforderte Rohlogits. Andernfalls gelten die vorhandenen Rückfallpfade. Beim Vergleich drei gegen vier muss sich die zusätzliche Verifikation lohnen. Unter den Häufigkeiten aus Test37 und bei hypothetisch 60 % Annahme der vierten Position liegt die Schwelle bei rund 6,5 ms Mehrkosten pro Runde.

## Nano · lernende Wahl der Breite

Der [Regler](../research/test38/nano38.h) greift beim passenden kurzen Auto-MTP-Textpfad mit einem Slot, ohne Projektor und mit Standard-Seed. Er startet bei eins. Die Stichprobenzähler für eins und zwei sollen je vier und für drei zwei Beobachtungen erreichen, soweit die jeweilige Breite verfügbar ist. Spätere Versuche mit einer lange ungenutzten Breite können nach über 192 statt 96 Schritten erfolgen. Gemessene Ausbeute und Zeit entscheiden weiterhin über die gehaltene Breite. Die bisherigen Wege für explizite Seeds, breite Profile und andere Modellfamilien bleiben erhalten.

Bei einer Folgefrage darf pro Breite ein gültiger Zeitmittelwert mit dem Gewicht einer Beobachtung und dem neutralen Ertrag eines Tokens starten. Frühere Trefferquoten, Zufallszustände, Vorschläge und Chat-Tabellen werden nicht übertragen. Dazu muss die vorige Antwort sauber abgeschlossen sein. Der Text im selben Slot muss sich bei aktivem Prompt-Cache vollständig als unverändertes Präfix der längeren Anfrage wiederfinden. Weitere Bedingungen sind passende Einstellungen, Kontextbereich und Obergrenze. Abbruch, Verkürzung, Wiederherstellung, Medien, aktive Grammatik, Bias oder LoRA verhindern die Übernahme. Das ist eine konservative Prüfung ohne Annahme einer Chat-ID. `prior=1` meldet die Freigabe und `widths` die Zahl wirklich übernommener Werte.

[Der Parser](../research/test38/draftmax38.h) protokolliert für die explizite CLI-Option `--spec-draft-n-max` Anzahl, ersten und letzten Wert, Konflikt, MTP-Modus, Eingriff und Ergebnis. Normalerweise gilt weiterhin der letzte Wert. Der Server kann aus der Reihenfolge allein nicht erkennen, welche Komponente den Wert angefügt hat. Studio bleibt unverändert. N4 erfordert `requested=4 initialized=4` und die Bestätigung der Konfiguration. Der kurze Regler kann anschließend mit `effective=3 wide=0` arbeiten. N4 bezeichnet hier die Ladeeinstellung. Erst die Rundenzähler belegen eine tatsächlich geprüfte Breite.

## Chat-Lexikon und Phrasen

Die exakte Suche hat Vorrang. Danach bewertet der Server häufige Fortsetzungen und schließlich Phrasen mit einer Änderung. Jede Quelle hat eigene Zähler und Pausen bei ungünstigem Ertrag. Die zusätzliche Suche setzt den zugelassenen Nano-Textpfad und aktiven Lookup voraus. Der normale MTP-Pfad bleibt verfügbar. Jede angebotene Fortsetzung muss die Prüfung durch das Zielmodell bestehen.

- **Häufige Fortsetzungen.** Das Lexikon lernt beim ersten Zugriff aus bis zu 16.384 statt 2.048 zurückliegenden Positionen, später höchstens 128 neue Positionen je Aufruf. Vier Tabellen für zwei bis fünf Vorgängertoken haben je 8.192 Fächer mit je zwei Schlüsseln. Der vollständige Schlüssel muss übereinstimmen. Von zwei möglichen Folgetoken braucht der Gewinner mindestens drei Treffer, 75 % Anteil und mindestens den doppelten Zähler des anderen. Bis zu drei Token werden vorgeschlagen. Ein rollendes Fenster teilt sich die Prüfung der Token über alle vier Längen.
- **Veränderte Formulierungen.** Der Phrasenindex betrachtet beim Start bis zu 16.384 statt 4.096 Positionen und vier statt zwei Fundstellen je Fach. Der Vergleich prüft die tatsächlichen IDs. Er erlaubt eine Ersetzung, Einfügung oder Löschung und liefert bis zu zwei Token. Lediglich ähnliche Bedeutung genügt nicht. Das rollende Fenster verwendet bereits geprüfte IDs erneut. Phrasen erhalten einen eigenen, vom 128er-Limit des Lexikons unabhängigen Index.
- **Gültigkeitsbereich.** Die Tabellen entstehen erst bei Bedarf. Sie belegen zusammen 2.490.472 Bytes, rund 2,38 MiB gegenüber 295.016 Bytes in Test37, zusätzlich zur exakten Suche. Der Server baut sie für die aktuelle Anfrage aus dem mitgegebenen Verlauf und bestätigten Token auf. Sonder-, Rollen- und Mediengrenzen unterbrechen die Suche. Es gibt keine eigene Speicherung von Denktext, keinen dauerhaften Chat-Speicher und kein zusätzliches neuronales Modell. Frühere Formulierungen können bei Folgefragen wieder helfen, soweit sie im erneut übergebenen Verlauf stehen.

### Offline-Vergleich

[Die Auswertung](../verification/analysis37/coverage.py) ersetzt Wörter und Satzzeichen in den öffentlichen Projekttexten durch fortlaufende IDs. Der erste Fall verwendet die Studio-Anleitungen 34 und 35 als Verlauf für 36. Der zweite verwendet Test35-Ergebnisse und Test36-Plan als Verlauf für den Test36-Bericht. [Der C++-Test](../verification/analysis37/coverage.cpp) kennt an jeder Position nur den bis dahin gelesenen Text und wählt die erste Quelle mit einem Angebot. Die Zellen zeigen **korrektes erstes Element / Angebote**. Eingesetzt wurden dieselben öffentlichen Dateien und die jeweiligen C++-Implementierungen aus Test37 und Test38.

| Probe mit Verlauf | Stand | Exakt | Lexikon | Phrasen | Gesamt |
| --- | --- | ---: | ---: | ---: | ---: |
| Anleitung, 2.987 davor, 1.125 geprüft | Test37 | 130 / 152 | 24 / 28 | 19 / 26 | 173 / 206 |
| Anleitung | Test38 | 130 / 152 | 46 / 60 | 16 / 23 | 192 / 235 |
| Technik, 5.182 davor, 3.544 geprüft | Test37 | 80 / 115 | 43 / 48 | 3 / 7 | 126 / 170 |
| Technik | Test38 | 80 / 115 | 71 / 85 | 3 / 8 | 154 / 208 |

Insgesamt waren 299 von 376 und danach 346 von 443 Erstvorschlägen richtig. Die zusätzlichen 67 Angebote ergeben 47 weitere richtige und 20 weitere falsche Erstvorschläge. Die Trefferquote je Angebot sinkt von 79,5 auf 78,1 %. Beim Lexikon allein steigt die Trefferzahl von 67 auf 117, die Quote sinkt von 88,2 auf 80,7 %. Die Phrasensuche kommt seltener zum Zug, wenn das Lexikon vorher trifft. Diese Probe enthält weder den Original-Tokenizer noch die Online-Auswahl nach Zeit oder die Verifikation durch Nano. Eine schnellere Ausgabe ist damit noch nicht belegt.

### Beitrag der einzelnen Quellen

[Eine zweite Messung](../verification/analysis38/sources.py) schaltet Lexikon und Phrasenindex unabhängig voneinander zu. Alle vier Fälle behalten die exakte Suche. In der letzten Spalte zählt die Länge des richtigen Anfangs bis zum ersten falschen Element, aufsummiert über alle geprüften Positionen. Bei drei korrekten Elementen sind das drei Treffer. Überlappungen sind möglich.

| Quellen über beide Texte | Test37 richtig / angeboten | Test38 richtig / angeboten | Richtige Präfixelemente Test37 → Test38 |
| --- | ---: | ---: | ---: |
| Nur exakt | 210 / 267 | 210 / 267 | 506 → 506 |
| Exakt + Lexikon | 277 / 343 | 327 / 412 | 591 → 658 |
| Exakt + Phrasen | 232 / 300 | 232 / 301 | 546 → 546 |
| Alle drei | 299 / 376 | 346 / 443 | 631 → 692 |

In diesen beiden Texten kommt der Zuwachs aus dem Lexikon. In Test38 ergänzt die Phrasensuche nach dem Lexikon 19 richtige Erstvorschläge bei 31 zusätzlichen Angeboten. Ohne das Lexikon liefert die größere Phrasentabelle hier genau einen zusätzlichen Fehlversuch. Ihr Vorteil auf Distanz zeigt sich bisher in der gezielten synthetischen Probe. Für die nächste Entscheidung die Kosten der Phrasensuche bei kurzen und langen Chats getrennt vergleichen.

| Kontrollprobe | Test37 | Test38 |
| --- | ---: | ---: |
| [25.263 synthetische Positionen](../verification/analysis38/history.cpp), Zugriffe auf den Verlauf bei erster Lexikonsuche | 30.730 | 16.405 |
| Übersprungene Positionen beim Aufbau | 23.213 | 8.877 |
| Richtig vorgeschlagene Folge im Lexikon / bei einer geänderten Phrase, in Token | 0 / 0 | 3 / 2 |
| Zugriffe der Phrasensuche bei eigenem Start | 16.388 | 16.423 |
| [20.000 unterschiedliche Token](../verification/test38/test_lex38.cpp), verdrängte Einträge bei 79.982 Beobachtungen | 71.790 | 27.240 |

Der erste Test38-Entwurf brauchte für die gleiche geänderte Phrase 65.572 Zugriffe. Das rollende Fenster reduziert diese Zahl auf 16.423. Der größere Index kostet weiterhin Aufbauzeit. Bei einem lokalen Linux-Lauf lagen die Mediane für Anlegen und erste Lexikonvorhersage nach vier Aufwärmversuchen und 31 Messungen bei 0,15 und 2,84 ms. Im Windows-Build lagen dieselben Mediane bei 0,17 und 2,12 ms. Die Messung enthält weder den Phrasenaufbau noch die DLL-Prüfung des echten Vokabulars. Laufzeiten hängen vom Rechner ab. Bei echter Nutzung sind `startup_us` und die gesamte Suchzeit der relevantere Vergleich. Die Startzeit ist in `Q4R_CHAT37 search_us` bereits enthalten.

## Gegenproben und Messverfahren

Die [Studio-Anleitung](TEST38_STUDIO.md) benötigt keine zusätzlichen Schalter. Für isolierte Entwicklervergleiche den Serverprozess je Variante neu starten und alle übrigen Einstellungen gleich lassen.

| Gegenprobe | Wirkung |
| --- | --- |
| `Q4R_MUSE_PREFIX38=0` | Vollständige Projektion hinter dem Anker aus Test37. Mit gleichem Block und gleicher Verifikationsgrenze vergleichen. |
| `Q4R_NANO_LEARN38=0` | Bisherige Reihenfolge und Regler ohne neuen Zeitstartwert verwenden. |
| `Q4R_NANO_LEX37=0` und `Q4R_NANO_PHRASE37=0` | Nur exakte Suche als zusätzliche Quelle. Danach Lexikon allein, Phrasen allein und beide mit sonst gleichem N3-Regler vergleichen. |
| `Q4R_SHADOW32=1` | Suchkandidaten zählen, ohne sie zur Verifikation anzubieten. Suchkosten bleiben bestehen. |
| `Q4R_DUPLICATE_MAX38=first` | Expliziter Vorrang des ersten Werts nur bei genau zwei widersprüchlichen CLI-Werten 3 und 4, reinem MTP und kompatiblem Minimum. Auch die Reihenfolge 3 vor 4 ist möglich. Der Parser läuft vor der Modellerkennung. Kein Standard für Studio. |
| `Q4R_PHASE38=1` | Zusätzliche Synchronisation für einzelne Zielmodell-Aufrufe. Separater Diagnoseprozess, niemals als Geschwindigkeitslauf werten. |

[Die Phasenmessung](../research/test38/phase38.h) berücksichtigt einen Slot ohne vorhandenen Auswertungs-Callback. Bei einer bis vier Zeilen und vollständiger Ausgabe wird je Größe der dritte passende Aufruf gewählt. Für 32–511, 512–2.047 und ab 2.048 Zeilen zählt je Bereich der erste Aufruf. Das ergibt bis zu sieben Versuche pro Familie und Thread im Prozess. Ein Neuladen im selben Thread setzt das Budget nicht zurück. Die Größen beschreiben die Form und erlauben keine eindeutige Zuordnung zu Prefill oder Verifikation. Die synchronisierten Host-Intervalle enthalten Wartezeiten und können den Ausführungsplan verändern. Die gleichzeitigen älteren Diagnosezeilen nicht addieren.

[Der Logauswerter](../verification/analysis38/evidence38.py) liest einen vollständigen Einzelprozess mit einem Slot. Er liefert bekannte Kategorien und Zahlen, ordnet Lexikonstart und Regler-Reset dem Anfrageabschluss zu und prüft Zählersummen, Grenzwerte und Widersprüche. `n4_admission38` betrifft die Zulassung des kurzen N4-Profils. `exclude_timing38` kennzeichnet erkannte Synchronisierungen und unvollständige oder inkonsistente Protokolle. Fehlende Marker belegen keine erfolgreiche Ausführung. Bei den sechs älteren Prozessen erkannte der Auswerter erneut 20 Antworten, einen Prozess ohne Antwort, keine fehlerhaften Datensätze und keinen eigenständigen N4-Lauf. Die privaten Protokolle gehören nicht ins Repository.

## Paket und Herkunft

| Gegenstand | Geprüfter Stand |
| --- | --- |
| [GitHub-Artefakt](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50553874275/artifacts/17336557282) | `Test38-Studio-gfx1151.zip` · 260050218 Bytes · SHA-256 `7b9bce0689b58b3fad0c21782a529bf6281493e87e216337c49c83cc7c0338db` |
| Studio-ZIP im Artefakt | `Qwen4-Rulith_Portable_gfx1151_Test38-Studio.zip` · 260050010 Bytes · SHA-256 `6fa4af48b68a212d875ab373ed2801cf9ff5688aec7e7dbed81ee54062e03a75` |
| [Windows-Build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50553874275) | [Quellstand a0d9ff79](https://github.com/Griggelor/Qwen4-Rulith/commit/a0d9ff791740272d25970d77f239043d6c7b5b88) · Artefakt 17336557282, Aufbewahrung bis 19. Januar 2027 (MEZ) vorgesehen |
| [Quellen und SDK](../source-lock.json) | Windows x64, gfx1151. Rulith-Rezept `d878c07985f02e554767f16305b27e32f7e2035a`, Engine `a789d30647934854d4c35743a88fe3278cea4937`, TheRock / ROCm `10.2.0a20260925` |
| [Eingangsprüfung](../research/test38/build.py) | Für den Wiederaufbau wird [Test37](TEST37.md) mit 594 Nutzdateien benötigt. SHA-256 des inneren ZIP `add7e33c9ac15e13fbacdb47e56f9bc98871b757a01e59af7725bed9a74e2990`. Der Nutzer braucht nur das Test38-Paket. |
| [Quellprüfung](../research/test38/stage.py) | Der [Workflow](../.github/workflows/test38.yml) rekonstruiert Test37. Alle bisherigen Einträge sowie der separat fixierte Argumentparser werden vor der Änderung abgeglichen. Der Patch bearbeitet elf Dateien, vier Header kommen hinzu. `licenses/test38-source.json` enthält die Hashes. |
| Inventar | 596 Nutzdateien plus `portable-manifest.json`. Gegenüber Test37 ändern sich `START_HIER.txt` und unter `hip` die Bibliotheken `llama-common.dll`, `llama-server-impl.dll`, `llama.dll` und `mtmd.dll`. Hinzu kommen `licenses/test37-manifest.json` und `licenses/test38-source.json`. Die vorhandenen Laufzeitbibliotheken, Lizenzhinweise, `.kpack` und `ds41` gehören weiter zum Paket. |

## Prüfumfang

| Prüfung | Ergebnis |
| --- | --- |
| [Erster Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50553028191) | FAIL beim Löschen einer temporären synthetischen Datei nach erfolgreichem Muse-Vergleich. Keine Auslieferung. Die [Testumgebung](../verification/test38/fixture.py) wiederholt nur die Verzeichnisbereinigung bei Zugriffs- und Freigabefehlern unter Windows, mit fester Grenze. |
| Lokaler Aufbau und [Reglertests](../verification/test38/replay.py) | PASS für Rekonstruktion der 15 Änderungen und Zurückweisung abweichender Eingaben. Geprüft wurden unter anderem Abbruchbedingungen, Startbreite, Wechsel der besten Breite, Zeitübernahme, Seeds, Grenzen, Kollisionen, Sondertoken und Reglertrennung. C++-Tests zusätzlich lokal mit AddressSanitizer und UndefinedBehaviorSanitizer, Lecksuche aus. |
| [Prüfung der Tokenziehung](../verification/analysis37/verifier.py) | PASS für den extrahierten Serverpfad, elf Umgehungsbedingungen und 60.000 synthetische Vergleiche bei Breiten eins bis drei mit identischer Zielziehung und identischem Fortschritt des Zufallsgenerators. Alle Annahmelängen von null bis zur jeweiligen Breite kamen vor. |
| [Analyse](../verification/analysis38/test_evidence38.py) | PASS für fünf neue und 15 ältere Python-Tests. Die beiden öffentlichen Textreihen sind zwischen den Versionen bytegleich. Die Einzelvergleiche der Quellen wurden lokal wiederholt. |
| [Windows-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50553874275) | PASS für Build, Inventar, synthetische CPU-HTTP-Vergleiche mit Nano und Muse, Tokenizer und Vorlagen sowie Ablehnung einer unpassenden DFlash-2-Kombination. Vier CLI-Fälle am ausgelieferten Server bestätigt. Bei 4 gefolgt von 3 gilt regulär 3, mit explizitem Vorrang des ersten Wertes 4. 4 gefolgt von 0 bleibt 0. 3 gefolgt von 3 bleibt 3. |
| [Isoliertes Muse-Testpaar](../verification/test38/native.py) | PASS für zwei Anfragen zu je 32 Token, einschließlich Folgefrage. Der Viererblock blieb vollständig. Mit und ohne verkürzte Projektion waren die Greedy-Ausgaben identisch zum Zielmodell. Auch die Zähler (angeboten, angenommen, geprüft) stimmten pro Grenze überein. Bei Grenze zwei waren es (37, 12, 19) und (29, 16, 15), bei Grenze eins (19, 12, 19) und (16, 15, 16). Die Phasenmessung wurde mit 81, drei und zwei Zeilen ausgelöst. Die kleine Modellvariante läuft in einem getrennten Server. Die Produktions-DLL enthält keine Testfreigabe. |
| [Unabhängige Archivprüfung](../verification/analysis38/package.py) | PASS für GitHub-Digest, beide ZIP-Ebenen, alle Einträge und Größen, Build-Commit, Vorgängermanifest, 15 lokale Quellhashes und Diagnosemarker in den Bibliotheken. Das Manifest meldet je 23 x64-PE-Dateien und 4.275 lokal geprüfte Importsymbole unter `hip` sowie 4.321 unter `ds41`. Dynamisches Nachladen bleibt nur teilweise getestet. |
| Originalgewichte und Radeon 8060S | PASS für den [ersten Studio-Betrieb mit INT4 und MXFP4](TEST38_RESULTS.md). Kontrollierte Vergleiche, tatsächliche Kernel, Qualität, Zeit bis zur Ausgabe, Stabilität bei Langkontext und Fortsetzung nach Abbruch sind offen. Keine neue GPU-Freigabe für Qwen4 oder Flash-Next. DeepSeek bleibt eingefroren. |

### Nachvollziehen für Entwickler

Die folgenden Befehle verwenden den Repository-Stamm. `STAGED37` und `STAGED38` stehen für getrennte Engine-Quellbäume nach den jeweiligen Schritten im Windows-Workflow. Die Offline-Vergleiche laufen unter Linux mit Python und einem C++17-Compiler. Der synthetische Langchat-Vergleich benötigt nur das Repository, Git und den Compiler.

```bash
python verification/analysis38/history.py g++
python verification/analysis38/sources.py "$STAGED37" g++
python verification/analysis38/sources.py "$STAGED38" g++
python verification/analysis37/coverage.py "$STAGED37" g++
python verification/analysis37/coverage.py "$STAGED38" g++
python verification/test38/replay.py "$STAGED38" g++
python verification/analysis37/verifier.py "$STAGED38" g++
python -m unittest discover -s verification/analysis38
python verification/analysis38/package.py Test38-Studio-gfx1151.zip Test37-Studio-gfx1151.zip "$STAGED38" 7b9bce0689b58b3fad0c21782a529bf6281493e87e216337c49c83cc7c0338db a0d9ff791740272d25970d77f239043d6c7b5b88
```

## Entscheidung nach dem Gerätetest

1. G2 und N3 bei identischem Startkontext samt Folgefragen wiederholen. Auf richtige Fortsetzung und tatsächliche Ausführung achten. Bei Muse festhalten, ob drei oder vier Vorschläge überprüft werden. Bei N4 zuerst die Ladegrenze bestätigen.
2. Jeweils eine Änderung isolieren. Wichtig sind die Zeit bis zur ersten sichtbaren Ausgabe, die gesamte Antwortzeit, die angenommenen Token je Quelle, die Verifikationsdauer und die Startkosten des Lexikons. Bei zu vielen Fehlversuchen die Eintrittsschwelle je Kontextlänge und die Zahl der angebotenen Token prüfen. Ein zusätzlicher kleiner Drafter müsste seine Rechen- und Speicherzeit gegenüber diesem Pfad verdienen.
3. Bei kaltem Prefill 2K, 8K und etwa 25K getrennt sowie physische Batchgrößen 512 und 2.048 mit sonst identischen Einstellungen untersuchen. Für Nano die beobachteten indizierten MXFP4-Operationen und die Gruppierung der Experten messen. Für Muse Zielmodell und Selektor getrennt betrachten. Die in der [bisherigen Untersuchung](TEST36_PLAN.md) betrachteten alternativen Kernel benötigen einen Nachweis des echten Gerätepfads und der numerischen Übereinstimmung. In Test38 bleiben die vorhandenen HIP-Kernel und die Quantisierung erhalten.
