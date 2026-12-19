# Test36 · Muse Glimmer 1.5 und Mistral Nano

19. Dezember 2026 · [Studio-Anleitung](TEST36_STUDIO.md) · [Test35-Messungen](TEST35_RESULTS.md) · [Entwicklungsplan](TEST36_PLAN.md) · [Aktueller Stand](STATUS.md)

**Test36 ist ein experimentelles Windows-Paket für gfx1151.** Der Test35-Abbruch beim Laden von `inkling2` ist im Quellcode behoben. Die Windows-Prüfungen verwenden synthetische Modelle. Auf der Radeon 8060S stehen die Originalgewichte, die Ausgabequalität und die Zeitmessungen noch aus. Aus Test35 stammen die Nano-Einzelwerte 28,95 tok/s ohne Draft, 35,37 mit Auto 3 und 31,45 mit angefordertem Maximum 4. Der physische Batch und der Anteil wiederverwendbarer Textpassagen unterschieden sich. Diese Werte dienen nur zur Orientierung.

## Paket und Herkunft

| Gegenstand | Nachweis |
| --- | --- |
| [GitHub-Artefakt](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50518349891/artifacts/17321593680) | `Test36-Studio-gfx1151.zip` · 259957878 Bytes · SHA-256 `6e6ae2e55f397836583e4230becfb6033bcd0121fcdfbed4106e4282e2158abf` |
| Studio-ZIP im Artefakt | `Qwen4-Rulith_Portable_gfx1151_Test36-Studio.zip` · 259957670 Bytes · SHA-256 `d249e5b7eb2513c0f318e313de3e3c3f333837630a1b6d91778d1cb4194f3058` |
| [Windows-Build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50518349891) | [Quellstand 67a3f19d](https://github.com/Griggelor/Qwen4-Rulith/commit/67a3f19d9015c096c036e0b87ff6ae3ad6882d0a) · Artefakt 17321593680 · vorgesehen bis 18. Januar 2027 |
| [Basis](../source-lock.json) | Rulith-Rezept `d878c07985f02e554767f16305b27e32f7e2035a`, Engine `a789d30647934854d4c35743a88fe3278cea4937`, TheRock / ROCm `10.2.0a20260925`, Windows x64, gfx1151 |
| [Eingang](../research/test36/build.py) | [Test35](TEST35.md) mit 590 Nutzdateien, SHA-256 des inneren ZIP `a5cdd9d7990b00ff256af1e8162e03886b9f4bf54443feb74ccc9ab8a2d7e617`. Der Wiederaufbau benötigt dieses Eingangsartefakt. |
| [Quellprüfung](../research/test36/stage.py) | Das [Buildrezept](../.github/workflows/test36.yml) rekonstruiert Test35. Alle attestierten Dateien und zwei weitere Basisdateien werden vor dem Patch geprüft. Der [Patch](../research/test36/engine.patch) ändert zehn Dateien, drei Header kommen hinzu. `licenses/test36-source.json` enthält die Hashes. |
| Inventar | 592 Nutzdateien plus `portable-manifest.json`. Geändert wurden `START_HIER.txt` und unter `hip` die vier DLLs `llama.dll`, `llama-common.dll`, `llama-server-impl.dll` und `mtmd.dll`. Neu sind `licenses/test35-manifest.json` und `licenses/test36-source.json`. Bestehende Laufzeitbibliotheken, Lizenzen und die Verzeichnisse `.kpack` und `ds41` bleiben im Paket. |

## Prüfergebnisse

| Prüfung | Ergebnis und Reichweite |
| --- | --- |
| Lokaler Patch und Replay | PASS. Alle 13 Dateien bytegenau verglichen. Eine erneute Anwendung auf veränderte Eingaben wurde abgewiesen. [C++-Prüfungen](../verification/test36/replay.py) und [Regler-Replay](../verification/analysis36/short_replay.py) auch mit AddressSanitizer und UndefinedBehaviorSanitizer. Die Simulation deckt Gewinner bei 1/2/3, Wechsel der Annahmequote, ungültige Zeiten und Resets ab. |
| [Geliehene Zeilen](../verification/analysis36/rows.cpp) | PASS im isolierten Linux-Hosttest. Größen, Startpositionen, Überlauf, Sequenzen, gemischte Positionsformate, Offsets und Freigabe mit Speicherprüfungen. Der isolierte Link lässt die RTTI-Prüfung für virtuelle Zeiger aus. |
| Komplettes Windows-Paket | PASS. Native HIP-Kompilierung, Importprüfung der lokalen Bibliotheken, Launcher, vorhandene Rückfallpfade, Archiv und Dateihashes. Nach dem Download stimmen der veröffentlichte SHA-256, das innere Archiv, die 592 Nutzdateien, die eingebettete Test35-Stückliste und alle 13 geänderten Engine-Dateien mit dem geprüften Stand überein. Das Produktionsmodul enthält keinen Testmarker. Das entpackte Paket umfasst 795.067.024 Bytes einschließlich Manifest. Für je 23 x64-Programme und Bibliotheken wurden 4.272 lokale Importsymbole unter `hip` und 4.321 unter `ds41` geprüft. Dynamisch geladene Komponenten sind nur teilweise geprüft. |
| Nano auf Windows-CPU | PASS. [Kleine AR-/MTP-Modelle](../verification/test33/smoke.py) mit Checkpoint und Rollback. [Paarvergleiche](../verification/test34/verify.py) mit F16- und Q8_0-KV, Referenz, Grenzen 3 und 5, gemischter Annahme und Fortsetzung. Die kleinen CPU-Modelle prüfen den Graphen. Den geräteabhängigen kurzen 4er-Fall deckt separat der Regler-Replay ab. |
| [Muse-Ziel](../verification/test35/muse_smoke.py) und [BPE](../verification/test36/inkling.py) | PASS auf dem verpackten Server. Kleine F32-Fortsetzungen sowie Token-IDs für konkurrierende Merges, vollständige Wörter, Leerzeichen, CRLF, Ziffern, Unicode, Sondertoken und Rollenwechsel geprüft. Der Schalter `add_bos_token` wurde mit fehlender, aktiver und inaktiver Angabe geprüft. GPT4O-Kontrolle bestanden. Unbekannter anderer Typ abgelehnt. |
| [DFlash-2](../verification/test36/muse_pair.py) | PASS für Ausführung und Ablehnungen. Die Studio-DLL weist das unpassende kleine Paar zurück. Nur in einer isolierten DLL wurden die erwarteten Dimensionen an eine synthetische 4-Schicht-Referenz und einen 5-Schicht-Assistenten angepasst. Bei zwei Antworten à 32 Tokens pro Variante einschließlich Folgeanfrage entsprechen die Token-IDs mit und ohne Kopieroptimierungen exakt dem Zielmodell. Beide CLI-Schreibweisen liefen. Je Antwort wurden 87 Vorschläge in 30 Runden verifiziert, alle abgelehnt. Der [Zusatztest](../verification/test36/mixed.py) prüft den Fall mit Annahmen weiter unten. |
| [Offline-Auswertung](../verification/analysis36/evidence36.py) | Neun lokale Tests PASS, darunter Lücken, Doppelzählung, abgeschnittene Antworten, kumulative Zeiten, Graphstichproben und ungültige Zähler. Die vier alten Test35-Logs liefern wieder den ersten Muse-Fehler und vier Nano-Raten. Der Paketbau enthält die ersten fünf Auswertertests, der zusätzliche Windows-Lauf alle neun. Die zusätzlichen Offline-Tests und die Auswertung benötigen keine neue Engine. |

**Prüfhistorie.** Der [erste Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50516186533) stoppte nach dem Kompilieren bei einer kombinierten DLL-Zeichenkettenprüfung. Die tatsächlich unterstützten CLI-Namen werden nun über Serverstarts geprüft. Beim [zweiten Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50517409328) fehlte nur der isolierten Testkopie der Nachbarordner `.kpack`. Der Launcher meldete `incomplete_local_bundle`. Die [isolierte Prüfung](../verification/test36/synthetic.py) kopiert jetzt den vollständigen Verzeichnisbaum. Nach Fertigstellung des Studio-Archivs wird die Test-DLL separat kompiliert und nur in die isolierte Kopie eingesetzt.

### DFlash-2 mit angenommenen und abgelehnten Vorschlägen

[Zusätzlicher Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50519612248) am [Prüfstand f86bfc97](https://github.com/Griggelor/Qwen4-Rulith/commit/f86bfc97314b27af171f52def030dede26479609) **PASS**. Derselbe Engine-Quellstand wurde neu gebaut. Dieser Prüflauf hat kein weiteres Paket veröffentlicht. Nur die Ausgabematrix des synthetischen Testmodells wurde auf zwei gegenläufige Tokenzeilen begrenzt. Der Assistent verwendet dieselbe Projektion. Der Selektor und die Verifikation rechnen regulär.

| Anfrage | Präfix aus Cache | Neue Eingabetoken | Vorgeschlagen | Angenommen | Verifikationen | Gewertete Ausgabetoken |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Erster Text | 0 | 81 | 55 | 12 | 19 | 31 |
| Folge mit gemeinsamem Präfix | 81 | 3 | 43 | 16 | 15 | 31 |

Alle Varianten lieferten dieselben 32 Token je Antwort wie das Zielmodell allein. Getestet wurden beide Kopien aktiv, nur die Historienkopie ausgelassen und beide Optimierungen aktiv. Die Zähler stimmen in allen drei Varianten überein. Das erste Token fällt auf den Prefill. 19 + 12 und 15 + 16 ergeben jeweils 31 weitere Token. Die Folgeanfrage enthält auch eine Runde mit drei angenommenen Vorschlägen. Die [Offline-Prüfung](../verification/analysis36/evidence36.py) meldet für alle zwölf abgeschlossenen G2-Antworten aus beiden Paaren ausgeglichene Zähler. Die künstlich erhöhte Trefferwahrscheinlichkeit erlaubt keine Prognose für das Originalmodell.

**Noch offen.** Geräteprüfungen G0 und G2 mit dem Originalpaar, Vergleich der Token-IDs mit Stock, HIP-Dispatch und Laufzeiten, Nano MXFP4 samt realem MTP-Kopf, Verhalten bei langem Kontext, Abbruch, Kontextverschiebung und stochastischer Ausgabe sowie Regressionen Flash-Next und Qwen4 Q8_0 sind NOT_RUN. Die Testdateien bilden weder die vollständige BPE-Tabelle noch die echten quantisierten Gewichte nach. Das Verhalten der installierten Studio-Version bei der Wahl eines Assistenten wird erst am Gerät sichtbar.

## Muse

### Loader und Modellpaar

Der [inkling2-Zweig aus llama.cpp](https://github.com/ggml-org/llama.cpp/blob/f863e4313525bee97d44bd79749cb347f129d511/src/llama-vocab.cpp#L3017-L3021) nutzt GPT4O für die Vorzerlegung, lässt Leerzeichen unverändert, bevorzugt vollständige Vokabulareinträge und setzt keinen impliziten BOS. Explizite GGUF-IDs und Schalter haben Vorrang. Ein unbekannter anderer Typ muss weiterhin scheitern. Die Test35-Ursache lag vor der Ausführung der INT4-Matrizen.

Der Server versteht `draft-dflash2` als Alias von `draft-dflash`. Das geladene Modell bestimmt den Selektor. Bei explizit gewähltem Muse-DFlash prüft der Server, ob der passende Treiber tatsächlich initialisiert wurde. Ein fehlender oder unpassender Assistent darf bei dieser Anforderung keinen scheinbar erfolgreichen G2-Start erzeugen. Falls Studio schon vor dem Server auf reine Zielgenerierung wechselt, fehlen die positiven G2-Nachweise.

| Bedingung für das reale Textpaar | Geprüfte Werte |
| --- | --- |
| Ziel | `muse-glimmer`, 52 Schichten, Breite 6.656, 32 Query- und 2 KV-Köpfe |
| Assistent | `dflash`, 5 Schichten, Breite 6.656, 32 Query- und 8 KV-Köpfe. Nicht kausal, Anker aktiv, Top-K 16, Selektorrang 256, Faltung 2 / Gruppe 16 |
| Zuordnung | 202.048 Vokabulareinträge, gleiche Tokenzuordnung, Masken-ID 201818, Zielschichten 2 / 14 / 26 / 38 / 50 |
| Betrieb | Ein Slot, eine aktive Draftmethode, keine konkurrierende Methode. Modellblock 16, konfigurierte Vorschläge plus Anker müssen zusammen in logischen und physischen Draft-Batch sowie Kontext passen. |

Der Assistent sieht weiter den vollständigen konfigurierten nichtkausalen Block. Nur der CPU-Durchlauf durch die Kandidaten endet früher, sobald das zulässige Präfix feststeht. Nicht endliche Werte, ungültige Token-IDs und Vorgänger werden verworfen. Passt der Block am Kontextende nicht mehr, wird der Draft ausgelassen. Die tatsächliche Breite und Verifikation sind für jede Messung relevant.

### Speicherverkehr

Bei reiner, geprüfter Textgenerierung kann der Server die Kopie der gesamten Tokenhistorie auslassen. Für die fünf gebündelten Zwischenwerte kann [der interne Batch](../research/test36/muse36.h) zusammenhängende Zeilen direkt aus dem bestehenden Puffer übernehmen. Voraussetzung sind Sequenz 0, lückenlose Textpositionen, passende Encoderbreite und keine zusätzlichen Sequenzen, gemischten Eingaben oder Zustandsdaten. Der Eigentümer hält den Puffer bis zur Rückkehr von `llama_process`. Danach wird die Sicht gelöscht. Andernfalls bleibt die bisherige Kopie erhalten.

Bei 2.048 Zeilen ergeben 5 × 6.656 × 2.048 × 4 Bytes genau **260 MiB pro vollständiger F32-Kopie**. Die beiden entfallenden Hostkopien bewegen zusammen 520 MiB Nutzdaten pro solchem Block. Das ist eine Größenrechnung. Die Extraktion der Schichten, das Zusammenführen der Werte und der Transport zum Backend bleiben bestehen. Die Zeitersparnis und die Änderung des Spitzenspeichers müssen gemessen werden.

### Weiterer Befund zur DFlash-2-Ausgabe

Der [Selektor im gepinnten DFlash-Graphen](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/models/dflash.cpp#L559-L639) kombiniert 16 Kandidaten-IDs und 16 × 16 Scores zu **272 F32-Werten je Kandidatenzeile**. `ggml_pad` erweitert die Zeile auf die Modellbreite von 6.656. Der [Kontext](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/llama-context.cpp) verwendet für die asynchrone NextN-Ausgabe `n_rows × n_embd × sizeof(float)`. Der [CPU-Leser](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/common/speculative.cpp) adressiert die nächste Zeile mit der Modellbreite als Schrittweite. Auch Test36 wahrt dieses Layout.

| Ein vollständiger 16er-Block einschließlich Anker | F32-Datenmenge |
| --- | ---: |
| 16 × 6.656 × 4 Bytes im derzeitigen Format | 416 KiB |
| 16 × 272 × 4 Bytes mit einheitlichen kompakten Zeilen einschließlich einer leeren Ankerzeile | 17 KiB |
| Rechnerische Differenz | 399 KiB pro Block |

Das ist ein zusätzlicher Ansatz für M6, unabhängig von den großen Prefill-Kopien. Auf der 8060S mit gemeinsamem Speicher ist die Differenz im Zeilenformat keine Messung des physischen Busverkehrs. Zuerst Dauer und Synchronisation des NextN-Abrufs für mehrere Breiten messen. Bei relevantem Anteil einen separaten, explizit dimensionierten Selektorpuffer erproben. Graph, Reservierung, Kopierlänge, Schrittweite und CPU-Leser gemeinsam anpassen. Das vollständige nichtkausale Rechnen sowie reguläre NextN-Embeddings unverändert lassen. Kandidaten-IDs, Scores und gewählten Pfad für jeden Vorgänger vergleichen, danach akzeptierte Präfixe, Cache und Fortsetzung. Ein bloß verkürzter zusammenhängender Lesezugriff auf die gepolsterten Daten würde ab Zeile zwei falsche Werte liefern.

## Nano

- **Kurzer Auto-Regler.** Für passende Nano-Modelle mit genau einer MTP-Methode, einem Slot und angefordertem sowie initialisiertem Maximum 4 kann der [kurze Pfad](../research/test36/nano36.h) die bereits vorhandenen Optimierungen bis zur tatsächlichen Breite 3 nutzen. Dafür wurden die Prüfung im Server und die zweite Sperre im MTP-Kopf angepasst. Echtes Wide, Replay, falscher Kopf, ungeeignete Sampling- und Medienfälle bleiben getrennt. Das Rollback-Budget bleibt auf die Initialisierung ausgelegt. Auf die Samplerkopie wird nur bei geeigneter Rücksetzbarkeit verzichtet.
- **Lernen während einer Anfrage.** Zuerst Tiefen 2, 1, 3 im jeweils zulässigen Bereich mit mindestens vier gültigen Beobachtungen prüfen. Die getrennten Mittel für Ausbeute und Zeit verwenden ab 12 Beobachtungen ein Gewicht von 1/12 für die neue Runde. Eine andere Tiefe muss die bisherige Bewertung um mehr als 3 % schlagen. Die Wahl bleibt regulär 16 Schritte bestehen. Ältere Alternativen kommen nach mehr als 96 Schritten erneut infrage. Der Regler schließt unter anderem Lookup-Runden und ungültige Zeitfenster aus. Der Regler passt seine Laufzeitstatistik an. Die Modellgewichte bleiben unverändert.
- **Vorhandene Chatgeschichte.** Ein zusätzlicher Index speichert je Schlüssel die vorherige Fundstelle. Die letzten sechs Token führen zu höchstens zwei Kandidaten. Der längere exakte Treffer von 6 bis 16 Token gewinnt. Höchstens drei bereits bestätigte Fortsetzungstoken können vorgeschlagen werden. Das Zielmodell prüft sie. Der Zusatzbedarf beträgt bei aktiver Suche 512 KiB für 131.072 weitere 32-Bit-Positionen. Der Index wird je Anfrage aufgebaut und bei verkürzter Historie verworfen. Frühere Chatbeiträge sind nutzbar, soweit sie im aktuellen Kontext stehen. Es gibt keine persistente Sammlung über Chats.
- **Graph.** Ein reiner NextN-Cache-Schreibvorgang ohne Ausgabebedarf und ohne angeforderte Embeddings kann den Aufbau des Ausgabekopfs überspringen. Kompakte Attention und geteilte Query-Bänder schließen sich aus. Bestehende Datentyp- und Formprüfungen bleiben wirksam. Die Modellquantisierung bleibt unverändert.

## Messung und gezielte Gegenproben

Beim regulären Studio-Test alle Schalter auf Standard lassen. Für eine Gegenprobe der Entwicklung jeweils nur eine Einstellung vor dem Prozessstart ändern. Die Sperren für inkompatible Modelle und Kontexte gelten weiter.

| Bereich | Messwert und Gegenprobe |
| --- | --- |
| Muse | `Q4R_MUSE36` zeigt die Initialisierung, die Möglichkeit zum Überspringen der Historie und beim ersten Einspeisen `borrowed`. `Q4R_MUSE_ROWS36=0` nutzt den bisherigen Kopierweg. `Q4R_MUSE_COPY_SKIP36=0` behält die Historienkopie. `Q4R_MUSE35_FEATURE_BATCH=0` trennt den älteren gebündelten Zugriff ab. |
| Nano | `Q4R_NANO_BOUND36=0` nimmt die zusätzliche Freigabe bei Maximum 4 zurück. `Q4R_NANO_LEARN36=0` verwendet den bisherigen kurzen Regler. `Q4R_NANO_SUFFIX36=0` deaktiviert den zweiten Kandidaten. `Q4R_NANO_STORE_HEAD36=0` erhält den Aufbau des Ausgabekopfs. Das Abschalten einer einzelnen Funktion rekonstruiert nicht den ganzen Test35-Stand. |
| Ausführung | `Q4R_ROUND36` gruppiert nach Quelle und tatsächlicher Breite. `target`, `mtp`, `lookup`, `dflash2`, `restore` und `replay` getrennt lesen. `through_us` endet bei der Verifikationsentscheidung und enthält Wartezeit. Für die Rate die gesamte Antwort verwenden. `reached` und `hit` zählen die ersten drei bedingten Positionen. |
| Abschluss | `Q4R_PROGRESS36` liefert kumulative Zwischenstände, sofern der Verifikationspfad den jeweiligen 128er-Schritt erreicht. Diese Fenster nicht summieren. `Q4R_TOTAL36` trennt verifizierte Ausbeute und zeitlich gewertete Token. `recovered` und `longer` zählen alternative Treffer vor der Verifikation. Der Nutzen ergibt sich erst aus den angenommenen Tokens und der Gesamtzeit. |
| Profiling | `Q4R_SHAPE36` zählt MXFP4-Knoten mit Expertengruppen und vorhandenen Indizes im Zielgraph. `Q4R_VERIFY_PHASE36=1` synchronisiert bei der dritten passenden Ausführung pro Zeilenzahl 1–4 ohne konkurrierenden Callback. `Q4R_PHASE35=1` prüft den großen Prefill. Diese Hostmessungen stören das Timing. Separate Durchläufe verwenden. Sie belegen weder den tatsächlich gestarteten HIP-Kernel noch seine Gerätezeit. |

[Auswerter](../verification/analysis36/evidence36.py) und [Tests](../verification/analysis36/test_evidence36.py) sind für die Entwicklung bestimmt. Ein kompletter Serverprozess mit einem Slot pro Eingabe. Die Ausgabe enthält nur zugelassene Zahlen und Kategorien. Die Ausgaberate verwendet `(gen − 1) × 1000 / gen_ms`. Der erste Token fällt auf den Prefill. Bei regulären Runden muss die Summe aus Runden plus angenommenen Vorschlägen zur gewerteten Ausbeute passen. Versuche nach einer Wiederherstellung werden getrennt behandelt. Unvollständige Logs, EOS-Kürzungen, Wiederholungen und fehlende Zähler dürfen keinen positiven Nachweis vortäuschen. Der Auswerter bildet Differenzen zwischen kumulativen 128er-Zwischenständen und weist die tatsächliche Intervalllänge aus. Fehlt ein Punkt, wird ein längeres Intervall ausgewiesen. Für Muse bleibt nur der letzte beobachtete Prozessstand für Auslesen, Anordnung, Einspeisen, Draft und Auswahl erhalten. Er kann vor dem Antwortende liegen. Die Rohzähler bleiben für die manuelle Prüfung maßgeblich. Den Laufzeitbericht kann die Entwicklung mit `Q4R_RUNTIME_LOG=0` abschalten.

## Nächste Entscheidungen nach den Geräteproben

Die Nummern verweisen auf das [Versuchsregister](TEST35_CANDIDATES.md). Jede Änderung zuerst gegen dieselbe Eingabe mit dem Referenzpfad prüfen. Bei abweichenden Token-IDs, falscher Fortsetzung oder fehlerhaftem Cache die Geschwindigkeitswertung aussetzen.

| Potenzial | Test36 und nächster Schritt |
| --- | --- |
| Muse M1 | Vollständigen Modellstart und lokale sowie globale Attention an der 2.048er-Grenze prüfen. Danach dichte FFN-, QKV- und Aufmerksamkeitskosten trennen. |
| Muse M2 / M5 | Zwei Hostkopien vermieden. Bei hohem Restanteil Extraktion, Verschachtelung und Einspeisung einzeln messen. Dann dieselben fünf Schichten direkt auf dem Gerät zusammenführen. Reihenfolge, Datenformat und Lebensdauer des Puffers absichern. |
| Muse M3 / M4 / M6 | Kosten des Assistenten und der Zielverifikation nach tatsächlicher Breite vergleichen. Nur den CPU-Kandidatenlauf begrenzen. Eine künftige adaptive Präfixwahl muss alle benötigten nichtkausalen Zeilen erhalten. Für eine weitere Kürzung erst Logits, Selektor und Rollback prüfen. |
| Nano N4 | Lernregler, kurzer 4er-Fall und zweiter Historientreffer sind messbar. Auto mit festen Tiefen 1, 2 und 3 vergleichen. Bei niedriger Annahme erst die Kosten einer vorübergehenden Zielrunde ohne Draft samt Wiedereinstieg messen. |
| Nano N2 / N5 | In Test35 entfielen in den untersuchten Fenstern rund 79–82 % der Zeit auf Zielaufrufe. Bei 2–4 Zeilen die echten MXFP4-Kernel, belegte Kacheln je Experte und vorzeitige Ausstiege verfolgen. Danach über gruppierte Zeilen oder neue Kachelgrößen entscheiden. |
| Nano N1 / N3 / N6 / N7 | Bei 512 und 2.048 physischen Zeilen GDP-Updates, Padding, Faltung, Auswahl der Sparse-Attention und Residualschreibvorgänge nach Zeitanteil ordnen. Volle Blöcke von der letzten Zeilenauswahl trennen. Keine Fusion ohne Vergleich der Zustände nach Abbruch und Wiederaufnahme. |

Ein gemeinsames HIP-Backend bleibt erhalten. Qwen4 Q8_0 und Flash-Next sind Regressionstests. Keine separate Q4-Spezialisierung, keine neuen DeepSeek-Arbeiten, keine Änderungen an installierten Modellen.
