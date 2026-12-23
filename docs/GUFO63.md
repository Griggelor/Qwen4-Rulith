# Nano unter Lemonade und Gufo 0.44 · 23.12.2026

[Roadmap](ROADMAP.md) · [Test62 auf dem Gerät](FIELD62.md) · [Test63-Startbefund](FIELD63.md)

**Externe Feldbeobachtung.** Vom Anwender als 130k-Bildlauf mit Nano Vision und MTP bezeichnet. Der Ausschnitt zeigt drei vollständig protokollierte warme Antworten. Kein Kaltstart, keine vollständigen Bildpositionen, kein Nachweis identischer Gewichte, Sampler oder Werkzeugverläufe. Die Versionsangabe stammt vom Anwender. Nur aggregierte Messdaten.

| Kontext bei Start der Ausgabe | Davon live wiederverwendet | Frisch | Ausgabe | Gufo Decode in Tokens/s | Annahmen / Vorschläge | Runden |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 115.373 | 115.351 | 22 | 26 | 78,6 | 19 / 29 | 7 |
| 115.423 | 115.399 | 24 | 26 | 78,3 | 19 / 29 | 7 |
| 115.480 | 115.449 | 31 | 1.665 | 49,1 | 839 / 1.801 | 826 |

Die lange Antwort endet regulär bei 117.145 Positionen. 99,973 % des Prompts waren im Speicher verfügbar. Die gemeldeten 309,7 Prefill-Tokens/s beziehen sich auf 31 neue Positionen. Der kalte Aufbau mit Bildern und die Zielmessung bei 131.072 frischen Textpositionen bleiben offen. Die rund 78–80 Tokens/s der kurzen Antworten sind keine Dauerrate.

## Was für die Optimierung zählt

Für die lange Antwort meldet Gufo 34.057,6 ms Gesamtdauer und 139,2 ms bis zum ersten Token, davon 37,8 ms Warteschlange laut separatem Zähler. Lemonade meldet rund 100 ms bis zum ersten Token und 49,14 Tokens/s. Die beiden Zeitgrenzen getrennt halten.

- Aus den Gufo-Zeiten ergeben sich für die lange Antwort 33.918,4 ms nach dem ersten Token. 1.664 Folgetokens in diesem Fenster ergeben 49,06 Tokens/s. Einschließlich der ersten Wartezeit ergeben 1.665 Tokens über die erfolgreiche HTTP-Anfrage 48,89 Tokens/s. Vorherige Ablehnungen bleiben außen vor.
- 46,59 % Annahme. 2,180 Vorschläge und 2,016 Ausgabetokens je gemeldeter Runde. Die Gufo-Zähler erfüllen 826 + 839 = 1.665. Für einen Vergleich ohne erstes Token sind es rechnerisch 2,015 Folgetokens und 41,06 ms je Runde. Das ist ein Näherungswert aus der Wandzeit, keine gemessene Kernelzeit. Bei den kurzen Antworten stimmen die gemeldeten Raten mit dieser Rekonstruktion weniger gut überein.
- [Test62 Nano-MTP](../verification/analysis62/field62.json) erreichte über acht Antworten ab 134.073 frischen Positionen 33,54 Tokens/s, 52,17 % Annahme, 1,928 Folgetokens und 57,49 ms je Prüfung. Dort zählen die Prüfungen plus Annahmen bereits die Folgetokens. Andere Zählgrenzen, Kontextlängen, Aufgaben und Modellkonfigurationen verhindern eine belastbare Aussage zum relativen Geschwindigkeitsgewinn.
- Bei unveränderter Test62-Ausbeute erfordern 49,1 Tokens/s rund 39,27 ms je Runde. Für 100 bzw. 130 Tokens/s wären es 19,28 bzw. 14,83 ms. Für die nächste Messung Zeit pro Runde und bestätigte Folgetokens gemeinsam auswerten. Draft, Zielverifikation, Ausgabekopf, Sampling, Synchronisation und Wiederherstellung trennen. Die höhere Annahmequote allein garantiert keinen höheren Durchsatz.

## Sechs abgewiesene Anfragen

Vor jedem der drei Erfolge stehen zwei HTTP-400-Antworten mit `context_length_exceeded`. Die sechs gemeldeten Serverdauern summieren sich auf 463,0 ms. Der Zeitabstand vom Eingang der ersten Ablehnung bis zum Eingang der nächsten erfolgreichen Anfrage beträgt je Gruppe rund 2,1–2,3 s. Darin können Clientarbeit und andere Aufgaben liegen. Aus Größe und Reihenfolge der Anfragen folgt weder, dass Bilder entfernt wurden, noch dass alle Anfragen Wiederholungen derselben Aufgabe waren.

Für einen belastbaren Vergleich den tatsächlich wirksamen Kontext, reservierte Ausgabe, gerenderte Text- und Bildpositionen, erhaltene Medien, Cacheübernahme und Anfragetyp für erfolgreiche und abgewiesene Aufrufe getrennt erfassen. Den Kaltstart mit neun Bildern, eine lange warme Fortsetzung und die Zeit bis zur abgeschlossenen Aufgabe separat bewerten.
