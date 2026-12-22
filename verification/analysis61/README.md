# Test61-Vorstudie · Reproduktion auf Test60

[Ausgangspaket](../../docs/BUILD60.md) · [Feldbericht](../../docs/FIELD60.md) · [Parseranalyse](../../docs/TOOLS61.md) · [Prüfkriterien](../../docs/ROADMAP.md)

Die folgenden Messungen untersuchen das frühere Test60-Verhalten. [Test61-Prüfungen und Ergebnisse](../test61/README.md) und [Auswertung für neue Protokolle](../test61/report.py) sind separat abgelegt. Das frühere Parserprogramm bleibt unverändert reproduzierbar.

## Protokolle lokal auswerten

`python verification/analysis61/field.py <Datei> [weitere Dateien]` liest die Dateien in der übergebenen Reihenfolge. Die erste Messreihe hat einen Test60-Start je Datei, einen Slot und die vier beschriebenen Verläufe. Das Programm prüft diesen konkreten Messaufbau einschließlich der Nano-Rundenbreite und ist kein allgemeiner Parser für neue Versionen. Bei Abweichungen prüfen, welche Voraussetzung nicht mehr zutrifft. Die Namen der Dateien, Anfragetexte und Systempfade gehören nicht in Git.

Die Zahlenzeilen enthalten laufende Nummer im Start, Cache, frische Positionen, Ausgabetokens, Kontext am Ende, Prefill-ms, Decode-ms, Stop-Code, Zahl der Bild-Decodes, Encode-µs und Decode-µs der Bilder. Dann folgen Abschnittssummen. `last_hit` zählt nur bei Nano die angenommenen dritten Positionen. `stop=1` steht für EOS, `stop=3` hier zusammen mit `Q4R_REPEAT58` für den Eingriff. Ein zusätzlicher abgebrochener Auftrag ohne `Q4R_REQUEST` zählt separat. Alle Summen aus `Q4R_REQUEST` und `Q4R_END55` über erzeugte, vorgeschlagene, angenommene und verifizierte Tokens bzw. Runden und Restores müssen übereinstimmen. Endzähler und Bildphasen betreffen den Server.

[Der bestehende Auswerter](../analysis60/report.py) liefert zusätzlich die Runden pro Quelle und Breite. Für Flash-Text zählen die vollständigen `Q4R_FLASH60_TOTAL`-Gruppen je Antwort, für die Bildhistorie `Q4R_MODE56`, `Q4R_VISION57`, `Q4R_VISION60` und `Q4R_ROUTE45`. Einzelne Stichprobenausgaben ersetzen keine Summenzähler. Für Muse Abruf und Vorschläge über `Q4R_MUSE57`, `Q4R_ROUTE45`, `Q4R_PAUSE43` und `Q4R_MUSE60` getrennt auswerten.

## CPU-Messung

Der [Workflow](../../.github/workflows/test61-parser.yml) baut [parser.cpp](parser.cpp) im temporären Windows-Quellbaum. Er verwendet die Test60-Stufen, die mitgelieferte Nano-Jinja-Vorlage sowie `server-context` mit HIP aus. Kein Spezialzugang für kleine Gewichte, kein Modell, kein Netzwerktransport im Prüfprogramm, keine echten Werkzeuge. Der erste Lauf maß nur den Parser und die Rekonstruktion. Die [CSV](parser.csv) enthält die 33 Ergebniszeilen des [zweiten Laufs](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50943881813/job/157266446486) auf [20336ac](https://github.com/Griggelor/Qwen4-Rulith/commit/20336ac7109161e2684728d54c73bb13c67d9ed7). Die zusätzlichen Spalten stammen aus der tatsächlichen Endserialisierung. Der Workflow ist manuell erneut ausführbar.

- `single` führt `finish` mit dem gesamten Text aus. `splits` führt für jede innere Grenze zwei `feed`-Schritte und einen leeren Abschluss aus. `bytes` führt je ASCII-Byte einen Schritt aus. Die synthetische Eingabe verwendet JSON-Escapes für Unicode und Zeilenumbruch. Echte Mehrbyte-Grenzen sind ein Folgetest.
- `parsed` vergleicht den finalen Serverzustand, `latest` und `concat` die vom Chat-Delta-Serializer ausgegebenen Namen und Argumente je Index. Die Argumente werden eingelesen und in einheitlicher JSON-Darstellung verglichen. Nur Positivfälle haben einen Sollaufruf. Nullen in diesen drei Spalten bei Negativfällen sind keine Bewertung.
- `final_call` zählt Varianten mit mindestens einem Aufruf, `final_object` nur Fälle mit genau einem Aufruf und lesbarem Objekt. `any_delta` zählt Varianten mit mindestens einem Tool-Delta auch beim direkten Abschluss im Prüfprogramm. Diese Zahl ist keine Netzwerkbeobachtung. `exception` zählt Ausnahmen der geprüften Kette.
- `chat_eos_tool` und `chat_limit_length` prüfen die beiden Chat-Stoppgründe am identischen Endzustand. `responses_eos_call` und `responses_limit_call` zählen Varianten mit wenigstens einem als abgeschlossen markierten Funktionsaufruf in einer abgeschlossenen Responses-Antwort. `invalid_json_items_limit` zählt darin einzelne fehlende oder unlesbare Argumentobjekte. Lesbare Objekte können trotzdem das Schema verletzen. Es wird keine Ausführung ausgelöst.
- Die CI verlangt im zweiten Lauf korrekte Positivfälle. Die Negativfälle messen den Iststand. Ein grüner Lauf bescheinigt ihnen **keine** sichere Behandlung. Test61 muss daraus verbindliche Prüfungen einschließlich Client, HTTP, Abbrüchen und keinerlei unerwünschter Schreibwirkung machen.

## Test61-Paketnachweise

Der allgemeine Versionsvergleich liest seine Prüfsummen aus diesem Verzeichnis. [Archiv-IDs](artifacts.json), [DLL-Hashes](native.json) und [Paketbericht](package.json) beziehen sich auf das exportierte Test61-Paket. [Archivprüfung](archive.py) und [Vergleich](compare.py) lesen die heruntergeladenen Originale. Die Vorstudie oben bezieht sich weiterhin auf Test60.
