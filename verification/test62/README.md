# Test62-Vorstudie · Jinja-Vorschau und dauerhafte Änderung

[Roadmap](../../docs/ROADMAP.md) · [Test61-Paket](../../docs/BUILD61.md) · [Vorheriger MCP-Test](../test61/README.md) · [Windows-Prüfung](../../.github/workflows/test62-templates.yml)

## Minus im Jinja-Ausdruck und Teiländerung

Die neue Nano-Rückmeldung ist eine angeforderte Textsimulation nach Verzweigung des Chats. Sie zeigt eine plausible Planung für zwei Vorlagen, keine zur Laufzeit serialisierten Argumente. Der frühere erfolglose Versuch lässt sich daraus nicht rekonstruieren. Ein Vergleichsaufruf des anderen Modells mit denselben Subtraktionen wurde vom Dienst als erfolgreich gemeldet.

Bei [oMLX #6647](https://github.com/jundot/omlx/issues/6647) betraf die Suche nach Wortzeichen den Namen **vor** `[ARGS]`. Hinter dem Marker enthält `config.state` den Ausdruck als JSON-String. Ein Minus dort ist für JSON gewöhnlicher Text und für Jinja ein Rechenoperator. Die zwei synthetischen Formeln enthalten vier bzw. drei Subtraktionen und sechs bzw. fünf Standardwerte. Die [Rechenprüfung](templates.py) umfasst 3.125 Wertekombinationen und drei Grenzwerte. Im isolierten lokalen Vergleich lieferte selbst der im Bericht angegebene alte Ausdruck für beide synthetischen Aufrufe mit dem Namen `ha_config_set_helper` den vollständigen Namen und unveränderte JSON-Argumente.

**HA-MCP-Quellstand vom 22.12.2026** · Ein Auftrag mit ausschließlich `state` im Objekt `config` ist als [Teiländerung](https://github.com/homeassistant-ai/ha-mcp/blob/92156233dbe7e98023673ae07ca0f6ee2948de02/src/ha_mcp/tools/tools_config_helpers.py#L354-L372) plausibel. Das frühere vollständige Testschema forderte die vier zusätzlichen Felder gezielt zur Kontrolle ihres Transports. Diese Pflicht gilt nicht allgemein. Beim [Bearbeiten](https://github.com/homeassistant-ai/ha-mcp/blob/92156233dbe7e98023673ae07ca0f6ee2948de02/src/ha_mcp/tools/integration_flow_steps.py#L235-L249) ergänzt der Dienst [vom Formular vorgegebene Werte](https://github.com/homeassistant-ai/ha-mcp/blob/92156233dbe7e98023673ae07ca0f6ee2948de02/src/ha_mcp/tools/config_entry_flow_form.py#L65-L112), soweit vorhanden. Weglassen und explizites `null` sind unterschiedliche Fälle. Ob die Gerätemetadaten tatsächlich erhalten bleiben, ist durch Rücklesen zu prüfen.

Die gemeldete Warnung des Vergleichsaufrufs betrifft das Rücklesen nach dem Abschluss des Flows. Laut [Werkzeugdefinition](https://github.com/homeassistant-ai/ha-mcp/blob/92156233dbe7e98023673ae07ca0f6ee2948de02/src/ha_mcp/tools/tools_integrations.py#L257-L266) können die Optionen ohne verfügbare Zusatzkomponente auch bei `include_options=true` fehlen. Die Version der Installation und das Verhalten beim damaligen Versuch sind unbekannt. Ein regulärer Sensorwert belegt den gespeicherten Vorlagentext nicht. Ohne Rücklesung den Zustand als offen erfassen und keine automatische Wiederholung auslösen.

**Prüfaufbau** · Die [beiden zusätzlichen Fälle](template_http.py) nehmen die sechs äußeren Felder der erweiterten Variante auf. Für `config` verlangt das synthetische Schema nur `state`. In der ersten Variante liegt die Tokengrenze unmittelbar vor dem ersten Minus, in der zweiten hinter dem letzten. [Der erste Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51018074969) endete beim ersten erwarteten vollständigen Aufruf mit HTTP 422 und `interrupted`. Bereits stark bevorzugte Teststücke sind im offenen JSON-String erneut zulässig. Die genaue Tokenfolge dieses Laufs wurde nicht erfasst. Im zweiten Lauf wird nur in den beiden neuen Fällen das erneute Ziehen der sechs vorgegebenen Stücke mit `repeat_penalty=4` und `repeat_last_n=6` abgewertet. Das ist eine Steuerung des künstlichen Testvokabulars, keine Empfehlung für Nano.

**[Windows-CPU-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51018390721) am [Prüfstand a06635c](https://github.com/Griggelor/Qwen4-Rulith/tree/a06635cd32c6e6fa0a98f96be081e301c646a412/verification/test62) · PASS**. 116 Anfragen einschließlich der bisherigen 84. Bei beiden Teiländerungen blieben Name, alle Argumente und die Zeilenumbrüche erhalten. Je vier vollständige Antworten mit und ohne Streaming, im Direktpfad und mit MTP-Konfiguration. Je zwölf Abbrüche wurden gesperrt. Die acht neuen vollständigen Fälle enden am HTTP-Empfänger. Sie enthalten keine lokale oder produktive Speicherung. Freie Generierung, Studio, GPU und tatsächliche HA-Konfiguration bleiben offen.

## MCP-Namen und oMLX #6647

[oMLX #6647](https://github.com/jundot/omlx/issues/6647) betraf die Mistral-Auswertung in MLX-VLM. Die Suche nach Wortzeichen vor `[ARGS]` konnte erst hinter dem letzten Bindestrich anschlagen. [oMLX änderte dafür die Parserwahl](https://github.com/jundot/omlx/commit/ee8e69875c8496f1bbafea042f9e7a7271a95fbf). Die Wiederholung eines Aufrufs an ein unbekanntes Werkzeug und die früher beobachtete periodische Wiederholung im Thinking sind getrennte Symptome.

**Quellvergleich am 22.12.2026** · Im geprüften Studio-Stand erzeugen [Anlage](https://github.com/unslothai/unsloth/blob/bbbb2e89673f0352445a1bdfaa6ef65126f576d8/studio/backend/routes/mcp_servers.py#L745-L749) und [Import](https://github.com/unslothai/unsloth/blob/bbbb2e89673f0352445a1bdfaa6ef65126f576d8/studio/backend/routes/mcp_servers.py#L1267-L1271) eine 16-stellige Hex-ID. Die [Namensbildung](https://github.com/unslothai/unsloth/blob/bbbb2e89673f0352445a1bdfaa6ef65126f576d8/studio/backend/core/inference/tools.py#L15439-L15473) nutzt für gewöhnliche Server diese ID und den Werkzeugnamen. Der Anzeigename ist dabei kein Teil des Präfixes. Verwaltete Server und zu lange oder ungültige Namen haben Sonderregeln. Die [Mistral-Namensregel](https://github.com/unslothai/unsloth/blob/bbbb2e89673f0352445a1bdfaa6ef65126f576d8/studio/backend/core/inference/tool_call_parser.py#L417) erlaubt Bindestriche und wird [direkt hinter dem Marker](https://github.com/unslothai/unsloth/blob/bbbb2e89673f0352445a1bdfaa6ef65126f576d8/studio/backend/core/inference/tool_call_parser.py#L3366-L3376) angesetzt. Die installierte Studio-Version, der damalige Modellkatalog und der tatsächlich benutzte Pfad sind unbekannt.

Beim isolierten Vergleich der beiden regulären Ausdrücke blieben `ha_config_set_helper` und die Variante mit Hex-ID in beiden Fällen intakt. Bei `mcp__home-assistant__ha_config_set_helper` blieb unter der alten VLM-Regel nur `assistant__ha_config_set_helper` übrig. Die Studio-Regel erhielt den vollständigen Namen. Dieser Vergleich prüft nur die Namensausdrücke.

Die [Rulith-Grammatik](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/common/parsers/ministral3.cpp#L87-L103) verwendet den angebotenen Namen wörtlich. Die [Test61-Abschlussprüfung](../../research/test61/engine.patch#L190-L242) vergleicht den Rohtext vor `[ARGS]` mit dem Katalog (`unknown_name`) und den erkannten Namen mit der Parserausgabe (`parser_name`). Wenn das Modell selbst ein anderes zulässiges Werkzeug wählt, kann ein reiner Namensvergleich die Absicht nicht erkennen.

**[Windows-CPU-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51017080187) am [Prüfstand 2e9cfa3](https://github.com/Griggelor/Qwen4-Rulith/tree/2e9cfa3f749bdd05cec81633f0776ac872945287/verification/test62) · PASS**. Das ursprüngliche Test61-Paket bestand die 52 bisherigen und 32 zusätzlichen Anfragen. Insgesamt vier Vorschauen, 20 isoliert gespeicherte und zurückgelesene Updates, 60 gesperrte Längenstopps. Die neuen Aufrufe verwenden die erweiterte Struktur mit sechs äußeren und fünf inneren Feldern. Der jeweils kürzere Name war bewusst als zweites Werkzeug mit identischem Schema zugelassen.

| Vorgegebener Name | Zusätzlich angebotener Name | Vollständig und exakt | Abbrüche gesperrt |
| --- | --- | ---: | ---: |
| `mcp__0123456789abcdef__ha_config_set_helper` | `ha_config_set_helper` | 4/4 | 12/12 |
| `mcp__home-assistant__ha_config_set_helper` | `assistant__ha_config_set_helper` | 4/4 | 12/12 |

[Versuchsaufbau](template_http.py) mit synthetischen Tokenstücken, HTTP und SSE sowie Direktpfad und MTP-Konfiguration. Der zweite Name ist unmittelbar hinter dem Bindestrich geteilt. Erst nach exakter Prüfung von Name und Argumenten geht der Auftrag an den lokalen Testempfänger. Die MTP-Kontrolle bestätigt Vorschläge in einer gesonderten Anfrage. Kein Nachweis für akzeptierte Entwürfe pro Werkzeugaufruf. Freie Generierung mit Nano, der Studio-Client, die Ziel-GPU und das reale MCP-System wurden in diesem Lauf nicht ausgeführt.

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
