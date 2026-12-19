# Test37 in Unsloth Studio

19. Dezember 2026 · [Test37 für Windows herunterladen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50528975269/artifacts/17326865356) · [Prüfprotokoll und Prüfsummen](TEST37.md) · [Test36 zum Vergleichen](TEST36_STUDIO.md)

**Direkt mit Test37 beginnen.** Die Änderungen aus Test36 sind enthalten. Für die Funktionsprüfung reicht eine Serie. Das alte Paket aufheben. Gezielt auf Test36 zurückwechseln, falls ein Fehler auftritt oder der Zeitgewinn einer Änderung bestimmt werden soll.

## Einrichtung

1. Beide ZIP-Ebenen entpacken. Das innere Archiv heißt `Qwen4-Rulith_Portable_gfx1151_Test37-Studio.zip`. Die Verzeichnisse `hip`, `.kpack` und `ds41` in einem neuen Ordner zusammenlassen. In Studio dessen **hip** als eigene Engine wählen.
2. **Ein Slot, Standard-Seed, Text ohne Projektor.** Nach Änderungen der Ladeparameter neu laden. Innerhalb eines Vergleichs dieselben Gewichte, dieselbe Vorlage, KV-Typen, Sampling, Ausgabelänge und denselben Kontext behalten. Kein Zusatzskript und keine manuelle Aktivierung der neuen Funktionen erforderlich.
3. Pro Modell zuerst kurz antworten lassen und eine Folgefrage stellen. Erst bei korrekten Antworten die Zeit messen. Startlog, erste Fehlermeldung und Abschlusszähler getrennt je Prozess sichern. Private Inhalte und lokale Pfade vor einer Weitergabe entfernen.

## Hinweise aus der ersten Messserie

Die [Gerätemessung vom 20. Dezember](TEST37_RESULTS.md) bestätigt G0, G2, N0 und N3. Für **N4** nach dem Neuladen zuerst im Log `Q4R_AUTO35 stage=admission` prüfen. Steht dort wieder `requested=3 initialized=3`, ist dies ein weiterer N3-Lauf. Bei mehrfach gesetztem `--spec-draft-n-max` gilt der letzte Wert. Die Warnung und die Freigabezeile für die Diagnose aufheben. Eine längere N4-Messung lohnt erst bei `requested=4 initialized=4`.

Bei **G2** die Zeile `Q4R_MUSE35 block_rows=5 offered=3 cap=3` getrennt vom konfigurierten Maximum vier lesen. Bei diesem Ergebnis ist DFlash-2 aktiv. Drei Vorschläge erreichen den Verifizierer. Für den Vergleich die Breite im Rundenbericht festhalten.

## Die fünf Läufe

| Lauf | In Studio | Woran der Lauf zu erkennen ist |
| --- | --- | --- |
| G0 | `Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` unverändert, ohne Draft | Keine Fehlermeldung zu `inkling2`. Ziel antwortet, Folgefrage funktioniert. `drafted=0`, `verifies=0`. Bei einem Ladefehler zuerst G0 klären. |
| G2 | Dasselbe Muse, dazu `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`. Nur DFlash wählen. | `Q4R_MUSE35 ... admitted=1`, `Q4R_MUSE36 ... active=1`, `block_rows>0`, `Q4R_ROUND36 source=dflash2` sowie `drafted>0` und `verifies>0` für die Antwort. |
| N0 | Nano MXFP4 MoE wie in Test35. Beide Teile im selben Ordner, K und V auf F16, Batch und physischer Batch jeweils 2.048. Draft aus. | Im Startlog `n_batch=2048` und `n_ubatch=2048` kontrollieren. Die Ausgabe ohne MTP ist die Referenz. |
| N3 | Dasselbe Nano, nur eingebautes MTP. Minimum 0, Maximum 3. | Bei aktivem kurzen Regler `Q4R_AUTO35 ... eligible=1`, `Q4R_NANO36 bound=0 learn=1`. Unter geeignetem Sampling `Q4R_GATE32 ... lookup=1`. |
| N4 | Wie N3, Maximum 4. Wieder beide Batchgrößen prüfen. | Bei `requested=4 initialized=4 effective=3 wide=0` ist `bound=1` der erwartete kurze Pfad. Bei `wide=1` bleiben die neuen Vorschläge gesperrt. Die tatsächliche Breite steht im Rundenbericht. |

Bei G2 die bisher funktionierende DFlash-Begrenzung beibehalten. Der Modellblock enthält bis zu 16 Positionen einschließlich Anker, also bis zu 15 Vorschläge. Der Server akzeptiert `draft-dflash` und `draft-dflash2`. `Q4R_MUSE_PACK37 active=1` belegt den kompakten Rücktransport. `Q4R_MUSE_ANCHOR37 skipped=1` zeigt den Graphen ohne die ungenutzte Ausgabeprojektion des Ankers. Beim Aufwärmen kann zuerst `rows=2` mit `skipped=0` erscheinen. Für den eigentlichen Lauf die Breite mit `block_rows` vergleichen. Das Fehlen einer Optimierung allein widerlegt die DFlash-Ausführung nicht.

Bei Nano in Studio direkt **MTP** wählen. Das interne Lexikon benötigt keine eigene Modell-Datei. Ein fixes Sampling-Seed, ein Projektor oder eine ungeeignete Sampling-Kette kann die neue Funktion sperren. Der Wortschatz wird mit jedem Auftrag aus der gerade vorliegenden Historie aufgebaut. Eine bereits gelöschte oder im Prompt fehlende Nachricht wird dabei nicht wiederhergestellt.

## Den Nutzen des Lexikons prüfen

Für N3 einen Text mit wiederkehrenden Fachbegriffen, wechselnden Namen oder Zahlen und kurzen wiederholten Formulierungen verwenden. Zwei Folgefragen stellen. Danach einen freien Text mit wenigen Wiederholungen in einem neuen Chat testen. Für beide Aufgaben den Vergleich mit N0 durchführen. Ein reiner Kopiertest bevorzugt den schon vorhandenen exakten Suchpfad.

| Logzeile | Aussage |
| --- | --- |
| `Q4R_CHAT37` | `lex=1` und `phrase=1` zeigen die Freigabe. `lex_match` und `phrase_match` zählen mögliche Treffer. `lex_verified`, `phrase_verified` zählen Prüfrunden. `lex_keep` und `phrase_keep` zählen die davon tatsächlich angenommenen Token. `search_us` umfasst die zusätzlichen Suchen. |
| `Q4R_ROUND36` | Pro Quelle und tatsächlicher Breite. `lookup` ist die bisherige exakte Suche, `lexicon` das kleine lernende Modell, `phrase` der Vergleich mit einer Änderung. `mtp` kommt vom eingebauten Kopf. |
| `Q4R_TOTAL36`, `Q4R_RESULT32`, `Q4R_REQUEST` | Vollständigen Abschluss einer Anfrage abwarten. Die alte Lookup-Summe erfasst nur exakte Treffer. Ein hoher Anteil angenommener Token allein sagt wenig über die Gesamtlaufzeit. |

Für kalten Prefill mit `cached=0` vergleichen. Bei Muse 2K und 8K einschließlich der 2.048er-Grenze prüfen. Bei Nano einen längeren kalten Text mit 8–10K und Folgefragen getrennt auswerten. Vor einer belastbaren Aussage einen Warmlauf und mindestens drei abwechselnde Paare vergleichen. Median und Streuung für Prefill, Zeit bis zum ersten sichtbaren Token, Ausgaberate und gesamte Antwortzeit festhalten. Ein Vergleich N0 gegen N3 misst das gesamte MTP-Paket. Den Zusatznutzen des neuen Lexikons zeigt N3 in Test36 gegen N3 in Test37 mit identischen Bedingungen.

Bei Problemen das alte Engine-Verzeichnis in Studio auswählen. Für Nano bleibt auch [Test35](TEST35_STUDIO.md) verfügbar. Für Muse ist die funktionierende Stock-Engine die Geräte-Referenz.
