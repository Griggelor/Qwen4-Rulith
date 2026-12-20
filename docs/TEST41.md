# Test41 · Flash Next mit vollständigem Chat-Wörterbuch

[Analyse der sechs Test40-Sitzungen](TEST40_RESULTS.md) · [Architektur und Muse](TEST41_ARCHITEKTUR.md) · [Nano und längere Vorschläge](TEST41_VERFAHREN.md)

[**Windows-ZIP für gfx1151**](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50633160230/artifacts/17370666349) · [Windows-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50633160230) · [Build-Commit](https://github.com/Griggelor/Qwen4-Rulith/commit/093efc196d55d38b3aee491c78c05cc14fd66b0f)

## In Studio starten

1. Beide ZIP-Ebenen in einen neuen Ordner entpacken. `hip` und `.kpack` müssen Geschwister bleiben.
2. In Unsloth Studio `hip` als eigene Engine wählen und den Server neu starten. Die vorhandenen Modelle und Treiber beibehalten. Das Paket enthält eine HIP-Engine ohne separaten DeepSeek-Starter.
3. Für Muse und Nano gelten die [Test40-Einstellungen](TEST40_STUDIO.md). Für Flash Next die Schritte unten verwenden. [Test40](TEST40.md) bleibt als Rückweg verfügbar.

## Download prüfen

| Datei | Byte | SHA-256 |
| --- | ---: | --- |
| GitHub-Artefakt `Test41-Studio-gfx1151.zip` | 150.574.659 | `401c36eb93ea763b15c6aa52a259c82bcd9dde7529a91706f4f9666385ba79fa` |
| Darin `Qwen4-Rulith_Portable_gfx1151_Test41-Studio.zip` | 150.574.451 | `30c06050b2c2e8539652907ab0863689a55477a82df4a641cca160a77a19e1f1` |

Das experimentelle Paket ist ein zeitlich befristetes GitHub-Artefakt. Laut GitHub läuft es am 19.01.2027 ab. Für den Download ist ggf. eine GitHub-Anmeldung erforderlich.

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

Für den Vergleich des ganzen Wörterbuchs mit der bisherigen exakten Suche `Q4R_TLAR40=0` in beiden Durchgängen setzen. So wird die zusätzliche Beobachtungsarbeit ausgeklammert. Im Standardlauf ohne Schalter ist diese Beobachtung zugelassen.

Neue Einstellungen jeweils vor Prozessstart setzen. Für einen isolierten Vergleich des Lexikons und der Phrasen beide mit den Einzelschaltern deaktivieren und die zweite Fundstelle sowie TLAR auf beiden Seiten gleich konfigurieren. Mit identischem Ziel, Draft, K/V, Batch, Sampling und Aufgabenfolge mindestens drei wechselnde Durchläufe. Kurzer Text mit geladenem Projektor, Text ohne Projektor, langer Verlauf mit Bildern und eine echte Folgefrage nach weiteren Bildern. Akzeptanz, Ausgabelänge, Zeit, Zeichentreue, Zahlen, Bildbezüge und Werkzeuge getrennt beurteilen.

`Q4R_FLASH_CHAT41` meldet die Freigabe. `Q4R_FLASH_INDEX41` zählt den Indexaufbau und geprüfte Positionen einschließlich Medien und aller Grenzen. `Q4R_TOTAL36` enthält die zweite Fundstelle. `Q4R_ROUND36` trennt MTP, exakte Suche, Lexikon und Phrasen nach tatsächlicher Prüfbreite. `Q4R_CHAT37` und `Q4R_RESULT32` sind Gegenkontrollen. `Q4R_TLAR40 model=flash` bleibt rein diagnostisch.

## Nachweis im Protokoll

`Q4R_FLASH_CHAT41 schema=1 active=1 lex=1 phrase=1 suffix=1` zeigt alle drei Erweiterungen. `projector=1` bezeichnet einen geladenen Projektor. Ein positiver Wert für `media` in `Q4R_FLASH_INDEX41` zählt geprüfte negative Platzhalter. Wiederholte Indexaufbauten zählen Positionen erneut. Die Zahl der Bilder ist gesondert zu erfassen.

Für wirklich genutzte Vorschläge müssen `lex_verified`, `phrase_verified` oder die entsprechenden Runden positiv sein. Nur die jeweiligen `keep`-Zähler messen angenommene Token. `recovered` und `longer` zählen Auswahlentscheidungen vor der Verifikation. Ein positiver Wert allein belegt keinen angenommenen Vorschlag. Das Wörterbuch wirkt bei der Ausgabe. Den kalten Prefill des Zielmodells muss der Server weiterhin durchführen.

Für Entwickler gibt es einen [Logprüfer](../verification/analysis41/evidence41.py) mit `--expect-flash` und eine [CPU-Prüfung der Übergabe an MTP](../verification/analysis41/integration41.py). Die [Anleitung zur Reproduktion](../verification/analysis41/README.md) beschreibt die Grenzen dieser Prüfungen.

[Build](../.github/workflows/test41.yml) · [CPU-Prüfung](../verification/test41/check.py) · [Archivprüfung](../verification/test41/package_audit.py). Der native Windows-Build, die synthetischen CPU-Tests und die unabhängige [Prüfung des Downloads](../verification/analysis41/portable.py) sind bestanden. Die Prüfung umfasst 329 Dateien einschließlich Manifest, 419.235.849 Byte entpackt, 51 Lizenz- und Herkunftsdateien sowie 23 Windows-x64-Programme und Bibliotheken. Die 84 erfassten Quelldateien stimmen mit dem unabhängig erzeugten Stand überein. Alle 83 Einträge der Vorstufe entsprechen denen im früheren Test40-Download. In deren neu erzeugtem Quellnachweis wechselt ausschließlich das Feld `project_commit` auf den Test41-Build. Beide Kernelpakete und die bisherigen Lizenztexte sind bytegleich. Besondere Flash-Marker sind in der Server-DLL nachgewiesen. Die Tests bestätigen Paketinhalt und Hostfunktionen. Test41 mit echten Gewichten auf der Radeon 8060S, Bildqualität und Geschwindigkeitsvergleich stehen aus.
