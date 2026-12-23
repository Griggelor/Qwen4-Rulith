# Test63: lokale Auswertung

Die Dateien sind ein optionales Entwicklerwerkzeug. Die Logauswertung benötigt nur Python 3. Für die automatisierten Entwicklertests in der Linux-CI kommen NumPy 2.2.6 und g++ mit C++17 hinzu. Das private Serverlog lokal belassen. Im Repository-Hauptverzeichnis PowerShell öffnen:

```powershell
py -3 verification/test63/metrics/analyze.py log --build <40-stelliger-Commit> 'C:\private\server.log'
py -3 verification/test63/metrics/analyze.py field62 verification/analysis62/field62.json
py -3 verification/test63/metrics/vision_r6.py PRIVATE_SERVERLOG
py -3 verification/test63/metrics/r6_trace.py PRIVATE_SERVERLOG
py -3 verification/test63/metrics/r6_prefill.py PRIVATE_SERVERLOG
py -3 verification/test63/metrics/r6_decode.py PRIVATE_SERVERLOG
```

R6 prüft mit `vision_r6.py` die exakte R5-Folge aus neun Bildern und einem Zusatzbild. Ein fehlender Abschluss, eine CPU-Wiederholung oder ein falscher Übergabestand verhindern PASS. `third_input_overflow` sagt gesondert, ob Bild 3 die kritische Grenze wieder erreicht hat. Das Protokoll belegt keine Bildqualität oder Kernelidentität bei Graphwiederholung. `r6_trace.py` ordnet Rücklesungen zu, `r6_prefill.py` prüft Textintervalle und `r6_decode.py` erwartet feste reine MTP-Breite. Jeweils nur einen Prozess auswerten.

Für `<40-stelliger-Commit>` den tatsächlich erwarteten Build-Commit einsetzen. Ausgabe ist JSON auf stdout; auf Wunsch in eine **neue private Datei** umleiten. Vor Weitergabe kontrollieren: Build und numerische Messwerte können eine Sitzung indirekt identifizieren. Das Werkzeug gibt keine Logzeilen, Pfade, Prompts, Argumente oder Request-IDs aus und verändert weder Log noch alte Auswertungen. Ein fehlerhaftes oder unvollständiges Einzelserver-Log wird ohne Wiedergabe seiner Inhalte abgewiesen. Ein Log mit Abbruch oder Warnungen bleibt eine Beobachtung und erhält keine Qualifikation.

`Y` ist die Summe der Folgetokens geteilt durch Runden; `C_ms` die gesamte Generierungszeit geteilt durch Runden; `TG_tps = 1000 × Y / C_ms`. Je Antwort wird das erste Token einmal abgezogen. Bei fehlenden Runden oder Zeiten steht `null`; TTFT ist ohne belegten Zeitstempel unbekannt. `ROUND63` unterscheidet unbekannte Quelle, Modell und Kopie; fehlende oder unvollständige Erfassung ist `NOT_OBSERVED` bzw. `INCOMPLETE_OR_MISMATCH`. `ROUND36` wird separat gezählt, nicht mit `ROUND63` addiert. Beide Vergleiche verwenden die Server-Gesamtsummen; ein Treffer allein beweist weder korrekte Zeitzuordnung noch Vollständigkeit des Logs. Memory-Werte `-1` bedeuten unbekannt.

`matrix.json` ist ein **Plan**, kein Laufprotokoll. Identitäten aller Modell-Shards und des Projektors, effektive Samplerfolge, Last, Cache, Takt, Seed und weitere Merkmale privat erfassen. Historisches und Vergleichsprofil bleiben getrennt. Unterschiedliche Templates, HTTP-Retries oder Kürzungen gesondert ausweisen. Direkter Gufo-Vergleich braucht gleiche Eingaben, Modus und belegte Residenz.

Für Z2 mindestens drei abwechselnde Paare je Fall erfassen; bei überlappenden Spannen weitere Paare. Eine private JSON-Datei als Liste von Objekten `{"a": {...}, "b": {...}}` vorbereiten, mit numerischen Feldern `ttft_ms`, `pp_tps`, `tg_tps`, `peak_bytes`, `errors` und `verified_task_ms` soweit bekannt. Anschließend:

```powershell
py -3 verification/test63/metrics/analyze.py pairs 'C:\private\pairs.json'
```

Die Berechnung gibt Median, Spannen und absolute Änderungen B minus A aus; sie verifiziert weder Paarfolge noch Identität der Eingaben. Fehlende Werte werden nicht erfunden. Die Diagnose-GPU-Summen sind Stichproben, keine exklusive Wandzeit und kein Gesamtzeitgewinn. P0 benötigt zusätzlich feste Tiefen, tatsächliche Geometrie, Routen, Reste und getrennte Zeitbereiche; diese Werte können aus älteren Logs nicht rekonstruiert werden. P6 zeigt rechnerische PP-Budgets je Request, aber Bildphasen, Draft-Vorarbeit, Lastklasse, Y/C und Korrektheit müssen separat nachgewiesen werden. Für 134.073 Positionen sind es rund 53,63 s bei 2.500 bzw. 44,69 s bei 3.000 Positionen/s. PP und TG nur aus demselben Build und qualifizierten Lauf gemeinsam bewerten.

Jede Ausgabe bleibt `UNQUALIFIED`: Reproduzierbarkeit, Geräteparität, Toolwirkung und tatsächliche Erfüllung der Aufgabe lassen sich aus einem Log oder einer rein numerischen Paardatei nicht belegen. Test62-Felddaten sind einzelne Beobachtungen, keine neue Messung.

Test63 kann zusätzlich zum alten `TEST62`-Marker einen `TEST63`-Marker desselben Builds ausgeben; beide werden zusammen als ein Serverprozess geprüft. `GPU62`-Zusatzbereiche `head`, `dense`, `gather`, `copy`, `conv`, `norm` sind Kategorien; `w1` und `w2` liegen innerhalb von `moe`, `span` ist ein eigenes Zeitfenster. Sie sind nicht blind aufzusummieren. `MIX63` enthält kumulative Diagnosezähler pro Tiefe; ausgegeben wird jeweils der letzte gültige Stand, nicht die Summe der Zwischenstände.

## Complete und gruppierte Runden

`Complete` ist unabhängig von gesetzten Optionen oder tatsächlich gesehenen Markern immer ein Diagnoseprofil und bleibt `UNQUALIFIED`. `launcher_set`, `launcher_requested` und `launcher_matched` geben nur den Launcher-Marker wieder; sie belegen weder Dispatch noch Geräteparität. Das portable Paket benötigt für den Betrieb keine Installation oder manuelle Auswertung; dieses Python-Werkzeug dient ausschließlich der optionalen Entwicklerdiagnose.

`round63_groups` fasst ausschließlich tatsächlich protokollierte `Q4R_ROUND63` nach Quelle, angebotener Breite (`offered`) und Kontextband zusammen: 0–4095, 4096–32767, 32768–131071 und ab 131072 Positionen. Je Gruppe stehen Runden, angebotene und akzeptierte Tokens, Folgetokens und Zielzeilen als Summen. Replay und direkte Schritte bleiben eigene Quellen; unbekannte Quellen werden nicht geraten. Es werden weder einzelne Runden noch Request-IDs oder genaue Kontextwerte ausgegeben. Die Gruppen bleiben auch bei unvollständiger Erfassung sichtbar und sind dann keine vollständige Bilanz; `round63_accounting` zeigt den Vergleich mit den Serversummen. Daraus folgen keine Zeitzuordnung, Leistungs- oder Qualifikationsnachweise.

## Auslegung für Test63

`rates` bleibt zum Vergleich mit FIELD62 auf Verifikationen bezogen. `all_rounds63` berücksichtigt zusätzlich protokollierte direkte Schritte und erscheint nur bei ausgeglichener Gesamtrechnung. Replay wird getrennt gezählt. Abbruch innerhalb einer bereits geprüften Kette kann eine Differenz verursachen. Die Quelle 0 bei positiven Vorschlägen bleibt ohne Replay unbekannt. Die Nummern von Slotauftrag und Runde werden verworfen. Ein bestätigter Graphpfad allein setzt keinen Dispatch-Marker.

Die Diagnose gruppiert E0 nach Zeilenzahl und prüft U, Häufigkeiten und 10 Routen pro Zeile. Defekte Proben werden gezählt und verworfen. W1 und W2 liegen innerhalb von MoE. Der GPU-Zeitbereich, überlappende Kategorien und inklusive Bildzeiten dürfen nicht addiert werden. Die Zahl der Bildabschnitte ist keine Bildanzahl. Auch bei 7.017 Zeilen muss die Zuordnung zu neun Bildern extern belegt werden. Diagnoseprofile einschließlich der Speicher- und Rundenausgabe bleiben vom Durchsatzvergleich getrennt.

## Einzellauf mit Nano-Complete

Die Studio-Nutzung benötigt weder Python noch einen manuellen Profilwechsel. Für die spätere Entwicklerauswertung liefert `options63` nur die zehn erlaubten Schalternamen und die beiden Bits für Übernahme und Übereinstimmung. `option_summary_consistent` prüft die Bilanz des Starters. Eine fehlende Meldung oder eine Abweichung bleibt erkennbar. Ein geerbtes `STRIX_GPU_TIMELINE` wird nur als gesetztes Bit gemeldet. `graph_reports63` erfasst die vom Planer gemeldeten Gründe und die Gather-Entscheidungen. Die Gründe können auch kurze Graphen oder die Initialisierung betreffen. Nur ein expliziter Dispatch setzt den zugehörigen Backend-Marker. Die Häufigkeit von Graphmeldungen zählt keine tatsächlichen GPU-Wiederholungen. Complete wird in jedem Fall als Diagnose geführt.

## Interner A/B-Test für den kalten 130k-Textfall

Entwickler können ab Python 3.11 mit `python verification/test63/metrics/campaign.py <private.json>` eine private Liste aus mindestens drei abwechselnden PP/Kandidat-Paaren prüfen. Für jeden Lauf einen neu gestarteten, bereits geladenen Ein-Slot-Server mit genau einer Anfrage verwenden. Nur derselbe Test63-Bau, gleiche 2.048er Batchgrößen, beide historischen Tabellen, 262.144 Kapazität, null Wiederverwendung und 131.072 frische Textpositionen mit mindestens 512 Ausgabetokens. Je Serie nur Duo, Index oder Gather. Duo braucht Standard-Seed, echte adaptive Wahl und MTP-Vorschläge. Alle Varianten brauchen einen belegten gruppierten PP-Aufruf. Der erste Dispatch kann bereits bei der Graphaufnahme erfolgen. Deswegen bleibt die Gerätebestätigung extern.

Jedes Element der Liste enthält folgende Felder.

- `log` ist der Pfad zur privaten UTF-8-Prozessdatei. Identische Logdateien werden nur einmal zugelassen.
- `private` enthält alle in `campaign.py` unter `KEYS` genannten Angaben. Identitäten lokal anhand der tatsächlichen Shards, des Projektors, des Templates und des Eingabestands ermitteln. Die Angaben müssen in der gesamten Serie identisch sein. `seed_status` ist bei Duo `adaptive_default`, `media_count_and_geometry` ist 0.
- `checks` enthält einzeln bestätigte boolesche Werte für `loaded`, `fresh_slot`, `no_resume`, `no_truncation`, `no_retry`, `no_spill`, `no_loop`, `parity_checked`, `task_correct` und `unchanged_except_profile`. Bei fehlender Bestätigung bricht die Paarprüfung ab. Fehlläufe separat mit dem Einzellogwerkzeug dokumentieren.
- `measurements` enthält `ttft_ms` vom Absenden bis zum ersten empfangenen Inhalt und `peak_bytes` aus einer einheitlichen externen Speichermessung. Keine Ableitung der TTFT aus dem Prompt-Timer.

Der Bericht vergleicht die vier Zielpaare ausschließlich innerhalb jedes einzelnen Kandidatenlaufs. Keine Kombination getrennter Maxima. Metadaten und Häkchen stammen vom Bediener. Das Programm bestätigt weder Quellenidentität noch Geräteparität unabhängig. Deshalb bleibt der Bericht auch bei erfüllten Schwellen UNQUALIFIED. Private Daten und Messprotokolle nicht in Git einchecken.

## R4 · Bildpfad

`python verification/test63/metrics/vision_r4.py SERVERLOG` zählt lokal auch Ausschnitte und abgebrochene Anfragen. Ein Prozess pro Auswertung. `gpu_checked` zählt Zeilen des angeforderten Offload-Pfads. `backends` zählt separate CLIP-Initialisierungen. `cpu_compare_checked` ist eine Kontrollrechnung. Mehrfach geprüfte Blöcke können mehrfach erscheinen. Nur `target_status_ok` zählt Bildzeilen mit erfolgreichem normalem Decode-Marker. `retry_events` enthält die Dauer des ersten Ersatzversuchs in Mikrosekunden einschließlich Laden, ohne spätere CPU-Blöcke. `grouped_requested` und tatsächliche Dispatch-Marker getrennt prüfen. Der Bericht weist auch fehlerhafte Felder aus und berechnet keine Geschwindigkeit oder Freigabe aus Ausschnitten.

### R5 · Wertebereich

Dasselbe Werkzeug liest zusätzlich `Q4R_PIXTRAL63R5`. Der Abschnitt `pixtral` trennt das Patchraster nach Zusammenfassung, Backend, Matrixtypen und die Ein- und Ausgabe der letzten FFN-Abwärtsprojektion. `above_f16` zählt endliche Beträge über 65.504, `overflow_f16` ab 65.520. Ab dieser Schwelle ergäbe Rundung zur nächsten IEEE-754-Zahl in halber Genauigkeit Unendlich. `nonfinite` ist ein eigener Fehlerzähler. Der erste Patch bezieht sich auf das Raster vor Zusammenfassung und Bildtrennern. `first_patch=-1` bedeutet kein gemessener Überlaufkandidat. Fehlende Messungen und `checked=0` sind keine Nullbefunde. Ergebnisse eines F32-Laufs erlauben keine bitgenaue Rekonstruktion einer früheren F16-Rechnung.
