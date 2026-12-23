# Test63 R4 · Bild 1 gerettet, Abbruch in Bild 3

23.12.2026 · [R3](FIELD63R3.md) · [Korrektur](../verification/test63/r5/stage_r5.py) · [Auswerter](../verification/test63/metrics/vision_r4.py) · [Roadmap](ROADMAP.md)

## Gerät und Ablauf

Radeon 8060S, Nano mit separatem Kopf und Pixtral F16, R4-Host `c3d33f94`. Die Vorwahl für den gruppierten Prefill ist aktiv und `Q4R_NANO_PREFILL62 dispatch=1` bestätigt eine Ausführung. Das belegt keine Beschleunigung. Die CPU-Wiederholung betrifft ausschließlich den Bildprojektor.

Die Anfrage enthält 108.353 Textplätze und 7.017 Medienplätze aus neun Bildern. Das ergibt 115.370 von 262.144 Plätzen. Die angeforderte maximale Ausgabe von 262.000 würde zusammen mit dem Prompt die Kapazität überschreiten. Getrennt davon melden die Eingangsprüfungen `prompt_overflow=0 batch_overflow=0`. Der Server brach beim Prüfen der Bildwerte ab. Es gab noch keine Generierung und keine MTP-Vorschläge.

| Bild | Start | Projektor und Dauer | Befund vor Übergabe ans Ziel |
|---|---:|---|---|
| 1 | 41.545 | ROCm, 1,786 s | Zeile 3 ab Spalte 0 vollständig NaN, 3.072 von 3.072 |
| 1 erneut | 41.545 | CPU, 24,286 s einschließlich 3,154 s Laden | 857 gültige Zeilen, Decode in 0,987 s, Übergabe korrekt |
| 2 | 58.185 | CPU, 20,998 s | 857 gültige Zeilen, Decode in 0,997 s, Übergabe korrekt |
| 3 | 59.438 | CPU, 20,945 s | Zeile 449 ab Spalte 0 vollständig NaN, 3.072 von 3.072 |

Alle Zeilenindizes beginnen bei null. Die dritte Projektion scheitert vor dem Zielaufruf. Bis dahin sind 30 Textblöcke mit 57.724 Zeilen und zwei Bildblöcke mit 1.714 Zeilen geprüft. Die letzte gesunde Position ist 59.437. Nach dem Fehler wurden die Puffer des Slots bereinigt, die Antwort endete mit null Tokens. Ein Absturz des Prozesses oder eine Speicherablehnung ist für diesen Fehler nicht belegt.

Die drei CPU-Projektionen kosteten zusammen 66,229 s einschließlich Laden und erster Nachprüfung. Der erste Wiederholungsversuch war erfolgreich. Dadurch verwendete dieselbe Anfrage bei Bild 3 bereits die CPU mit ausgeschalteter Vision-Flash-Attention. Nur bei Bild 1 liegen Ergebnisse beider Rechenwege vor. Ein reines Abschalten des Offloads oder von Flash Attention ist damit keine ausreichende Lösung.

## Welche Ursachen zum Befund passen

Die alten Tests verwendeten kleine F32-Gewichte oder absichtlich eingetragene NaN. Beide Fälle verfehlen einen Fehler beim Umwandeln großer endlicher Zwischenwerte. Die [R4-Reproduktion](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51390260396) isoliert diesen Unterschied in einer linearen Schicht des Bildencoders. Ein F16-Gewicht führt bei der CPU-Matrixmultiplikation zum Packen der Aktivierungen in F16. Ein F32-Gewicht mit denselben Zahlenwerten bewahrt den Bereich. Der Befund wird mit künstlichen Bildern geprüft, deren auffällige Positionen gezielt gewählt sind. Die privaten Bilder, ihr genaues Raster und die Originalgewichte standen dafür nicht zur Verfügung.

Bei einem rechteckigen Raster mit Bildtrenner und 857 Ausgabezeilen muss die Zeilenlänge inklusive Trenner ein Teiler von 858 sein. Für den Trenner an Index 3 müsste diese Länge zugleich 4 teilen, für Index 449 müsste sie 450 teilen. Mit Patchgröße 14, Zusammenfassung 2 × 2 und maximal 2.371.600 Pixeln wären einige sehr schmale Formate theoretisch möglich. Die Zeilen sind bei einem üblichen Querformat Bildinhalt. Der neue Test hält die Prüfung des separat gefundenen Trennerfehlers deshalb von der Überlaufreproduktion getrennt.

Die erste fehlerhafte Rechenoperation mit den echten Bildern bleibt offen. Der nächste Lauf muss zeigen, ob große endliche Werte am Eingang oder Ausgang der letzten Abwärtsprojektion auftreten und ob alle eingegangenen Bilder gültig bis zur Antwort gelangen. Das private Rohlog bleibt außerhalb des Repositorys.
