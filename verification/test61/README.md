# Test61 · Prüfungen und Grenzen

[Anleitung](../../docs/BUILD61.md) · [Status](../../docs/STATUS.md) · [Roadmap](../../docs/ROADMAP.md) · [Test60-Vorstudie](../analysis61/README.md) · [Quellinventar](../../research/test61/expected.json)

Alle Laufzeitversuche hier verwenden synthetische Daten. Einen Test mit CPU-Backend, einen erfolgreichen HIP-Bau und einen Versuch mit echten Gewichten auf der Radeon getrennt werten. Die Testprogramme werden nicht für den Betrieb des Studio-Pakets benötigt.

## Ergebnisse

[Messdaten](results.json) · [Windows-CPU-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50950261356)

- 568 zulässige Varianten freigegeben, 810 fehlerhafte Varianten und 1.378 Längenstopps ohne ausführbare Aktion. Keine vorzeitigen Werkzeug-Deltas in diesen Tests.
- Über HTTP vier gültige Änderungen unabhängig zurückgelesen und zwölf negative Fälle verworfen. Zusätzlich acht bestätigte Änderungen und 40 gesperrte Limits im separaten, über die API gesteuerten Lauf ohne Eingriff in den Ergebnisleser.
- Bei 13 Batch-/Microbatch-Paaren mit Referenz 2.048/64 jeweils 272 Logits an Position 2.048 verglichen. Identisches Top-1 und identische Top-5-Menge. Maximale absolute Differenz 0,000207722 bei 2.048/32 und 2.048/65, sonst null. Kein NaN/Inf, kein Wert außerhalb von `0,001 + 0,001 × |Referenz|`. Dieser Grenzwert gilt nur für die synthetische CPU-Prüfung.
- Test61 auf echten Modellen, GPU-Ausführung und Messung des Zeitgewinns, Studio-Fehlerbehandlung und realer Home-Assistant-Zustand **NOT_RUN**.

## Werkzeugausgabe

| Prüfung | Umfang und Aussage |
| --- | --- |
| [Schema](schema.cpp) | UTF-8 und Unicode-Escapes, doppelte Schlüssel, große Dezimalwerte, lokale Referenzen, rekursive Fehler, optionale Werte, Längen und Grenzen. |
| [Serverzustand](final.cpp) | Wirkliche Sitzung, PEG-Parser, Antwortzustand und beide Ausgabeformate. Vollständig, an jeder inneren Bytegrenze zweigeteilt und byteweise, jeweils mit EOS und Längenstopp. Enthält die ursprünglichen 475 positiven und 429 negativen Fälle aus der [Vorstudie](../analysis61/parser.csv). Weitere Fälle umfassen echte UTF-8-Bytes und einen fehlerhaften zweiten Aufruf. |
| [HTTP und SSE](wire.py) | In einer separaten CPU-Kopie wird nach den übrigen Messungen die künstliche Antwort direkt vor dem Ergebnisleser ersetzt. Server, Vorlage, Parser und HTTP-Wege bleiben im Test. Je Chat Completions und Responses mit und ohne Stream. Gültig, abgebrochen, Limit und gemischte Gruppe. Der Eingriff gehört ausschließlich zum Prüfprogramm. |
| [Native Generierung](native_calls.py) | Separates synthetisches GGUF, fünf gezielt priorisierte Tokenstücke, echte Grammatik, EOS und Limits nach Stück 1 bis 5. Zehn vorherige Werkzeugrunden. [48 Fälle](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50950261330) bei direkter Ausgabe und konfiguriertem MTP bis drei, zwei Samplerprofilen und beiden Übertragungsarten. Acht gültige Ergebnisse, 40 gesperrte Limits. Der MTP-Kontrollauftrag muss Entwürfe melden. Das beweist keinen Entwurf für jedes Werkzeugtoken. |
| [Speichern](mcp61.py) | Je gültigem Fall ein eigener Testzustand. Die Prüfung erwartet `2 * x + 3`, Werte 11 und 3 bei Eingabe 4 und 0, eine einzige gespeicherte Änderung sowie unveränderte Nachbarfelder. Neue Sitzung und neuer Prozess. Für abgewiesene Serverausgaben wird kein Werkzeug aufgerufen. |

`native_calls.py` nutzt die [im Engine-Stand enthaltene Vorlage](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/models/templates/mistralai-NemoChonk.jinja). `temperature/top_p/min_p` sind `0.6/0.95/0` und `1/1/0.005` bei Top-k 20 und Presence Penalty 1,5. Der feste Seed und `logit_bias` erzeugen kontrollierte Inhalte. Die Ergebnisse sind keine Erfolgsquote bei freier Generierung, kein Vergleich der Modellqualität und kein Beleg für aktives Wörterbuch. Ein früher Versuch mit einem einzigen künstlichen Token einschließlich Stoppsuffix löste einen [Grammatikfehler vor der Ausgabeprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50949268726) aus. Diese künstliche Form bleibt ein bekannter Sonderfall.

### Isolierter MCP-Dienst

Der Test verwendet eine Teilmenge von [MCP 2025-06-18](https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle) über [stdio](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports). Auf Initialisierung und Bestätigung folgen [Werkzeugliste und Aufrufe](https://modelcontextprotocol.io/specification/2025-06-18/server/tools). Der Testclient prüft die Anfragenummer und gleicht Text- und strukturierte Ergebnisse ab. Als Speicher dient eine temporäre SQLite-Datenbank. Es gibt keine Verbindung zu Studio, Home Assistant oder einem echten Gerät.

1. Normaler Abschluss und erneuter identischer Auftrag. Eine zweite Ausführung wird nach Rücklesen unterdrückt.
2. Prozessende vor Commit. Nach Neuverbindung den unveränderten Stand prüfen, dann genau einen erfolgreichen Versuch zulassen.
3. Prozessende nach Commit vor der Quittung. Nach Neuverbindung lesen, keinen weiteren Schreibzugriff senden.
4. Erfolgsquittung ohne Änderung. Der getrennte Lesezugriff entdeckt die Abweichung.
5. Nur Laufzeitwert geändert. Lesezugriff auf die gespeicherte Konfiguration und erneuter Prozessstart trennen Laufzeit und dauerhaften Wert.

Diese Regeln gelten für den Testclient. Die ausgelieferte Engine hat keinen Zugriff auf den Gerätezustand und führt keine Schreibwiederholungen aus. Der Testdienst verarbeitet nur die beiden fest vorgegebenen Berechnungen.

## Reproduktion

Vom Repository-Stamm mit Python 3 und aktiven Assertions ausführen.

```sh
python verification/test61/mcp61.py
python verification/test61/report.py --test
python verification/test61/matrix.py self-test
python verification/test61/routes61_test.py
```

[Quellabgleich und Host-Tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50950261342) führen die [C++-Prüfungen](../../.github/workflows/test61-host.yml) am verifizierten Baum aus. [Serverprüfung](../../.github/workflows/test61-final.yml) und [native Aufrufe](../../.github/workflows/test61-native-calls.yml) bauen auf Windows zwei getrennte CPU-Prüfungen. Rohantworten und Datenbanken bleiben temporär. Private Eingaben oder Daten eines realen Hauses gehören nicht in die Prüfdateien.

## Inferenz und Durchsatz

- [HC-Berechnungen](hc/README.md) gegen FP64. 12.244.752 Vergleiche für allgemeine und spezialisierte Ausdrücke plus 25.374.720 mit simulierter Reduktion bei der kombinierten Vorverarbeitung. Der Test ersetzt die Geräteoperationen durch Host-Operationen.
- [Batch-, Vorlagen- und Samplervergleich](matrix.md) mit expliziter Prüfung gleicher Präfixlänge. Die CPU-Stichprobe prüft die letzte Position nach synthetischem Prefill. Hardwaregrenzen und Ausführungswege separat bestimmen.
- [Routenvergleich](routes61.md) für alternierende Paare. Eingaben, Korrektheit und Zeitgrenzen müssen unabhängig dokumentiert sein.
- [Kaltstart und Bildhistorie](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392313) mit 130.008 frischen Positionen und zwei PNG-Dekodierungen. Danach sechs und sieben weitere Positionen bei Cache-Wiederverwendung. Separat 130.000 frische Textpositionen, dann eine kurze Anfrage.
- [Nano-Zulassung mit Projektor](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392514) und [Wiederholungsschutz](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392409) unter isolierten Testbedingungen. Die künstliche Familien- bzw. Platzierungsfreigabe dieser Prüfungen ist kein Nachweis zur realen GPU-Automatik.
- [CPU-Regressionen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392380), [Werkzeughistorie](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392363) und [Paarwechsel](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392459).

## Paketprüfung

[HIP-Export](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392427) · [Archivprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50953210281) · [13 Originalpakete](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50953210279) · [Dateibericht](../analysis61/package.json)

Die unabhängige Prüfung verifiziert Build-Zuordnung, äußere und innere Hashes, den erneut erzeugten Quellstand, die acht nativen DLLs, Laufzeit und Lizenzdateien, PE-Importe und die Abwesenheit des Testeingriffs. Der Vergleich prüft die Originale 45, 48, 49 und 52 bis 61. Die Greedy-Tokenfolgen von Muse und Nano werden auf CPU verglichen, Nano direkt und mit MTP sowie F16- und Q8-Cache. Der asymmetrische F32-Fall ab Test54 wird je Attention-Modus separat abgeglichen. Der endgültige Server durchläuft zusätzlich die kontrollierten Werkzeugaufrufe. Diese Prüfungen sagen nichts über die realen GPU-Zeiten aus.
