# Test65 · Gerätebefund und Anlass für Test66

24.12.2026 · Privater Studio-Lauf, keine Rohdaten im Repository. Die Zähler aus sechs Antworten stimmen überein. Vier Werkzeugaufrufe waren erfolgreich. Dies ist ein einzelner kombinierter Lauf. Ein kontrollierter Geschwindigkeitsvergleich fehlt.

| Messung | Beobachtung |
|---|---|
| Bilder | 9 GPU-Übergaben, 7.017 Positionen, keine Rettung und keine nichtendlichen Ergebnisse. Der separate zehnte Aufruf fehlt. |
| Bildprojektion | 214 konvertierte F16-Matrizen. Bei Bild 4 lag der größte Betrag am Eingang des Abwärtsprodukts bei 66.068. Eine F16-Konvertierung wäre dort übergelaufen. An den Ausgängen lagen 20.814 Werte im Überlaufbereich, Spitze 362.496. |
| Langer Prompt | 113.322 neue Positionen in 116,909 s, rund 969 Positionen/s. |
| Generierung | 3.384 Tokens einschließlich des ersten Tokens jeder der sechs Antworten. 3.378 Folgetokens in 108,185 s, rund 31,22 Tokens/s. |
| MTP | Alle 1.663 Runden hatten Breite 3. 1.715 von 4.989 Vorschlägen bestätigt. Positionen 1, 2 und 3 lieferten 993, 511 und 211 Tokens. |
| Wörterbuch | Keine echte Kopierrunde. Der Beobachter sah bei 3.250 Prüfungen 36 passende Enden, 29 richtige nächste Tokens und 239 Verdrängungen. 35 der 36 Treffer stammen aus dem kurzen Chat. |

## Quellvergleich

Der passende getrennte Q8_0-Kopf wird von der Test64-Abkürzung erkannt. Der bisherige Nano-Wörterbuchzweig verlangte für dieses Breitenprofil einen eingebetteten Kopf. Der alternative Echtzeitpfad schloss den verwendeten probabilistischen Modus aus. Die optionale Breitenwahl war abgeschaltet. BANK64 beobachtete nur den bereits generierten Text. Weder der gesamte frühere Chat noch Werkzeugergebnisse waren in diesem Beobachter als vollständige Suchbasis vorhanden. Die Zahlen sind deshalb keine Schätzung der möglichen Annahmerate.

Frühere Ergebnisse aus [Test55](FIELD55.md) und [Flash Next](FIELD61B.md) belegen den Nutzen echter Kopierrunden. Andere Modelle und andere Vorschläge erlauben keinen direkten Sollwert. Ohne private Tokens lässt sich die frühere Anfrage nicht nachträglich exakt nachspielen.

## Kosten

Der [Auswerter](../verification/test66/field66.py) ordnet 95 GPU-Messpunkte mit 55 Knoten einem einzelnen Vorschlagsfenster bei Breite 3 zu. Das Ausgabeprodukt belegte dort im Mittel 3,813 von 4,946 ms. Bei den Zielgraphen ergaben 14 bzw. 12 Messpunkte nur 9,19 bzw. 8,57 Prozent. Die 77,1 Prozent beziehen sich ausschließlich auf die erste Stichprobe. Überlappende und unklare Messpunkte sind ausgeschlossen.

Im langen Prompt lagen 80,152 von 80,161 Sekunden des Prüfzeitfensters in Blöcken ohne Logits. Der Zugriff auf den NextN-Puffer wartet auch auf bereits gestartete GPU-Arbeit. Der Zeitwert lässt sich daher weder als CPU-Prüfaufwand interpretieren noch als vollständig einsparbare Laufzeit. Test66 trennt erstmals diese Anteile.
