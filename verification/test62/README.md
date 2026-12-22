# Test62-Vorstudie · Jinja-Vorschau und dauerhafte Änderung

[Roadmap](../../docs/ROADMAP.md) · [Test61-Paket](../../docs/BUILD61.md) · [Vorheriger MCP-Test](../test61/README.md) · [Windows-Prüfung](../../.github/workflows/test62-templates.yml)

## Erweiterte Serie am Originalpaket

[Windows-CPU-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51012805778) · [Prüfstand 6d4145f](https://github.com/Griggelor/Qwen4-Rulith/tree/6d4145f5d5942f4ade709e4c3181d0757cc533fc/verification/test62) · **PASS**. 52 kontrollierte Anfragen einschließlich der 36 ursprünglichen Fälle. Vier Vorschauen ohne Änderung, zwölf in isolierten Testdatenbanken gespeicherte und zurückgelesene Updates, 36 Längenstopps ohne Freigabe.

Die 16 zusätzlichen Fälle verwenden die nachgereichte Argumentstruktur mit synthetischen Werten. Äußere Felder sind `helper_type`, `helper_id`, `action`, `config`, `MandatoryBPS` und `BestPracticeKey`. Die Konfiguration enthält `state`, `device_class`, `state_class`, `unit_of_measurement` und `device_id`. Alle vier vollständigen Kombinationen aus direkter Ausgabe oder MTP-Konfiguration und normaler oder gestreamter Antwort kamen unverändert an. Die zwölf weiteren Anfragen endeten vor dem Vorlagentext, vor dem booleschen Wert bzw. nach geschlossenem JSON ohne EOS. Alle wurden gesperrt. Der Prüfdienst trennt Rückmeldung, fehlende Rücklesung, abweichenden Inhalt und bestätigten Zustand.

### Lokale Gegenprobe mit dem Test61-Validator

[schema_probe.py](schema_probe.py) extrahiert `toolcheck61.h` aus der unveränderten Test61-Quelldifferenz und prüft dessen SHA-256. Der lokale C++17-Lauf mit sechs synthetischen Fällen bestand. Hier ist die Lesebestätigung im Schema optional, um das Verhalten der getrennten Dienstprüfung untersuchen zu können.

| Prüfung | Ergebnis der abschließenden Schemaprüfung |
| --- | --- |
| Vollständiger Aufruf, Feld deklariert | angenommen |
| Feld fehlt im Schema, zusätzliche Felder verboten | `schema_mismatch` |
| Feld fehlt im Schema, zusätzliche Felder erlaubt | angenommen |
| Optionale Bestätigung ausgelassen | angenommen |
| Formal gültige Zeichenfolge, in der Simulation abgelaufen | angenommen |
| Zeichenfolge statt booleschem Wert | `schema_mismatch` |

Nur der Dienst kann beurteilen, ob die übermittelte Bestätigung aktuell und erforderlich ist. Diese Gegenprobe gibt bereits erzeugte Argumente direkt an die Abschlussprüfung. Der produktive Werkzeugkatalog, die Wirkung der Grammatik während der Erzeugung und das damalige Verhalten von Nano sind unbekannt. Die neue Test61-Abschlussprüfung kann den früheren Vorfall nicht verursacht haben.

## Erste Serie am Originalpaket

[Windows-CPU-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51011626646) · [Prüfstand 369f9d1](https://github.com/Griggelor/Qwen4-Rulith/tree/369f9d1852cdc6a560f3025927f962c096c4c099/verification/test62) · **PASS**. 36 kontrollierte Anfragen über Chat Completions mit und ohne Streaming. Alle zwölf vollständigen Aufrufe kamen mit dem erwarteten Werkzeugnamen und allen Argumenten einschließlich der richtigen Zeilenumbrüche an. Vier Vorschauen blieben ohne Schreibwirkung. Acht simulierte Änderungen wurden aus frischen Datenbankverbindungen korrekt zurückgelesen. In allen 24 Längenstopps war `released=0`. Keine Aussage über die Häufigkeit solcher Ausgaben im Modell.

## Diagnose vom 22.12.2026

Zwei bereits vorhandene Vorlagen sollten bei einer fehlgeschlagenen Zahlenumwandlung auf null zurückfallen. Der übermittelte Entwurf enthält die Rückfallwerte an allen sechs bzw. fünf Stellen. Eine spätere erfolgreiche Ausgabe mit fünf Abhängigkeiten entspricht der Auswertung der zweiten Vorlage. Die kompakte und die eingerückte Schreibweise ergeben dieselben Zahlen in der Stichprobe. Die Rückfallwerte ändern die Behandlung nichtnumerischer Eingaben, die Rechenzeichen und der strikte Vergleich bleiben gleich.

Die Kombination aus `template` und `report_errors` sowie einem Ergebnis mit `listeners` passt zu einer einmaligen Auswertung. Der genaue Name des Auswertungswerkzeugs fehlt im Ausschnitt. Bei [ha-mcp](https://homeassistant-ai.github.io/ha-mcp/tools/) ist `ha_eval_template` ein lesendes Werkzeug. Für einen von der Oberfläche verwalteten Template-Helfer bietet das Projekt u. a. `ha_config_set_helper` an. Bei einer YAML-Quelle muss die tatsächlich maßgebende Konfiguration geprüft werden. Eine nachgereichte Werkzeugantwort belegt den gesonderten Update-Aufruf für den Schwellenwert-Helfer. Die genaue Adapterversion bleibt unbekannt. Die [Home-Assistant-Implementierung](https://github.com/home-assistant/core/blob/dev/homeassistant/components/websocket_api/commands.py) liefert beim Rendern auch die beobachteten Abhängigkeiten.

Ein Erfolg der Vorschau ist mit einer unveränderten Konfiguration vereinbar. Er ist ebenfalls mit einer erfolgreichen früheren Änderung vereinbar. Die vom Nutzer bestätigte Erledigung durch das Vergleichsmodell bleibt ein eigener Befund. Ein Entwurf im Thinking ist kein übertragener Funktionsaufruf. Weder ein Modellfehler noch eine Veränderung der Argumente durch Rulith oder einen Adapter lässt sich für den konkreten Fall daraus ableiten.

## Nachgereichter Schreibaufruf

Das Vergleichsmodell adressierte einen bestehenden Template-Helfer mit `ha_config_set_helper`, `action=update` und einer zum Ergebnis passenden `helper_id`. Die übermittelte Vorlage in `config.state` entspricht der später ausgewerteten Schwellenwert-Vorlage. Zusätzlich wurden Geräteklasse, Zustandsklasse, Einheit und Gerätezuordnung übertragen. Das Ergebnis meldet `success=true`, `updated=true` und `method=config_flow`. Das abschließende `create_entry` ist hier ein Schritt des Optionsdialogs. Es belegt keine Neuanlage. In der [Antwortlogik](https://github.com/homeassistant-ai/ha-mcp/blob/92156233dbe7e98023673ae07ca0f6ee2948de02/src/ha_mcp/tools/config_helpers/flow.py#L226-L256) folgt `updated` aus der Art der abgeschlossenen Operation. Für den zweiten Helfer liegt in diesem Ausschnitt kein eigener Schreibnachweis vor.

Die Warnungen betreffen eingeschränkte Formulardetails, eine fehlende Kontrolle des tatsächlichen Zustands nach dem Neuladen und eine fehlgeschlagene Sicherung vor der Änderung. Eine dieser Meldungen nennt `unknown_command` für die Sicherung. Der Dienst meldete den Update-Vorgang dennoch als erfolgreich. Das spätere Auswerten des mitgelieferten Textes würde auch bei unverändertem Speicher funktionieren. Die vom Nutzer bestätigte Funktion ist ein separater Befund.

### Zusätzliche Fehlerquellen

- Die [Werkzeugdefinition](https://github.com/homeassistant-ai/ha-mcp/blob/92156233dbe7e98023673ae07ca0f6ee2948de02/src/ha_mcp/tools/tools_config_helpers.py#L412-L429) unterscheidet `MandatoryBPS` und `BestPracticeKey`. Die erste Angabe beeinflusst die [beigefügten Hinweise](https://github.com/homeassistant-ai/ha-mcp/blob/92156233dbe7e98023673ae07ca0f6ee2948de02/src/ha_mcp/tools/config_write_helpers.py#L309-L358). Die [separate Prüfung](https://github.com/homeassistant-ai/ha-mcp/blob/92156233dbe7e98023673ae07ca0f6ee2948de02/src/ha_mcp/strict_bps.py#L337-L367) kann bei aktivem striktem Modus eine gültige Lesebestätigung verlangen, auch wenn `MandatoryBPS=false` gesetzt ist. Die Anwesenheit des Feldes im Vergleichsaufruf verrät die Einstellung des Servers nicht.
- Ein [früherer Fall mit einem anderen Client](https://github.com/homeassistant-ai/ha-mcp/issues/1901#issuecomment-5003842160) betraf eine veraltete Werkzeugbeschreibung. Der Client wies das Feld ab, bevor der Dienst es sah. Für die hier verwendete Umgebung fehlt ein solcher Beleg. Eine eventuelle Bestätigung gehört zum normalen Ablauf des jeweiligen Clients. In der Engine keine Werte ergänzen, wiederverwenden oder protokollieren.
- Die Nano-Aufrufe fehlen nach dem Zurückspulen. Werkzeugauswahl, gesendete Nutzdaten und Ablehnungsgrund bleiben für diesen Vorfall unbekannt. Die Prüfung eines künftigen synthetischen Laufs trennt jeweils die Grenzen Modell, Serverfreigabe, Client, Dienst, Rückmeldung und gespeicherter Zustand.

## Reproduktion mit synthetischen Daten

- [templates.py](templates.py) erzeugt die alten und gewünschten Ausdrücke mit erfundenen Sensoren. Nur bereits bekannte Ausdrücke werden kompiliert. Der Test ersetzt `states` durch einen lokalen Werteabruf und bildet das Verhalten von [float mit und ohne Vorgabe](https://www.home-assistant.io/template-functions/float/) bei fehlgeschlagener Umwandlung nach. Jinja allein kann andere Standardwerte verwenden.
- 3.125 Kombinationen aus fünf unabhängigen Eingängen, darunter `unknown` und `unavailable`. Zusätzliche Fälle unmittelbar unter, auf und über der Schwelle sowie elf einzelne Ausfälle. Der zweite Ausdruck liefert oberhalb der Schwelle den gesamten Zwischenwert. Wird dieser zeitgleich vollständig im ersten Ausdruck abgezogen, fällt der dortige Rest auf null. Die richtige Schwelle und das gewünschte fachliche Verhalten sind keine Entscheidungen der Engine.
- Der Test prüft die Änderung jedes Ziels separat. Die Vorschau liefert erfolgreich eine Null und lässt beide Zeilen unverändert. Ein passender Schreibaufruf muss nach erneutem Öffnen der temporären SQLite-Datenbank die richtige Vorlage, unveränderte Einheit und Nachbarzeile sowie genau eine Änderung zeigen. Zehn Negativkontrollen prüfen u. a. doppelt maskierte Zeilenumbrüche, fehlende Vorgaben und Zielverwechslung. Diese Aufgabenprüfung ist strenger als die allgemeine JSON-Schemaprüfung des Servers.
- [template_http.py](template_http.py) baut auf dem künstlichen [Test61-Vokabular](../test61/native_calls.py) auf. Eine Vorschau und zwei verkürzte Änderungen laufen jeweils mit zwei Transportarten, direkter Ausgabe sowie konfiguriertem MTP bis drei und drei Tokenbudgets. Die beiden kurzen Budgets enden vor den Nutzdaten bzw. direkt nach geschlossenem JSON. Beide müssen ohne Freigabe bleiben. Der Kontrollauftrag im MTP-Prozess muss Vorschläge melden.

Lokal mit Python 3, Jinja2 3.1.6 und eingeschalteten Assertions aus dem Projektstamm ausführen.

```sh
python verification/test62/templates.py
# Zusätzlich mit einem C++17-Compiler auf Linux
python verification/test62/schema_probe.py
```

Der Windows-Lauf prüft das heruntergeladene Archiv gegen die [Paketdaten](../analysis61/package.json). Nach Ablauf des Artefakts lässt sich der HTTP-Test am aufbewahrten Original mit `python verification/test38/fixture.py verification/test62/template_http.py SERVER_EXE VORLAGE` wiederholen. Die [Vorlage](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/models/templates/mistralai-NemoChonk.jinja) ist im Workflow mit SHA-256 festgelegt.

## Aussagegrenzen

Modellantworten werden durch synthetische Tokenstücke und `logit_bias` vorgegeben. Die Werkzeugschemata sind kontrollierte Prüfbeispiele. Das zusätzliche Update-Schema fordert gezielt alle beobachteten Felder, um deren Übermittlung zu testen. Das ist keine Aussage darüber, welche Felder ein realer Server zwingend verlangt. Der Empfänger ist eine lokale Simulation. Die [getrennte MCP-stdio-Prüfung](../test61/mcp61.py) testet Verbindungsabbrüche mit einer einfacheren Formel. Freie Generierung, echte Tokenisierung und Gewichte, Ausführung über Studio und den produktiven Dienst sowie ein Verlust von Parametern in dieser Kette bleiben offen. Keine privaten Vorlagen, Sensor-IDs oder Rohprotokolle im Repository.

Für die nächste Diagnose reichen pro Ziel die anonymisierte Abfolge von Werkzeugnamen, eine grobe Angabe der Argumentstruktur, Fehlerklasse oder Status sowie die nach der Änderung erneut gelesene Konfiguration. Bei ausbleibender Bestätigung zuerst lesen und keine Änderung blind wiederholen.
