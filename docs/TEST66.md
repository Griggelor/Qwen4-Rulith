# Test66 · Nano mit separatem Q8_0-Kopf

1. Im Einzelslot mit kompatiblem Sampling erlaubt der getrennte Kopf jetzt echte Textvorschläge über den vorhandenen Zielverifizierer. Seed, Audio, Eltern- und Kindanfragen, synthetische Annahme und Backend-Sampling bleiben ausgeschlossen.
2. Die Suche läuft vor der Breitenwahl. Die MTP-Statistik sieht keine Kopierrunden. Bei ausbleibendem Vorschlag arbeitet der bisherige Modellpfad.
3. Der erste bestätigte Token initialisiert den Index mit dem tatsächlichen Prompt einschließlich wiederverwendeter Präfixe und Werkzeugtexte. Danach kommen nur bestätigte Tokens hinzu.
4. Steuerzeichen unterbrechen den aktuellen Abschnitt. Alte Vorkommen bleiben bis zum Ende der Anfrage verfügbar. EOG, unbekannte, reservierte und benutzerdefinierte Spezialtokens werden ausgefiltert.
5. Bildplätze trennen Textabschnitte. BF16-Projektor, FP32-Akkumulation, Q4_K_XL, HIP-Bibliotheken und Bildprüfungen bleiben unverändert.
6. Vier Indexstufen prüfen exakte Suffixe von 4 bis 32 Tokens, jeweils bis zu 32 Kandidaten. Der gemeinsame Index unterstützt sieben Folgetokens. Nano bleibt durch die geprüfte Rückrolltiefe und die vorhandene Familiengrenze auf höchstens fünf begrenzt.
7. Die vorhandene Zeitmessung wählt Breiten von 1 bis 3 am zugelassenen Q8_0-Kopf. Q4R_WIDTH66 meldet die Zulassung. Q4R_ROUND63 zeigt die ausgeführten Runden.
8. Der Server misst Wartezeiten und Prüfaufwand getrennt für Prompt und Generierung. Er spart bei dichten Ausgaben wiederholte Getter und vermeidet bei Kopien die zweite Verlaufskopie. Die Prüfung aller Werte und der Modellkopf bleiben erhalten.

Die Geräteprüfung umfasst einen kurzen Wiederholungsfall, den unveränderten Werkzeugverlauf und neun Bilder plus ein separat nachgereichtes Bild. Ein Log mit ausschließlich Q4R_BANK64 genügt nicht. Für die Funktionsprüfung muss Q4R_DICT66 verifizierte Vorschläge und angenommene Tokens zeigen.

## Ausführung und Grenzen

Die [Serveränderung](../verification/test66/stage66.py) wird auf den festgeschriebenen Quelltext von Test64 angewandt, den Test65 unverändert verwendet. [Index](../verification/test66/dictionary66.h), [Anfragestatus](../verification/test66/request66.h), [Breitenwahl](../verification/test66/width66.py) und [Ausgabeprüfung](../verification/test66/perf66.py) bleiben einzeln prüfbar.

Der Index hält maximal 1.048.576 Positionen einschließlich Trennern. Die Daten belegen bis zu 20 MiB für Einträge und 2 MiB für Verweise zuzüglich Allokator und temporärer Vektorvergrößerungen. Der Index gehört der aktuellen Anfrage. Eine neue Anfrage lernt ihren eigenen gerenderten Prompt erneut. Ausgeblendete frühere Gedankentexte sind nur innerhalb der ursprünglichen Anfrage verfügbar. Spezialtokens unterbrechen Text, auch wenn sie in einer Werkzeugantwort stehen. Normale Texttokens haben keine zusätzliche semantische Klassifikation. Eine umformulierte Antwort kann deshalb trotz identischen Inhalts wenige Treffer liefern.

Der Ziel-Sampler zieht an jeder kopierten Position aus seiner aktuellen Verteilung. Sobald ein Token abweicht, beendet der Verifizierer den Vorschlag. Das gezogene Zieltoken bleibt gültig. Eine leere Vorschlagsverteilung aktiviert diese bereits vorhandene Regel. Replays werden aus dem Lernstrom ausgespart. Grenzprüfungen für Restbudget, Slots, Ausgabezeilen und Rückrolltiefe bleiben wirksam. Die Grenze von fünf für exakte Kopien gilt unabhängig von der MTP-Obergrenze von drei. Die Wiederholungswache und der kurze Rückzug nach erfolglosen Treffern bleiben aktiv.

Das Ausgabeprodukt des Q8_0-Kopfes wird bei einer Wörterbuchrunde als Teil des ersetzten Entwurfs eingespart. Bei einer MTP-Runde bleibt es unverändert. Für dichte Zielausgaben mit drei oder vier Zeilen prüft der Server Anfang, Ende, Eigentümer, Zeilenflags und Abstand. Bei abweichendem Layout folgt der Einzelzugriff. Alle Logits und verborgenen Zeilen werden auf nichtendliche Werte geprüft. Bei reinen Promptblöcken ohne Logits entfällt die Schleife über Ausgabemarkierungen.

## Schalter und Nachweis

| Kontrolle | Wirkung im Standardprofil |
|---|---|
| Q4R_TEST66=0 | Schaltet das neue automatische Profil ab. Eine explizite frühere Breitenfreigabe bleibt wirksam. |
| Q4R_DICT66=0 | Deaktiviert das neue Wörterbuch unabhängig vom Zeitregler. |
| Q4R_SHADOW32=1 | Sucht und zählt, übergibt keine Kopiervorschläge. |
| Q4R_SPLIT_WIDTH66=0 | Schaltet die neue automatische Breitenfreigabe ab. Die Suche bleibt verfügbar. |
| Q4R_NANO60_WIDTH=1, 2 oder 3 | Fixiert die Modellbreite innerhalb der geltenden Grenzen, sobald die Steuerung zugelassen ist. |
| Q4R_GUARD_FAST66=0 | Stellt die ursprüngliche Zugriffsmethode unter Beibehaltung der Messung wieder her. |

Q4R_ADMIT66 zeigt die Anfragezulassung. Q4R_DICT66 trennt Prompttext, Abschnittswechsel, Suchen, Treffer, verifizierte Runden, angebotene und angenommene Tokens. Q4R_WIDTH66 zeigt die neue Breitenfreigabe, ältere reine Embedded-Marker können weiterhin 0 melden. Bei Q4R_ROUND63 bedeutet Quelle 1 Modell und 2 Kopie. Q4R_PERF66 trennt PP und TG sowie die Wartezeit am ersten Getter, die übrige Prüfung verborgener Zeilen einschließlich des zweiten Getters, die Logits-Prüfung und Restzeit.

Der lokale Aufruf `python verification/test66/field66.py LOGDATEI` wertet einen vollständigen Prozess mit Standarddiagnostik aus. Für den Test65-Vergleich steht `--baseline65` vor dem Dateinamen. Der Auswerter meldet inkonsistente, abgebrochene oder wiederhergestellte Abläufe gesondert. Er prüft Zähler statt Antwortqualität. Optionale ROUND36-Zeiten reichen bis zur Verifikation, die reale Ausgaberate kommt aus der Endzeit. Ein Zeitgewinn erfordert abwechselnde Kontrollläufe.

## Reproduzierbare Tests

- [Index](../verification/test66/test_dictionary.cpp) mit 12.000 Orakelvergleichen, kollidierenden Präfixen, Ringüberlauf, Lang- und Kurztreffern sowie Abschnittsgrenzen. AddressSanitizer und UndefinedBehaviorSanitizer in Linux-CI.
- [Anfrage](../verification/test66/test_request.cpp) mit Gedanke und anschließender Antwort, Medienwechsel, abgelehntem Rest, Schattenbetrieb und neuem Slot. Lokal mit `python verification/test66/check_selector.py ENGINE_QUELLORDNER` gegen die geprüfte common/sampling.cpp aus Test63. 8.192 Ziehungsfolgen einschließlich Zufallszustand, alle fünf Ablehnungspositionen und vollständige Annahme bestanden.
- [Breite](../verification/test66/test_width66.py) mit drei künstlichen Kostenprofilen und Veto-Matrix. [Grenzwerte](../verification/test66/test_perf66.py) mit 3.920 Einspeisungen, dichten, dünnen, verschobenen und ausgabelosen Layouts. [Logauswertung](../verification/test66/test_field66.py) mit sechs Tests und unabhängigem Abgleich der [Test65-Messung](FIELD65.md).
- [Getrennter HTTP-Test](../.github/workflows/test66-probe.yml) mit isoliertem CPU-Bau für eine kleine Modellform. Diese Workflow-Datei enthält keinen Export. Nur der [reguläre Bau](../.github/workflows/test66-server.yml) ist als Eingang für den [Paketlauf](../.github/workflows/test66.yml) zugelassen.

## Ergebnis vom 24.12.2026

[Regulärer Windows-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51462874506) und [Paketprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51464474260) PASS. [Servernachweis](../verification/test66/server.json) und [Paketnachweis](../verification/test66/complete.json) enthalten die exakten Eingänge. Alle 1.001 benannten Serverexporte erhalten. 4328 lokale Importsymbole geprüft. Dynamisches Laden auf Zielhardware bleibt offen.

[Isolierter Windows-HTTP-Test](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51463663711) PASS. Bei absichtlich unpassender Fortsetzung blieben 37 von 40 angebotenen Tokens erhalten. Beim exakten Wiederholungsfall waren es 47 von 47 in 16 Kopierrunden. Beide Ergebnisse wiederholten sich mit abgeschalteter Adaption. Im Schattenbetrieb gab es keine Kopierrunde und pro Testanfrage je acht MTP-Runden der Breiten 1, 2 und 3. Der explizite Seed sperrte die automatische Suche. Alle neun Antworten enthielten die erwarteten 64 Tokens. Die Testform verwendet synthetische F32-Gewichte, erzwungene Ausgabe und maximal drei Entwurfstokens. Die Messung belegt die Funktionsweise, keine reale Trefferquote.

Der ausgelieferte Server verwendet die reguläre Größenprüfung. [Test der Zulassung](../verification/test66/test_admission.py) mit simulierten Q8_0-Metadaten bestanden. Windows mit synthetischen Modellen prüfte die Greedy-Ausgabe gegen Test65 bei Breiten 0 bis 3, Cache und Neuberechnung, fehlerhafte letzte Zeilen im getrennten Kopf, Wiederanlauf, Template, Werkzeugabbruch und Folgeanfragen. Der Bildtest verglich konvertiertes F16 und natives BF16 gegen Test64, zusätzlich neun PNGs und einen nachfolgenden Einzelaufruf auf der CPU. Alle 335 Dateien stimmten beim unabhängigen Neuaufbau überein. Defender und ClamAV meldeten keine Funde. Ein Scan belegt keine Risikofreiheit.

NOT_RUN für reale Wörterbuchannahme, Bildqualität, Speicherspitzen, HIP-Parität und Durchsatz in Studio. Der Zeitregler und die Auswahl der Kopiervorschläge können bei stochastischer Generierung einzelne Antworten verändern. Unveränderte Verteilung pro geprüfter Position bedeutet keine identischen freien Antworten.

Die Linux-Signaturaktualisierung konnte keinen laufenden clamd-Dienst benachrichtigen. Die unabhängige Prüfung mit clamscan verwendete Datenbank 28220 und meldete für ZIP und 335 entpackte Dateien null Funde. Defender bestätigte sieben Einzelprüfungen. Beide Scanner haben den identischen Archivhash geprüft.

Die synthetische Bildfolge ergab 7.108 Positionen in zwei Anfragen. Bei vier Prüfungen mit je 109.696 Werten lag die maximale absolute Abweichung gegenüber der Test64-Kontrolle bei 0,000003729. Im variierenden RGB-Test betrugen der relative L2-Fehler 0,292 Prozent und die Kosinusähnlichkeit 0,999996.
