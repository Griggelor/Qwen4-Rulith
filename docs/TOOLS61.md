# Nano und MCP · Was der Server aus einem Tool Call macht

**22.12.2026** · [Feldserie](FIELD60.md) · [Test61-Roadmap](ROADMAP.md) · [Prüfprogramm und Grenzen](../verification/analysis61/README.md) · [Windows-Nachweis](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50943881813)

## Befund zum Speichern

Laut Bedienbeobachtung konnte Nano die gewünschte Änderung einer Sensorberechnung über MCP nicht dauerhaft speichern. Flash Next schaffte es nach dem Zurückspulen. Das macht eine grundsätzliche Unerreichbarkeit des Dienstes weniger plausibel. Das Zurückspulen eines Chats setzt den externen Zustand nicht automatisch zurück. Auch ein vorheriger Teilerfolg, ein anderes Werkzeug, ein ausgelassener Speicherschritt oder eine falsch interpretierte Rückmeldung kommen infrage.

**Test60 hat eine reproduzierbare Schwäche beim Abschluss von Tool Calls.** Ein abgeschnittener Argumentstring kann als Werkzeugaufruf enden. Bei einem ungültigen Escape hängt das Ergebnis von der Aufteilung des Streams ab. Für gültige Testeingaben fanden wir keinen Verlust von Namen oder Argumenten. Ob Nano beim fraglichen Auftrag überhaupt einen fehlerhaften Aufruf erzeugt hat, ist unbekannt.

Die vier Engine-Protokolle enthalten keine zusammenhängende Spur aus Anfrage, wirksamer Werkzeugdefinition, Rohaufruf, ausgelieferten Argumenten, Cliententscheidung, MCP-Ergebnis und Kontrollabfrage. Endpunkt, Studio-Version und Zuordnung der beiden Versuche bleiben offen. Kein passender Eintrag für `invalid_tool_call`, einen JSON-Parserfehler oder `Q4R_TEST60 action=reject`. Der frühere Test60-Schutz für aufeinanderfolgende Assistentennachrichten greift auf der Eingabeseite. Er validiert keine neu erzeugten Argumente. Die beobachtete 409-Token-Wiederholung im Thinking ist ein eigener Befund.

## Windows-CPU-Probe mit Test60-Quellen

[Erster Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50943063308) und [erweiterter Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50943881813). Im zweiten Lauf durchliefen elf synthetische Eingaben insgesamt 904 Varianten. Jede Eingabe kam als Ganzes, an jeder inneren Bytegrenze zweigeteilt und byteweise. Die Zählung beschreibt deterministische Varianten derselben elf Fälle. **Keine empirische Fehlerquote des Modells.**

| Gültige Eingabe | Varianten | Endzustand und rekonstruierte Chat-Deltas korrekt |
| --- | ---: | ---: |
| Einzelner Aufruf | 50 | 50 |
| Bindestrich im Namen | 61 | 61 |
| Gemeinsames Namenspräfix, Thinking, Formel, Zeilenumbruch, Escapes, verschachteltes Objekt und Array | 162 | 162 |
| Zwei aufeinanderfolgende Calls mit gemeinsamem Namenspräfix | 202 | 202 |
| Summe | 475 | 475 |

Die Prüfung vergleicht Anzahl, Namen und geparste Argumente in Reihenfolge. Beide Varianten der Namensbehandlung, Ersetzen wie im Mistral-Beispiel und Aneinanderhängen, bestanden. Alle Argumentfragmente wurden pro Index angehängt. Echte Mehrbyte-UTF-8-Stücke, Sprachmodell, Token-IDs, Studio, HTTP-Transport und MCP sind nicht Teil dieses Tests.

| Synthetischer Problemfall | Varianten | Chat bei EOS mit `tool_calls` | Responses bei Limit mit abgeschlossenem Funktionsaufruf | Davon Argumente ohne gültiges JSON-Objekt |
| --- | ---: | ---: | ---: | ---: |
| Abgeschnittener String | 60 | 60 | 60 | 60 |
| Ungültiges Escape | 64 | 16 | 16 | 16 |
| Pflichtfeld fehlt | 67 | 67 | 67 | 0 |
| Zahl statt Formelstring | 61 | 61 | 61 | 0 |
| Leeres Objekt trotz Pflichtfeld | 49 | 49 | 49 | 0 |
| Unbekannter Werkzeugname | 52 | 0 | 0 | 0 |
| Doppelter Schlüssel | 76 | 76 | 76 | 0 |

- Bei dem Escape-Fehler erschien im ungeteilten Eingabefall kein Aufruf. Bei 15 von 62 Zweiteilungen und bei byteweiser Verarbeitung blieb ein unvollständiger Aufruf. Identischer Text, abweichendes Ergebnis.
- Chat Completions gab beim **Limit** in allen 904 Varianten `length` aus. Frühere Deltas können schon beim Empfänger sein. Bei **EOS** markiert die Ausgabe einen verbliebenen Aufruf mit `tool_calls`. Das heißt nicht, dass er ausgeführt wurde.
- Bei Responses waren in den 60 abgeschnittenen und 16 Escape-Fällen sowohl der Funktionsaufruf als auch die abschließende Antwort als `completed` gekennzeichnet, selbst mit simuliertem Limit. Der Test änderte nur den Stoppcode am gleichen Endzustand. Er misst die beiden Endformate, keine über das Netzwerk gesendeten Ereignisse.
- Das Pflichtfeld `formula` verlangt eine Zeichenkette. Ein syntaktisch lesbares Objekt kann trotzdem gegen das Schema verstoßen. Doppelte Schlüssel sind ein zusätzlicher Mehrdeutigkeitsfall. Normales JSON-Einlesen kann sie zusammenfallen lassen. Vor dem Umwandeln in ein Wörterbuch erkennen.
- Der Test speist Texte direkt ein, die eine wirksame Grammatik beim Sampling teilweise verhindern könnte. Er beantwortet die Frage, was bei einer solchen Eingabe aus dem Server herauskommen kann. Er misst weder die Häufigkeit solcher Generierungen noch die Validierung durch Studio oder MCP.

## Eingrenzung im Code

Die Quellverweise zeigen auf den [festgeschriebenen Rulith-Stand](https://github.com/rulith-dev/llama.cpp/tree/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944). Maßgeblich für die Messung ist der darüber aufgebaute Test60-Quellbaum aus dem [Workflow](../.github/workflows/test61-parser.yml).

1. Die [Nano-Vorlage](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/models/templates/mistralai-NemoChonk.jinja) verwendet `[THINK]`, `[TOOL_CALLS]Name[ARGS]` und Ergebnisse nach Call-ID. [Mistral Common V13/V15](https://github.com/mistralai/mistral-common/blob/f8faa843dc6884ab5054f3ab65372d2e06e59a8a/src/mistral_common/tokens/tokenizers/instruct.py#L1590-L1604) nutzt dieselbe Reihenfolge für Marker, Name und JSON. V15 erbt die Tool-Behandlung. Mistral bereitet die Argumente vor und serialisiert sie neu. Die Jinja-Vorlage lässt übergebene Strings stehen oder serialisiert Objekte. Auch die Vorverarbeitung der Nachrichten in Rulith zählt. Das ist eine strukturelle Übereinstimmung. Das GGUF-Log zeigt nur einen Vorlagenanfang. Ein byte- oder tokengenauer Gleichstand des effektiven Studio-Prompts ist offen.
2. Der spezielle [Ministral-Parser](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/common/parsers/ministral3.cpp#L86-L121) verwendet angebotene Funktionsnamen, JSON und Schema. Bei automatischer Werkzeugwahl kann die Grammatik ab `[TOOL_CALLS]` greifen. Die Probe erstellte 3.050 Bytes Grammatik. Ob und wann sie im fraglichen Feldauftrag die Tokenwahl beschränkte, ist ungemessen. Die Grammatik ersetzt keine Abschlussprüfung, insbesondere bei Abbruch.
3. Der [PEG-Mapper](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/common/chat-peg-parser.cpp#L289-L297) kann auch einen begonnenen Aufruf abbilden. [update_chat_msg](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/tools/server/server-task.cpp#L181-L251) ersetzt den gespeicherten Zustand nur bei einer nichtleeren neuen Nachricht. Ein leerer Abschluss kann einen älteren Teilzustand stehen lassen. Der Test zeigt die Auswirkung von Fragmentierung. Welche interne Verzweigung jeden Einzelfall verursacht, muss vor dem Fix separat markiert werden.
4. [Chat Completions](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/tools/server/server-task.cpp#L429-L509) entscheidet anhand des Stoppgrundes und der Anwesenheit von Aufrufen. Die [Responses-Ausgabe](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/tools/server/server-task.cpp#L566-L810) setzt den Abschlussstatus auch für Funktionsobjekte. Der gemeinsame Ansatzpunkt liegt vor der Freigabe an den Adapter. Teildaten dürfen bis dahin keine Schreibaktion auslösen. Keine automatische Reparatur von Backslashes, Formeln oder fehlenden Feldern.

## Externe Hinweise und Gewichtung

| Quelle | Relevanz für Rulith |
| --- | --- |
| [Basalt #3364](https://github.com/jesdga95/basalt/issues/3364) | Hoch als Testvorbild. Der [Nachtest](https://github.com/jesdga95/basalt/issues/3364#issuecomment-7868534851) berichtet nach zwei Patches 48 Aufrufe ohne kaputte Argumente. Das zeigt, wie viel die Auslieferung in einem anderen Stack ausmachen kann. Die genaue Ursache ist nicht übertragbar. |
| [oMLX #6604](https://github.com/jundot/omlx/issues/6604) | Hoch für Abbruch und Escaping. Der [Maintainer](https://github.com/jundot/omlx/issues/6604#issuecomment-7846926284) beschreibt für 0.8.6 explizite Fehler statt geratenen Reparaturen. Dieses Verhalten mit dem tatsächlichen Client prüfen. |
| [oMLX #6647](https://github.com/jundot/omlx/issues/6647) | Die [VLM-spezifische Namenslücke](https://github.com/jundot/omlx/issues/6647#issuecomment-7909814113) wurde dort mit Devstral Small 2 reproduziert. Unser Test mit angebotenem Bindestrich-Namen bestand. Weitere Namensänderungen zwischen Studio und MCP bleiben prüfbar. |
| [Unsloth #24717](https://github.com/unslothai/unsloth/pull/24717) | Validiert aus Text gewonnene Aufrufe und kann bei gleichen Aufrufen mit gleichem Ergebnis einen Hinweis geben. Native strukturierte Aufrufe passieren unverändert. Kein Beleg für die installierte Version oder den benutzten Weg. Eine Schleife innerhalb des Thinkings braucht einen getrennten Schutz. |
| [Mistral-Modellkarte](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) | Relevante Vergleichsbedingung. Empfohlen sind Temperatur 1,0, Top-p 1,0 und Min-p 0,005. In beiden Nano-Protokollen stehen 0,6, 0,95 und 0 sowie Top-k 20 und Presence Penalty 1,5. Letztere beiden Parameter separat prüfen. Aus dem empfohlenen Trio folgt kein Wert für diese beiden. |
| [llama.cpp #35129](https://github.com/ggml-org/llama.cpp/issues/35129) | Relevant für numerische Vergleichstests. Der Bericht betrifft eine R9700 und eine andere Modellvariante. [Eine Unterhaltung bei 8.192](https://github.com/ggml-org/llama.cpp/issues/35129#issuecomment-7895028511) nach dem Kernelwechsel ist kein Paritätsnachweis. |
| [llama.cpp #35314](https://github.com/ggml-org/llama.cpp/pull/35314) | [Am 21.12. integriert](https://github.com/ggml-org/llama.cpp/commit/223a76a1f31bb95728a96ea5278a11c5f469a9c3). Upstream beschreibt einen großen Effekt auf gfx1151 bei vorherigem rocBLAS-Fallback. Test60 verwendet bereits andere spezialisierte Operationen. Daher erst den aktiven Weg bestimmen. |

### Was bei den Hyperconnections tatsächlich belegt ist

Der generische CUDA/HIP-Pfad aus #35314 ist im Test60-Quellbaum nicht vorhanden. Er bedient zweidimensionale Produkte mit K bis 8, höchstens 16 Zeilen in der ersten Matrix, F32/F16/BF16-Gewichten und F32-Aktivierungen. Ruliths vorhandenes `ggml_cuda_small_k` hat andere Bedingungen, insbesondere F16 × F32 und N höchstens 65.535. Für den interleavten GEMM-Weg wäre bereits N = 3.072 × 1.024 weit darüber.

Ruliths [Nano-Graph](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/src/models/nemochonk.cpp) besitzt eigene HC-Operationen. `NEMO_STREAMS_GEMM` und `NEMO_HC_UNFUSED` waren bei beiden Starts ungesetzt. Beide Logs enthalten `NEMO_HC_PREFILL pre + norm` und `NEMO_HC_POST3 shared residuals`. Die Marker sitzen im [GPU-Backend](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/ggml-cuda.cu) und [direkt vor dem Post3-Aufruf](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/dsv4-hc.cu#L376-L386). Damit erreichten beide Prozesse RDNA-3.5-Spezialpfade. Einmalige Meldungen beweisen keine Ausführung in jeder Schicht und keine numerische Korrektheit. Ein separater MMQ-Marker meldet Zeilen mit 1.024 bzw. 2.048. Er belegt keine HC-Form.

Für die erste Gegenprobe den aktiven Pfad mit `NEMO_HC_UNFUSED=1` und einem unabhängigen FP32-Ergebnis auf festen Eingaben vergleichen. `NEMO_STREAMS_GEMM=1` als eigenen Versuch auswerten. Nur bei relevantem Fallback und nachgewiesener Abweichung oder hoher Laufzeit den generischen Pfad isoliert testen. Messplan und Abnahme stehen in der [Roadmap](ROADMAP.md).

## Entscheidung für den nächsten Test

Bei der aktuellen Datenlage ist **eine robuste Abschlussprüfung in unserer Engine begründet**. Ob das Modell einen fehlerhaften Call angestoßen, einen notwendigen zweiten Schritt ausgelassen oder der Client eine Antwort falsch interpretiert hat, bleibt offen. Eine minimale, bereinigte Vergleichsspur sollte pro Versuch nur Endpunkt, Variantenkennung, Schema-/Argumentprüfung, Stoppgrund, Anzahl der Aufrufe, Erfolgskategorie, Versionswechsel und das Ergebnis eines getrennten Rücklesens enthalten. Ohne Client- und Werkzeugnachweis darf der Server keinen persistenten Erfolg behaupten. Für den direkten Argumentvergleich ausschließlich synthetische Daten verwenden.
