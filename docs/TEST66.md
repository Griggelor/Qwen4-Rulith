# Test66 · Nano mit separatem Q8_0-Kopf

1. Im Einzelslot mit kompatiblem Sampling erlaubt der getrennte Kopf jetzt echte Textvorschläge über den vorhandenen Zielverifizierer. Seed, Audio, Beam-Familien, synthetische Annahme und Backend-Sampling bleiben ausgeschlossen.
2. Die Suche läuft vor der Breitenwahl. Die MTP-Statistik sieht keine Kopierrunden. Bei ausbleibendem Vorschlag arbeitet der bisherige Modellpfad.
3. Der erste bestätigte Token initialisiert den Index mit dem tatsächlichen Prompt einschließlich wiederverwendeter Präfixe und Werkzeugtexte. Danach kommen nur bestätigte Tokens hinzu.
4. Steuerzeichen unterbrechen den aktuellen Abschnitt. Alte Vorkommen bleiben bis zum Ende der Anfrage verfügbar. EOG, unbekannte, reservierte und benutzerdefinierte Spezialtokens werden ausgefiltert.
5. Bildplätze trennen Textabschnitte. BF16-Projektor, FP32-Akkumulation, Q4_K_XL, HIP-Bibliotheken und Bildprüfungen bleiben unverändert.
6. Vier Indexstufen prüfen exakte Suffixe von 4 bis 32 Tokens, jeweils bis zu 32 Kandidaten. Der gemeinsame Index unterstützt sieben Folgetokens. Nano bleibt durch die geprüfte Rückrolltiefe und die vorhandene Familiengrenze auf höchstens fünf begrenzt.
7. Die vorhandene Zeitmessung wählt Breiten von 1 bis 3 am zugelassenen Q8_0-Kopf. Q4R_WIDTH66 meldet die Zulassung. Q4R_ROUND63 zeigt die ausgeführten Runden.
8. Der Server misst Wartezeiten und Prüfaufwand getrennt für Prompt und Generierung. Er spart bei dichten Ausgaben wiederholte Getter und vermeidet bei Kopien die zweite Verlaufskopie. Die Prüfung aller Werte und der Modellkopf bleiben erhalten.

Die Geräteprüfung umfasst einen kurzen Wiederholungsfall, den unveränderten Werkzeugverlauf und neun Bilder plus ein separat nachgereichtes Bild. Ein Log mit ausschließlich Q4R_BANK64 genügt nicht. Für die Funktionsprüfung muss Q4R_DICT66 verifizierte Vorschläge und angenommene Tokens zeigen.
