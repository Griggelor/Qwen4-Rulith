# Test58 für Unsloth Studio

[ZIP und Prüfsummen](PORTABLE.md) · [Prüfstatus](STATUS.md) · [Feldbeobachtungen mit Test57](FIELD57.md) · [Messplan](BENCHMARK_PROTOCOL.md) · [Quellstand des Baus](https://github.com/Griggelor/Qwen4-Rulith/tree/c36e211082dcaf8df2368d62f2ec30fbced13fe8)

## Inbetriebnahme

Windows x64, Strix Halo gfx1151 und das vorhandene Unsloth Studio. Beide ZIP-Ebenen in ein neues Verzeichnis entpacken. In Studio den Ordner `hip` wählen. `.kpack` bleibt auf derselben Ebene wie `hip`. Das bisherige Paket zur Rückkehr aufbewahren. Modelle, Projektor und zulässige Drafter bleiben separat. Die normalen Automatikpfade brauchen keine weiteren Einstellungen. Beim Start im Log den Marker `Q4R_TEST58 build=c36e211082dcaf8df2368d62f2ec30fbced13fe8` prüfen.

Für den ersten Feldversuch die bisherigen Modell-, Sampler-, Cache- und Kontexteinstellungen beibehalten. Die ursprüngliche Aufgabe vor dem Zurückspulen sichern. Automatische Auswahl und die Zeitmessungen sind experimentell.

## Nano

Die über 138.000 Texteingabetokens aus Test57 wurden erfolgreich verarbeitet. Erst die Folgeantwort nach einem Werkzeugergebnis lief in Wiederholungen. Beim dazugehörigen Start fehlte der Nachweis eines aktiven Bild-Decodes. Der kurze erfolgreiche Bildtest war ein eigener Start.

Test58 prüft bestätigte Ausgabetokens pro einzelner Nano-Anfrage mit Sampler. Die Prüfung umfasst die direkte Zielausgabe und ebenso verifizierte spekulative Ausgabe. Prompt, unbestätigte Vorschläge und frühere Antworten werden nicht als neue Ausgabe gezählt. Parallele Antwortvarianten und Audio sind ausgenommen.

| Beobachtung | Verhalten |
| --- | --- |
| Exakter Block von 128 bis 4.096 Tokens dreimal hintereinander | `Q4R_REPEAT58` mit `action=observe`. Bei aktiver Denkphase pausieren die beiden Kopierpfade für diese Anfrage. Das Zielmodell prüft weiter. |
| Weitere zwei ununterbrochene Perioden in der Denkphase | Am nächsten geeigneten Ende einer verifizierten Gruppe mit vollständigem UTF-8 endet die Ausgabe standardmäßig mit `action=limit`. Die Antwort kann ohne abschließenden sichtbaren Text bleiben. |
| Gleiche Wiederholung außerhalb der erkannten Denkphase | Nur Beobachtung. Zitate, Code, Tabellen oder Werkzeugtext werden deswegen weder gekürzt noch umgeschrieben. |
| Neue Anfrage oder Abweichung vom periodischen Muster | Neue Zählung. Eine ausgelöste Kopierpause endet mit der Anfrage. |

Der Sampler muss den Denkzustand tatsächlich als aktiv melden. Bei unbekannter Denkphase bleibt die Prüfung beobachtend. Ein begrenzter Index über 16-Tokens-Folgen findet Kandidaten, die einzeln durch Tokenvergleich geprüft werden. Der Speicherbedarf beträgt rund 96 KiB pro aktivem Slot. Abgewandelte Formulierungen, sehr kurze Perioden und verdrängte Kandidaten können entgehen. Eine absichtliche exakte Wiederholung innerhalb der Denkphase kann das Limit auslösen. Hohe Akzeptanz allein hat keine Wirkung. Die Ursache des privaten Vorfalls ist weiter offen.

Für den Feldtest zuerst die lange Folgeantwort nach dem Werkzeugergebnis prüfen. `Q4R_GUARD58 armed=1` bestätigt die Bereitschaft. Bei einer Wiederholung `period`, `copies`, `thinking`, `source`, `paused` und `action` getrennt auswerten. Ein Schutzstopp, ein normaler Abschluss und ein Benutzerabbruch sind drei verschiedene Ergebnisse. Danach im selben Chat eine kurze Folgefrage testen. Für Bildverläufe Projektor, `Q4R_IMAGE57`, tatsächlich neu verarbeitete Bilder und erhaltenes Präfix prüfen.

## Flash Next

Für den Automatikversuch einen Slot verwenden und bei Temperatur 0,6 den Seed offenlassen. Genau einen passenden MTP-Kopf und eine zugelassene DFlash2-Datei bereithalten. Keinen einzelnen Drafter erzwingen. [Ladebedingungen](BUILD56.md#voraussetzungen-und-rückfall) und [Medienroute](BUILD57.md) gelten weiter. Ein tatsächlicher Moduswechsel verwirft den bisherigen Präfixzustand.

Die MTP-Steuerung glättet Zeit und tatsächlich ausgegebene Tokens getrennt. Damit gewichtet der Quotient lange und kurze Runden nach ihrem Beitrag zur Ausgabe. Der Start vergleicht direkte Schritte und die zulässigen MTP-Breiten eins bis drei. Rotierende Proben halten die Alternativen im Vergleich. Breite und Kopierlänge sind getrennt. Explizite Obergrenzen gelten weiter. Die bestehende Medienroute wechselt bei zugelassenem Paar für Bilder auf MTP. Bei reinem Text kann wieder das Paar arbeiten.

Auf Windows prüft die automatische Paarwahl freien Haupt- und Gerätespeicher getrennt. Jede Sicht behält mindestens 2 GiB oder 15 Prozent des jeweiligen Gesamtwerts als Reserve, je nachdem, was größer ist. Die Werte werden bei gemeinsam genutztem Speicher nie addiert. Die bisherige Rechnung bleibt als `Q4R_MEMORY56` sichtbar. Die neue Entscheidung steht bei aktivem Regler in `Q4R_MEMORY58`.

Die kleinere KV-Schätzung setzt geprüfte Metadaten voraus. Dazu gehören die erlaubten DFlash2-Dateien mit fünf lokalen Schichten und Fenster 2.048, ein passender einzelner MTP-Kopf, passende KV-Typen und ein deaktivierter vollständiger SWA-Cache. Bei unbekannter Geometrie bleibt die konservative Rechnung. Die neue Kontextkomponente ist höchstens so groß wie vorher. Sie rechnet mit 4 KiB je Kontextposition für MTP, 128 KiB pro reservierter lokaler Position und 1 GiB Puffer. Für das lokale Fenster gelten mindestens 8.192 Positionen und eine auf 512 aufgerundete Kapazität für Fenster, Mikrobatch und 512 zusätzliche Positionen. Andere Kosten bleiben erhalten.

Im Rechenbeispiel mit 262.144 Kontextpositionen und Mikrobatch 2.048 sinkt der Kontextansatz von 16.384 auf 3.072 MiB und die gesamte Zusatzschätzung von 24.677 auf 11.365 MiB. Das ist eine Modellrechnung. Die realen freien Werte beider Sichten und der Erfolg der Allokation entscheiden. Nach dem Laden werden die Reserven und bei reduzierter Schätzung die Laufzeitgeometrie kontrolliert. Bei Fehlschlag bleibt MTP der Rückfallpfad. `Q4R_POOL58` meldet Stichproben beim Paarladen und am Antwortende. Deren Minimum kann eine kurzzeitige Lastspitze übersehen.

Im Feld Zulassung, Laden, Vorschläge beider Köpfe und Rückkehr zum Text getrennt prüfen. Dazu `Q4R_LOAD56`, `Q4R_MODE56`, `Q4R_WIDTH58` und die tatsächlichen Runden auswerten. Eine Berechtigung oder das bloße Vorhandensein zweier Dateien belegt keine gemeinsame Arbeit.

## Muse Glimmer 1.5

Die DFlash2-Steuerung vergleicht Ausbeute pro Zeit in Blöcken aus vier Runden. Nach Breitenwechseln trennt sie Anlauf und Messung. Mindestens drei gemessene Runden je untersuchter Breite und spätere rotierende Proben verringern den Einfluss einzelner Ausreißer. Bei höchstens zwei erfolgreichen ersten Vorschlägen in acht Versuchen folgen vier direkte Runden bis zur neuen Probe. Bisher waren es 16. Exakte Kopien behalten ihre eigene Grenze von bis zu sieben Tokens.

Die kumulierten Werte von `Q4R_MUSE57` erscheinen bereits früh und danach regelmäßig. Den jeweils letzten Stand pro Größenklasse auswerten. Die Werte dürfen nicht über Zwischenstände summiert werden. Bei asynchronem HIP bilden die Phasen auch Wartezeiten ab. Die gesonderte Synchronisationsprobe verändert die Laufzeit. Den kalten Prefill getrennt von den DFlash-Runden messen.

## Optionale Diagnose

Die Schalter sind für getrennte Vergleichsläufe nach einem vollständigen Serverneustart vorgesehen. Für den normalen Studio-Test die Vorgaben verwenden.

| Einstellung | Zweck |
| --- | --- |
| `Q4R_TEST58=0` | Neue Regler auf das bisherige Verhalten zurückstellen. Zum Vergleich mit dem ursprünglichen Binärstand das getrennte Test57-Paket verwenden. |
| `Q4R_REPEAT58=0` oder `Q4R_REPEAT58_SHADOW=1` | Nano-Prüfung abschalten oder nur protokollieren. |
| `Q4R_REASON_END58=1` | Optional das vorhandene Ende der Denkphase anfordern, falls der Sampler es unterstützt. Sonst greift das Limit. Separat zu qualifizieren. |
| `Q4R_LOOKUP32=0` | Ältere Kopiersuche getrennt prüfen. Die tatsächlich gewählte Route kontrollieren. |
| `Q4R_WIDTH58=0` oder `Q4R_WIDTH58_FIXED=0…7` | Vorherige Flash-Steuerung oder feste MTP-Breite. Null als feste Breite wählt direkte Schritte für diesen Regler. Laufzeitgrenzen bleiben wirksam. |
| `Q4R_BUDGET58=0` | Bisherige Paarrechnung. |
| `Q4R_VISION57=0` | Gesamte Test57-Medienoptimierung für eine gesonderte Kontrolle abschalten. |
| `Q4R_MUSE58=0` oder `Q4R_MUSE58_FIXED=1…7` | Bisherige Muse-Steuerung oder feste Breite im zulässigen Bereich. |
| `Q4R_PAUSE43=0` | Pausen separat abschalten. |
| `Q4R_MUSE57_TRACE=0` oder `Q4R_MUSE57_FENCE=1` | Aufwand der Messung prüfen oder für eine isolierte Diagnose synchronisieren. |

Die [Messwerkzeuge](../verification/analysis58/EXPERIMENTS.md) sind optional. Sie gehören nicht zum Studio-Start. Private Gesprächsinhalte und Rohlogs bleiben lokal.
