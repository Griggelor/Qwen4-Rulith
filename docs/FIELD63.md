# Test63 · Startabbruch mit Nano UD-Q4_K_XL

[Status](STATUS.md) · [Roadmap](ROADMAP.md) · [Einstieg](START_HERE.md) · [Testcode](../verification/test63/template)

## Befund am 23.12.2026

Drei Starts der ersten Ausgabe von Nano-Complete mit 262.144 Kontextplätzen, einem Slot und 2.048 für Batch und Microbatch endeten mit Exitcode 1. Das Ziel war Nano Preview UD-Q4_K_XL in zwei Teilen. Die zehn Vorwahlen waren gesetzt. Der Server meldete jeweils 41/41 auf die GPU übertragene Ziellagen. Es gab noch keine Nutzeranfrage.

| Methode | Bildprojektor | Letzter erfolgreicher Schritt | Fehler |
| --- | --- | --- | --- |
| Lookup | an | Slot und Kontextinitialisierung | Jinja, Token 21 |
| Lookup | aus | Slot und Kontextinitialisierung | Jinja, Token 21 |
| MTP mit separatem Q8_0-Kopf | an | Draft-Graph, Slot und Kontextinitialisierung | Jinja, Token 21 |

Alle drei endeten mit `common_chat_templates_init: error: Unexpected token: - of type 21`. Die Meldung über den Modellladefehler folgt beim Beenden. Ein Speichermangel ist für diesen Abbruch nicht belegt. Die IM2COL-Warnung beim Bildprojektor betrifft die mögliche Leistung. Der Textstart scheitert an derselben Vorlage. Die Warnung über mehrfach gesetzten Lademodus war ebenfalls nicht fatal.

## Isolierte Reproduktion

Die privaten Protokolle enthalten nur den Anfang der eingebetteten Vorlage. Deshalb ist die genaue lokale Dateirevision unbekannt. Die [öffentliche Vergleichsdatei](https://huggingface.co/unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF/tree/230bd63684ec5070de38c6feecec8ce2767de429/UD-Q4_K_XL) passt zu Name, Aufteilung und Vorlagenanfang. [Begrenzte Metadatenabfrage](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51340312563) des ersten Teils, Feld `tokenizer.chat_template`, 10.060 Bytes, SHA-256 `efbd88e232fd71fa7cdf80842031aa757bc98fe8c97a01c94dd592ee6b57df76`. Keine Gewichte im Testpaket oder Repository.

Im [Windows-Kontrolllauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51340905590) las das alte ZIP die Originalvorlage direkt aus einem winzigen synthetischen GGUF. Derselbe Abbruch trat auf. Mit genau einer Änderung im Kontrollmodell, Klammern um `-1` in Zeile 114 nach `else`, erreichte dieses unveränderte Programm den Bereitschaftszustand. Einfacher Chat, Systemtext mit Verlauf und Werkzeugdefinition wurden formatiert. Eine kurze HTTP-Generierung gelang. Der frühere Test mit expliziter Rulith-Vorlage konnte das Problem in den Metadaten nicht erkennen.

## Reparatur und Grenzen

Der [Lexer](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/common/jinja/lexer.cpp) klassifiziert ein Minus hinter einem Bezeichner als binär. Das betrifft auch das Schlüsselwort `else`. Die [Korrektur](../verification/test63/template/common63.py) erlaubt in `parse_unary_expression` genau die beiden Vorzeichen, wenn ein Operand erwartet wird. Der binäre Pfad für Subtraktion, Addition und Verkettung bleibt erhalten. Das gilt im gemeinsamen Jinja-Parser für alle Modelle. Keine Umschreibung der Vorlage, keine Änderung an den GGUF-Dateien, kein Ausweichen auf ChatML.

Die [Windows-Bibliothek](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51340680687) entsteht aus dem geprüften Test63-Quellbaum mit der fixierten TheRock-Version. Beim separaten Host-Bau sind HIP-Abhängigkeiten für die temporären Linkbibliotheken abgeschaltet. Ausschließlich `llama-common.dll` kommt aus diesem Bau ins Paket. Der alte Buildmarker bezeichnet weiterhin den Server. Das Manifest enthält unter `sources.jinja63` den gesonderten Nachweis der Parserrevision. Die Version R1 erkennt man am Paketnamen, an der Startdatei und am Manifest.

## Ergebnis der Revision R1

[Windows-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51342436724) bestanden. Unveränderte eingebettete Vorlage ohne Spekulation, mit ngram-mod und mit synthetischem eingebettetem MTP. Die drei Chatfälle je Modus stimmen bytegenau mit der geklammerten Kontrolle überein. Kurze Generierung pro Modus erfolgreich. Vorzeichen, Subtraktion und ungültige Verkettung separat getestet. Für die 148 kontrollierten Werkzeugfälle wurde dieselbe öffentliche Vorlage explizit übergeben. Weder der reale separate Q8_0-Kopf noch das Bildmodell oder das reale Langkontextverhalten sind dadurch geprüft.

## Getrennte Folgeaufgabe

In der MTP-Konfiguration wurden die 40 Zielblöcke und der separate Draft geladen. `owner=mtp` und ein ausgeführter Draft-Graph sind belegt. `embedded=0` und `Q4R_NANO62 ... active=0` zeigen, dass die adaptive Breitenwahl für den eingebetteten Kopf hier nicht zugelassen wurde. Diese Schranke bleibt bestehen. Für eine Erweiterung sind eigene Prüfungen der Verifikation, verworfener Tokens, Wiederherstellung und Bildfolgen mit getrenntem Draft nötig. Die Starts liefern keine Messung von PP, TG oder Annahmeraten. Eine angeforderte Option oder ein geplanter Graph allein belegt keinen Nutzaufruf auf der GPU.
