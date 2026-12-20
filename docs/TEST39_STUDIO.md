# Test39 in Unsloth Studio

20. Dezember 2026 · [Windows-ZIP für die Radeon 8060S](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50563890630/artifacts/17339714578) · [Prüfung und Hashes](TEST39.md) · [Prefill](TEST39_PREFILL.md) · [Test38 als Referenz](TEST38_STUDIO.md)

**Zuerst Muse mit DFlash-2, dann Nano mit internem MTP.** Für den normalen Test keine zusätzlichen Umgebungsvariablen setzen. Das Chat-Lexikon und die automatische Breitenwahl werden bei geeigneten Anfragen selbst aktiv. Die Versuche mit anderer Rechenarithmetik und zusätzlichen GPU-Zeitstempeln bleiben aus.

## Start

1. Das GitHub-Artefakt und die enthaltene Datei `Qwen4-Rulith_Portable_gfx1151_Test39-Studio.zip` in ein neues Verzeichnis entpacken. Falls GitHub die Anmeldung verlangt, danach im [Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50563890630) das Artefakt `Test39-Studio-gfx1151` wählen.
2. Die Geschwisterordner `hip`, `.kpack` und `ds41` beisammen lassen. In Unsloth Studio den neuen Ordner **hip** für die eigene Engine wählen. Bestehende Modelle und Test38 bleiben an ihrem Ort. Nach Wechsel des Backends den Server neu starten.
3. Ein Slot, Text ohne Projektor, Standard-Seed, K und V auf F16, Batch und physischer Batch des Zielmodells jeweils 2.048. Für die Vergleichsmessung wie bisher 262.144 Kontextpositionen bei ausreichendem Speicher, Temperatur 0,6, Top-k 20 und Top-p 0,95. Für einen Qualitätsvergleich zusätzlich dieselbe Aufgabe mit Temperatur 0 ausführen. Dabei lernt Muse keine Prüfbreite.
4. Zunächst kein zweites Modell gleichzeitig rechnen lassen. Die Modelle dürfen für Folgefragen geladen bleiben. Bei späterer paralleler Last von MinionOne Beginn und Ende der aktiven Arbeit beider Modelle markieren. Bloßes Geladensein beweist keine gleichzeitige Rechenarbeit.

## Kurze erste Runde

| Kürzel | Modell und Einstellung | Im Protokoll prüfen |
| --- | --- | --- |
| **G2** | Original `Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` mit `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`. Nur DFlash-2, maximal vier Vorschläge. | `Q4R_MUSE36 ... active=1`, `Q4R_MUSE_CHAT39 enabled=1`, `Q4R_MUSE39_LIMIT`, `Q4R_MUSE39_LEARN` und `Q4R_ROUND36 source=dflash2` |
| **N3** | Nano MXFP4 MoE, beide Teile im selben Ordner. Nur eingebautes MTP, Minimum 0, Maximum 3. | `Q4R_AUTO35 ... eligible=1`, `Q4R_GATE32 ... lookup=1`, `Q4R_NANO39`, `Q4R_NANO38 reset=1` |
| G0 und N0 | Jeweils identisches Zielmodell ohne Entwurf | `drafted=0`, `verifies=0`. Wichtig für die Zuschreibung der Promptzeit. |
| N4 | Nano wie N3 mit einmalig gesetztem Maximum 4 | `requested=4 initialized=4`. Der kurze Regler darf weiterhin `effective=3 wide=0` melden. |

Für G2 und N3 zunächst einen identischen langen Text mit wiederholten Fachbegriffen, variierenden Namen und Zahlen verwenden. Zwei Folgefragen im selben Chat anschließen. Danach eine offene Aufgabe mit wenig Wiederholung. Eine reine Abschrift testet vor allem die exakte Suche. Wer nur wenige Minuten hat, beginnt mit G2 und N3 und je einer Folgefrage.

### Woran erkennt man einen Treffer?

- `Q4R_MUSE_CHAT39 enabled=1` gibt den Pfad frei. Erst `Q4R_ROUND36 source=lexicon` oder `source=phrase` belegt eine geprüfte Übernahme aus den Zusatzquellen. `source=lookup` ist der exakte Index. `kept` zählt angenommene Token. Der Wert kann auch null sein.
- `Q4R_CHAT37` fasst Suche, Vorschläge und angenommene Lexikon- und Phrasentoken zusammen. Bei einem Prompt mit wenigen Wiederholungen darf der Pfad leer bleiben.
- `Q4R_NANO38 reset=1 prior=1 widths=2` bedeutet, dass zwei Breiten einen schwachen Zeitstartwert erhalten haben. Bei `widths=0` wurde keiner genutzt. Die [Bitmaske](TEST39.md#nano) erklärt abgelehnte Anfragen.

### Warum kann bei Muse weiter eine Drei erscheinen?

Ein Maximum von vier Vorschlägen ergibt mit dem Anker **fünf Blockzeilen**. Der Regler darf darunter bleiben. Er startet bei kurzen Breiten und braucht mehrere regulär geprüfte Runden. Test38 hatte außerdem in allen aufgezeichneten Entscheidungen zwei zusätzliche Obergrenzen von drei.

1. `Q4R_MUSE39_LIMIT` zeigt `raw_runtime`, `raw_table`, wirksames `runtime`, `table` und `chosen`. `2147483647` bedeutet ungesetzt. Wenn beide Grenzen mindestens vier erlauben, nichts ergänzen.
2. Falls der Manager beide Dreien lediglich als Startvorgaben setzt und vier ausdrücklich gewünscht sind, diese Einstellungen im Manager auf vier bringen. Alternativ bestätigt `Q4R_MUSE39_SYNC_DEFAULTS=4` für einen separaten Prozess, dass die betreffenden Dreien Startvorgaben sind. Der Schalter wirkt nur bei mindestens vier geladenen und angeforderten Positionen. Bei absichtlich gesetzter Drei nicht verwenden. Ein späteres Laufzeitkommando bleibt maßgeblich.
3. Die Bestätigung ist eine **Umgebungsvariable des Serverprozesses** und kein Modellargument. Sie ist für den ersten Test entbehrlich. `sync=1` allein belegt keine Viererrunde. Erst `Q4R_ROUND36 source=dflash2 width=4` zeigt diese Ausführung. Ein Lexikonvorschlag hat höchstens drei Token.
4. Für einen isolierten Dreier-/Vierervergleich den Fünferblock beibehalten, `Q4R_MUSE39_ADAPT=0` und `Q4R_MUSE_CHAT39=0` setzen und nur die Prüfobergrenzen variieren. Standardmäßig sind beide Funktionen aktiv.

## Wartezeit und Protokolle

Für kalte Läufe dieselben neuen Token und `cached=0` nachweisen. Beim Chat die tatsächlich **neuen** Token und die absolute Promptzeit vergleichen. Je Anfrage die Zeit vom Absenden bis zum ersten sichtbaren Text und bis zum Ende festhalten. Erst danach Diagnoseläufe gemäß [Prefill-Plan](TEST39_PREFILL.md) ausführen. Die GPU-Zeitmessung kann umfangreiche Ausgabe erzeugen und bremst den Lauf.

Je Prozess die Startmeldungen und die abschließenden Zeilen einschließlich `Q4R_REQUEST`, `Q4R_ROUND36` und `Q4R_TOTAL36` sichern. Vor Weitergabe private Texte und lokale Pfade entfernen. Bei einem Fehler den ersten Fehlerblock erhalten, den Server beenden und wieder Test38 oder Stock wählen. Zusätzliche Testvariablen für den nächsten Start entfernen.
