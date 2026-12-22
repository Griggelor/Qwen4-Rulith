# Test61 für Unsloth Studio

**Windows x64 · Radeon 8060S · gfx1151** · [Download und Prüfsummen](PORTABLE.md) · [Prüfstatus](STATUS.md) · [Roadmap](ROADMAP.md) · [Reproduktion](../verification/test61/README.md)

## Start und erster Versuch

Das GitHub-Archiv und das enthaltene `Qwen4-Rulith_Portable_gfx1151_Test61-Studio.zip` in einen neuen Ordner entpacken. In Studio `hip` auswählen und `.kpack` direkt daneben belassen. Gewichte, Drafter, Projektoren und bisherige Installation bleiben separat. Die erste Runde braucht keine neuen Variablen oder Skripte. Nach einem automatischen Neustart zählt der letzte Prozess. Dort muss `Q4R_TEST61 build=fc32449e89b571897d2ba8a929ae02c1f3b5efa9 experimental=1 enabled=1` erscheinen.

1. Nano zunächst mit einer ungefährlichen Testberechnung und demselben Werkzeugangebot prüfen. Vorherigen Zustand lesen. Nach einer Änderung in einer neuen Sitzung nochmals lesen, Ergebnis prüfen und eine unveränderte Nachbareinstellung kontrollieren. Bei unklarer Rückmeldung zuerst lesen. Keine echte Automation für Fehlerversuche verwenden.
2. Dieselbe Eingabe mit Flash Next am zurückgesetzten Testzustand wiederholen. Erst kurz, dann nach mehreren Werkzeugrunden, schließlich im langen Verlauf mit Bildern. Bei erneuter Schleife Start, Schutzereignis, Ende und Folgeantwort zusammen betrachten.
3. Flash Next zusätzlich mit Text, Bildhistorie, zweitem Bild und neuer Textsitzung prüfen. Muse über einen längeren Dateibearbeitungsauftrag mit Werkzeugen und eine freie Antwort messen. Jeweils die vom Server erkannte Familie, Cachetreffer und frische Eingaben festhalten.

## Was die Ausgabeprüfung leistet

Die [Test60-Vorstudie](TOOLS61.md) fand ausführbar wirkende Ergebnisse nach unvollständiger Generierung. Test61 prüft den Abschluss, bevor die Werkzeuggruppe den Server verlässt. Das gilt bei aktivem Werkzeugangebot, `tool_choice` ungleich `none`, ohne gesondertes JSON-Antwortschema und mit der Kombination `[THINK]`, `[TOOL_CALLS]` und `[ARGS]` der Mistral-Vorlage. Die Auswahl erfolgt über die Vorlage. Andere Parser und erst im Client aus Freitext rekonstruierte Aktionen liegen außerhalb dieser Kontrolle.

- Bis zum Werkzeugmarker kann regulärer Text weiter streamen. Ab Erkennung hält der Server die folgenden Teile zurück. Auch ein wörtlicher Marker im Thinking kann die Ausgabe bis zum Ende verzögern. Die Freigabe erfolgt für die ganze Gruppe einer Antwort. Ein fehlerhafter zweiter Aufruf sperrt den ersten mit.
- Die Prüfung vergleicht angebotenen Namen, Anzahl, eindeutige erzeugte IDs, Reihenfolge und semantisch gleiche Argumente vor und nach dem Parser. Jedes Argument muss ein einzelnes gültiges JSON-Objekt sein. Doppelte Schlüssel, auch in Escape-Schreibweise, sowie defekte UTF-8-Folgen, unvollständige Strings und unzulässige Restdaten führen zur Ablehnung. Keine Argumentreparatur und keine automatische Wiederholung.
- EOS oder ein normaler Stopp können eine geprüfte Gruppe abschließen. Ein Längenstopp mit Aufruf bleibt gesperrt, auch wenn die letzte Klammer schon da ist. Nicht gestreamte Aufrufe liefern bei Ablehnung HTTP 422 mit `invalid_tool_call`. Beim laufenden Stream erhalten Chat Completions einen Fehler und Responses ein `response.failed`. Der Client muss diesen Endzustand auswerten. Ein früheres HTTP 200 sagt nichts über den Abschluss.
- Die Prüfung garantiert keine atomare Ausführung mehrerer Werkzeuge beim Empfänger. Eine fachlich falsche, aber schemakonforme Berechnung bleibt möglich. Eine Ausführung oder Speicherung kann nur der jeweilige Client bzw. Dienst bestätigen. Nach einem Verbindungsverlust keine Schreibaktion blind wiederholen.

### Grenzen beim Werkzeugschema

Unterstützt werden boolesche Schemata, Grundtypen und Typalternativen, `properties`, `required`, `additionalProperties`, `items`, `enum`, `const`, `allOf`, `anyOf`, `oneOf`, `not`, numerische Grenzen, Stringlängen, Arraylängen und einfache lokale Referenzen unter `$defs` oder `definitions`. Dezimalwerte werden ohne Rundung auf Gleitkommazahlen verglichen. Eine Beschreibung, `format` oder eine unbekannte Erweiterung ersetzt keine inhaltliche Prüfung.

**Kompatibilitätsgrenze** – Bekannte, hier nicht implementierte Schema-Regeln können auch einen inhaltlich korrekten Aufruf sperren. Dazu gehören `pattern`, `patternProperties`, `uniqueItems`, `multipleOf`, `contains`, `if/then/else`, Abhängigkeiten und nicht auflösbare Verweise. Bei `unsupported_or_invalid_schema` zunächst das Schema mit synthetischen Beispielen reproduzieren. Die Begrenzungen liegen bei 1 MiB für die Aufrufgruppe ab Marker, 1 MiB je JSON-Dokument, 64 Aufrufen, 1.024 Bytes pro Werkzeugname, Schachtelungstiefe 64, 100.000 JSON-Knoten und einem begrenzten Arbeitsaufwand für die Prüfung. [Implementierung](../research/test61/engine.patch) · [Grenzfälle](../verification/test61/schema.cpp)

## Protokoll auswerten

| Meldung | Aussage und Grenze |
| --- | --- |
| `Q4R_TOOL61` | `seq` zählt serverlokale Abschlüsse. `offered`, `grammar`, `lazy` und `triggers` zeigen die Konfiguration. `marker` und `held` unterscheiden erkannten Aufruf und zurückgehaltene Teile. `raw_valid` zählt vor dem Fehler vollständig geprüfte Rohaufrufe, `parsed` den Endzustand des Parsers, `released` die freigegebene Anzahl. Bei früher Ablehnung kann der Parser übersprungen werden. |
| `result=validated` | Die Gruppe ist zur Ausgabe freigegeben. Clientempfang, fachliche Richtigkeit und gespeicherter Zustand bleiben unbekannt. `text` bedeutet regulären Abschluss ohne Aufruf. Fehlt die Zeile ganz, sind Vorlage, aktive Route, Vorabfehler oder Abbruch zu prüfen. |
| `result=interrupted`, `incomplete`, `invalid_json`, `schema_mismatch` | Stopp, unvollständige Hülle, ungültiges JSON bzw. Verletzung des angebotenen Schemas unterscheiden. `parser_count`, `parser_name` und `parser_arguments` lokalisieren einen Unterschied zwischen Rohdaten und Parser. |
| `Q4R_NANO61 admission` und `switches` | `active` gehört zur automatischen Breitenwahl. Die weiteren Felder zeigen eingebetteten Kopf, Methodenkombination, Slots, GPU-Konfiguration, Grenzen, Profil, Regler und explizite Einstellungen. `gpu` ist eine Konfigurationsbedingung. Die tatsächliche Platzierung gesondert prüfen. |
| `Q4R_NANO61 execution` | Bei aktivem Breitenregler Stichprobe von höchstens 32 spekulativen Runden je zurückgesetztem Slot. `requested`, `offered`, `accepted` und `emitted` getrennt lesen. Für gesamte MTP-Runden weiterhin `Q4R_ROUND36` verwenden. |
| `Q4R_NANO61 learning=excluded` | Eine periodische Thinking-Folge wurde erkannt. Der betroffene Lernzustand wird verworfen und die weiteren Zeiten aus diesem Abschnitt werden von der betroffenen Breitenwahl ausgeschlossen. Die normalen Grenzen des Wiederholungsschutzes bleiben bestehen. |

Die neuen Zähler enthalten keine Argumenttexte. Andere Server- oder Studio-Meldungen können private Inhalte enthalten. [Lokale Auswertung](../verification/test61/report.py) mit `python verification/test61/report.py DATEI` aus dem Repository. Nur die geprüften Zähler weitergeben. Fehlende Clientbelege bleiben unbekannt.

## Getrennte Vergleichsläufe

| Einstellung | Zweck |
| --- | --- |
| `Q4R_TEST61=0` | Schaltet Abschlussprüfung und neue Eingriffe in die Nano-Steuerung aus. Nur mit synthetischen Aktionen vergleichen. Die Versionsmeldung, verkürzte Parserwarnung und separat aktivierbare Diagnosen bleiben. Für exakte Test60-Parität das [Originalpaket](BUILD60.md) verwenden. |
| `Q4R_NANO61_EARLY=1` | Frühe Pause der Kopiersuche nach zwei erkannten Perioden im Thinking, sofern der Schutz aktiv ist und nicht nur beobachtet. Standard aus. Kein erzwungener früherer Abbruch. |
| `Q4R_ROUTE61_DIAG=1` | Quellen und Breiten aktiver Runden einschließlich Bildpfad zusammenfassen. `probe=unknown` nicht als fehlenden Versuch zählen. [Vergleichsregeln](../verification/test61/routes61.md) |
| `Q4R_HC_TRACE=1` | Aufbau und Host-Aufrufe der HC-Kernel mit Formen protokollieren. Höchstens 64 Graphzeilen und 64 Einträge je Startpfad pro Prozess. Ein Graph kann mehrfach abgespielt werden. [HC-Protokoll](../verification/test61/hc/README.md) |

Nach jeder Änderung den Server neu starten. Die [Test60-Schalter](BUILD60.md) bleiben erhalten. `Q4R_NANO60_WIDTH` kann keine gesperrte Automatik erzwingen. `Q4R_LOOKUP32=0` dient zur getrennten Prüfung der Kopiersuche. Die Schalter für Flash-Text, Medien und Muse jeweils einzeln variieren. Keine Änderung der Standard-Sampler, Quantisierung, normalen Kontextlänge oder HC-Rechenwege. W1, F16-Prefill und die frühe Suchpause bleiben optionale Versuche. Kein pauschales Absenken der Microbatch auf 64. Die tatsächliche GPU-Parität und die [Übertragbarkeit von #35314](TOOLS61.md) sind offen.
