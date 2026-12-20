# Test41 · Flash Next mit vollständigem Chat-Wörterbuch

[Analyse der sechs Test40-Sitzungen](TEST40_RESULTS.md) · [Architektur und Muse](TEST41_ARCHITEKTUR.md) · [Nano und längere Vorschläge](TEST41_VERFAHREN.md)

## Umfang

Auf der Grundlage von [Test40](TEST40.md) bleibt die Engine für Muse und Nano unverändert konfiguriert. Für Flash Next erweitert [der neue Schritt](../research/test41/stage.py) die bereits aktive exakte Suche. Er vergleicht eine zweite frühere Fundstelle und nutzt bei fehlender exakter Fortsetzung das Chat-Lexikon und anschließend die Phrasensuche. Ein Veto des Reglers für eine stärkere Quelle bleibt gültig. Das Zielmodell bestätigt jeden Vorschlag mit dem bisherigen MTP-Verfahren. TLAR beobachtet zusätzliche Kandidaten und hat keinen Einfluss auf die Ausgabe.

Der Verlauf wird pro Anfrage in Tokenreihenfolge geprüft. Bildpositionen, Steuerzeichen, Endtoken und ungültige IDs bleiben als Grenzen erhalten. Die Suche verändert keine Bild- oder KV-Positionen. Neue Anfragen, Kontextverschiebung und spekulative Wiederherstellung verwerfen die zugehörigen Textindizes. Die exakte Suche behält den langen Verlauf. Das Lexikon beginnt mit höchstens den jüngsten 16.384 Positionen. Bei späteren Aufrufen verarbeitet es maximal 128 hinzugekommene Positionen. Ältere übersprungene Positionen bleiben ausgelassen. Auch die Phrasensuche ist für den Einstieg begrenzt. Das vollständige Wörterbuch bezeichnet hier alle Vorschlagsquellen. Die Höchstbreite bleibt drei.

## Studio und Vergleich

Verwende Flash Next mit passendem MTP-Kopf, Auto-MTP bis drei Token, einem Slot, üblichem Sampling und Standard-Seed. Bildprojektor und Bildhistorie werden unterstützt. Die bestehenden Zulassungsregeln für Sampling, Modellpaar und Auto-MTP gelten weiter. Ein gesetzter fester Seed ist für diesen Vergleich ungeeignet.

| Einstellung | Zweck |
| --- | --- |
| Standard | Alle drei Textquellen und zweiter exakter Fundort |
| `Q4R_FLASH_CHAT41=0` | Rückkehr zur vorherigen exakten Suchstrategie mit ergänzender Rundenstatistik |
| `Q4R_FLASH_SUFFIX41=0` | Zweite exakte Fundstelle aus |
| `Q4R_FLASH_LEX41=0` | Lexikon aus |
| `Q4R_FLASH_PHRASE41=0` | Phrasen aus |
| `Q4R_TLAR40=0` | Beobachtungsspur aus |
| `Q4R_SHADOW32=1` | Textvorschläge nur beobachten |
| `Q4R_LOOKUP32=0` | Alle Textvorschläge aus |

Neue Einstellungen jeweils vor Prozessstart setzen. Für einen isolierten Vergleich des Lexikons und der Phrasen beide mit den Einzelschaltern deaktivieren und die zweite Fundstelle sowie TLAR auf beiden Seiten gleich konfigurieren. Mit identischem Ziel, Draft, K/V, Batch, Sampling und Aufgabenfolge mindestens drei wechselnde Durchläufe. Kurzer Text mit geladenem Projektor, Text ohne Projektor, langer Verlauf mit Bildern und eine echte Folgefrage nach weiteren Bildern. Akzeptanz, Ausgabelänge, Zeit, Zeichentreue, Zahlen, Bildbezüge und Werkzeuge getrennt beurteilen.

`Q4R_FLASH_CHAT41` meldet die Freigabe. `Q4R_FLASH_INDEX41` zählt den Indexaufbau und geprüfte Positionen einschließlich Medien und aller Grenzen. `Q4R_TOTAL36` enthält die zweite Fundstelle. `Q4R_ROUND36` trennt MTP, exakte Suche, Lexikon und Phrasen nach tatsächlicher Prüfbreite. `Q4R_CHAT37` und `Q4R_RESULT32` sind Gegenkontrollen. `Q4R_TLAR40 model=flash` bleibt rein diagnostisch.

## Nachweis im Protokoll

`Q4R_FLASH_CHAT41 schema=1 active=1 lex=1 phrase=1 suffix=1` zeigt alle drei Erweiterungen. `projector=1` bezeichnet einen geladenen Projektor. Ein positiver Wert für `media` in `Q4R_FLASH_INDEX41` zählt geprüfte negative Platzhalter. Wiederholte Indexaufbauten zählen Positionen erneut. Die Zahl der Bilder ist gesondert zu erfassen.

Für wirklich genutzte Vorschläge müssen `lex_verified`, `phrase_verified` oder die entsprechenden Runden positiv sein. Nur die jeweiligen `keep`-Zähler messen angenommene Token. `recovered` und `longer` zählen Auswahlentscheidungen vor der Verifikation. Ein positiver Wert allein belegt keinen angenommenen Vorschlag. Das Wörterbuch wirkt bei der Ausgabe. Den kalten Prefill des Zielmodells muss der Server weiterhin durchführen.

Für Entwickler gibt es einen [Logprüfer](../verification/analysis41/evidence41.py) mit `--expect-flash` und eine [CPU-Prüfung der Übergabe an MTP](../verification/analysis41/integration41.py). Die [Anleitung zur Reproduktion](../verification/analysis41/README.md) beschreibt die Grenzen dieser Prüfungen.

[Build](../.github/workflows/test41.yml) · [CPU-Prüfung](../verification/test41/check.py) · [Archivprüfung](../verification/test41/package_audit.py). Der native Build und reale Messungen stehen noch aus.
