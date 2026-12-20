# Längere Textvorschläge für Muse, Flash Next und Nano

[Test42](TEST42.md) · [DFlash-Tiefe und Messwerte](TEST42_DRAFT.md) · [Änderungen an der Serverlogik](../research/test42/lookup42.py) · [Index und Grenzen](../research/test42/copy42.h)

## Was das Wörterbuch nachschlägt

Das Wörterbuch besteht aus der bisherigen Tokenfolge der laufenden Anfrage. Häufige kurze Fortsetzungen und ähnliche Formulierungen bleiben über das [Chat-Lexikon und die Phrasensuche](TEST41.md) verfügbar. Test42 erweitert den exakten Teil. Das ist bei wiederkehrenden Zitaten, Bezeichnern, Code und strukturierten Antworten besonders relevant. Frei formulierter neuer Text kann kaum direkte Treffer liefern. Für das erste Einlesen eines frischen Prompts ist kein Zeitgewinn aus diesen Vorschlägen zu erwarten.

1. Neben dem bisherigen Schlüssel aus sechs Token wird ein Zwölfer-Schlüssel mit zwei gespeicherten Positionen je Eintrag geführt. Der neue Index belegt 65.536 × 8 Byte je aktiver exakter Suche. Hinzu kommt bei Bedarf eine validierte Kopie der Token-IDs mit vier Byte pro Position. Eine Million Token ist die Größenordnung der Obergrenze von 1.048.576. Die Muse-Suche berücksichtigt jetzt auch den weiter zurückliegenden Teil des Verlaufs.
2. Treffer werden an den wirklichen Token-IDs über bis zu 32 Positionen überprüft. Medien, Steuer- und Endtoken begrenzen die Textabschnitte. Fehlende oder veraltete Positionen werden verworfen. Ein Hash-Treffer genügt nie. Bei Änderung der zugrunde liegenden Historie, Verschiebung oder Restore werden betroffene Indizes verworfen.
3. Ohne starke Übereinstimmung bleibt es bei höchstens drei exakten Vorschlägen. Ab zwölf übereinstimmenden Token sind vier möglich, ab 16 fünf, ab 24 sechs. Eine erneute bestätigte Fortsetzung ab 16 kann sieben erreichen. Durchsatz und tatsächlicher Ertrag in derselben Trefferklasse bestimmen nach den ersten Proben, wie viele angeboten werden. Bei weniger als drei Bestätigungen eines breiten Vorschlags bleibt die Suche während der nächsten sechs verifizierten kurzen Kopien auf dem kurzen Pfad.
4. Eine Fundstelle wird nur weiterverfolgt, wenn alle angebotenen Token bestätigt wurden und die nächste Suche auch den zusätzlichen Zielzug im passenden Verlauf wiederfindet. Die ganze nächste Kopie muss bereits im früheren Text vorhanden sein. Das kann bei einem Studio-Limit von drei nützlich sein. Bei einem Fehler endet diese Kette. Die reguläre Suche kann eine andere passende Stelle wählen.
5. Die bisherigen getrennten Quellen bleiben erhalten. Auf einen fehlenden exakten Treffer kann das Lexikon mit bis zu drei oder die Phrasensuche mit bis zu zwei Token folgen. Abgelehnte exakte Angebote werden nicht durch schwächere Treffer erzwungen.

## Voraussetzungen und Rückfall

| Familie | Voraussetzungen im vorgesehenen Test | Maximaler exakter Vorschlag |
| --- | --- | ---: |
| Muse | Passendes DFlash-2, Text ohne Projektor, ein Slot, Standard-Seed, gewöhnliche Completion. Greedy oder unterstütztes Sampling. | 7 |
| Flash Next | Erkanntes Paar, reines Auto-MTP, ein Slot, Standard-Seed und unterstütztes Sampling. Bildplatzhalter bleiben harte Grenzen. | 7 |
| Nano | Reines MTP, ein Slot, Text ohne Projektor, Standard-Seed und geeignetes Sampling. Der freigegebene breite MTP-Pfad kann ebenfalls nachschlagen. | 5 |

Die Obergrenze wird mit dem konfigurierten und initialisierten Maximum, dem aktiven Laufzeitlimit, dem Tabelleneintrag für die Slotzahl und dem Restbudget geschnitten. Batch und physischer Batch von Ziel und Hilfsmodell müssen noch die Zusatzzeile aufnehmen können. Für begrenzt rücksetzbare Kontexte zählt zusätzlich das reservierte Fenster. Bei reinem Voll-Restore bleibt es bei höchstens drei. Fehlen die Voraussetzungen, wird kein breiter Vorschlag durchgereicht. Die reguläre modellbasierte MTP-Schätzung mit drei Positionen bleibt unverändert. Bei Muse können exakte Kopien die gerade gewählte DFlash-Tiefe übersteigen, innerhalb aller Obergrenzen.

Bei den [bisherigen Einstellungen](TEST42_DRAFT.md) ist **drei** weiterhin ein realistischer Höchstwert. Die längere Suche und die Überprüfung der Fundstelle arbeiten auch dann. Für einen isolierten Vierertest bei Muse muss der passende Kopf mit mindestens vier Plätzen initialisiert sein. [Die ausdrückliche Synchronisierung](TEST39.md) gilt nur für die dort beschriebenen Startwerte. Live-Änderungen in Studio werden respektiert. `Q4R_COPY42_MAX` kann nur begrenzen und akzeptiert einzelne Ziffern von 1 bis 7. Ungültige Werte deaktivieren die Erweiterung.

Die Vorschläge sind keine zusätzlichen Gewichte oder KV-Einträge. MTP erhält pro Vorschlag eine leere Verteilung und nimmt den regulären Zielzug mit Vergleich. DFlash-2 erhält eine leere Liste von Verteilungen und nutzt seinen bestehenden exakten Vergleich ohne Diffusionsschritt. Nur der bestätigte Präfix und der reguläre Zielzug gehen weiter. Die erste Abweichung beendet das Angebot. Bei festem Seed, Replay oder fehlender Zulassung entfällt der neue Pfad. Protokoll und Rücksetzmechanik der Engine bleiben maßgeblich.

## Wie sich der Nutzen feststellen lässt

- `Q4R_COPY42 active=1` im Abschlussbericht belegt die Freigabe. `cap` ist die höchste tatsächlich verfügbare Obergrenze der Abfrage. `long_hits` zählt verbesserte Fundstellen durch den zweiten Index und `chain_hits` erfolgreich wiedergefundene Fortsetzungen. Beide können gezählt werden, ohne dass anschließend ein Vorschlag angenommen wird.
- `wide` zählt verifizierte exakte Angebote mit mindestens vier Positionen, `wide_draft` und `wide_keep` die angebotenen und übernommenen Token daraus. `reach` und `hit` sind jeweils vier Zähler für Position 4 bis 7. `Q4R_ROUND36 source=lookup` weist die tatsächlich geprüften Breiten aus. `Q4R_CHAT37` trennt Lexikon und Phrasen.
- `Q4R_COPY42=0` deaktiviert nur die Erweiterung. `Q4R_FLASH_CHAT41=0` schaltet bei Flash zusätzlich den Test41-Chatpfad ab. `Q4R_LOOKUP32=0` dient dem Vergleich ohne Wörterbuch. `Q4R_SHADOW32=1` unterdrückt die Übergabe. Ein solcher Suchlauf ist kein Nachweis der späteren Annahme der Positionen 4 bis 7.
- Für kontrollierte Studien die gleiche Folge von Aufgaben mit Wiederholungen und freier Formulierung, mit und ohne Cache sowie mit geänderter früherer Eingabe testen. Flash auch mit Bildern vor und zwischen wiederholten Stellen. Annahme, verifizierte Runden, Suchzeit, gesamte Decode-Zeit und Qualität getrennt ausweisen.

## Prüfstand

[CPU-Grenztests](../verification/test42/copy.cpp) und [Serverintegration](../verification/analysis42/integration42.py) mit UBSan bestanden. 13.026 zufällige Fundstellen wurden gegen den bereits bestätigten Text geprüft. Zusätzlich wurden für die drei Familien sechs Konfigurationen, Grenzen, Replay und Ausschlüsse mit extrahierten Serverausdrücken überprüft. Ein [separater Samplertest](../verification/analysis42/verify42.py) vergleicht die echten Schleifen bei Tiefe 1–7 mit kontrollierten Zielverteilungen. 17.920 Prüfungen umfassen alle möglichen ersten Abweichungen, vollständige Übernahme, Zufallszustand bei MTP und Rücksetzgrenzen. Sieben synthetische Grammatikfälle prüfen den Abbruch. Modell, Grammatik-Backend, reale Speicherzustände und GPU sind dabei simuliert. Der kleine native Windows-HTTP-Test verwendet eine Obergrenze von drei. Reale breite Vorschläge und Geräteleistung bleiben zu prüfen.
