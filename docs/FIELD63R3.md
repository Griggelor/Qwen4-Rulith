# Test63 R3 · Abbruch im ersten Bildblock

23.12.2026 · [Messwerte](../verification/analysis63/field63r3.json) · [Lokaler Prüfer](../verification/analysis63/field63r3.py) · [R3-Aufbau](TEST63R3.md) · [Roadmap](ROADMAP.md)

**Erste festgestellte Abweichung.** R3 meldet `Q4R_TARGET63R3 invalid projector row=3 pos=41548`. Die vierte Zeile im ersten Bildblock enthält mindestens einen nicht endlichen Wert. Die Meldung trennt NaN und Unendlich an dieser Stelle noch nicht. Die Zahl 3 bezeichnet eine Zeile innerhalb des ersten Bildes. Welche Operation den Wert erzeugt hat, ist offen.

## Eingabe und Betriebsart

Zwei unterschiedliche Serverprozesse auf Radeon 8060S mit R3-Host `1c9968a1`, Nano UD-Q4_K_XL, separatem Q8_0-Kopf, einem Slot und Batch/UBatch 2.048. Beide melden `split=1 automatic=1 explicit=0 grouped_requested=0`. Der Fehler tritt bei ausgeschalteter PP62-Vorwahl auf. Beide Langläufe melden Temperatur 1, Top-p 1, Top-k 0, Min-p 0,01, Wiederholungsfaktor 1 und Präsenzstrafe 1. In der fehlerhaften Anfrage wurde kein Token gezogen. Mehrfach vorliegende identische Protokolle zählen nur einmal.

| Am Server beobachtet | Mit Pixtral | Ohne Projektor |
| --- | ---: | ---: |
| Letzte Vorlagenmeldung vor der langen Anfrage, Nachrichten / Tools | 265 / 10 | 256 / 9 |
| Textplätze | 108.353 | 108.132 |
| Bildplätze | 7.017 aus 9 Bildern | 0 |
| Prompt gesamt | 115.370 | 108.132 |
| Kapazität | 262.144 | 262.144 |
| Übernommene Startpositionen | 2.048 | 0 |
| Ergebnis | Fehler vor Ausgabe | 5 regulär beendete Antworten |

Das ist derselbe Chat laut Nutzer mit unterschiedlichen gerenderten Eingaben. Neben den Bildern unterscheiden sich die Textmengen um 221 Einträge, die Werkzeuglisten und die Anfangszustände. Die UI-Schätzung von rund 519k ist keine Messung des finalen Serverprompts. Das Protokoll enthält vor der Bildanfrage mehrere Vorlagenaufrufe mit wechselnden Nachrichtenzahlen. Es belegt keine genaue Kürzungsstrategie von Studio. `prompt_overflow=0` und `batch_overflow=0` gelten in beiden Anfragen. Das Ausgabelimit von 262.000 zusammen mit dem Prompt übersteigt rechnerisch die Kapazität. Die Engine begann den Prefill und wies diese Anfragen nicht wegen der Reserve ab.

## Bildlauf

1. Im selben Prozess lief vorher eine Textanfrage mit geladenem Projektor, 6.001 Eingabe- und 2.734 Ausgabetokens bei 33,02 Tokens/s Ausgabe. Der lange Bildauftrag begann mit einem wiederhergestellten Checkpoint von 2.048 Positionen.
2. 19 Blöcke zu 2.048 und ein Block zu 585 ergeben 39.497 neue Textzeilen. Bis einschließlich Position 41.544 sind alle geprüften NextN-Werte endlich. Alle 20 Übergaben der letzten Zeile an MTP stimmen in Position und Bytes überein.
3. Der erste Bildblock beginnt bei 41.545 und umfasst 857 Zeilen. Das Kodieren meldet nach 1.817,532 ms Status 0. Der Server startet den Zielgraphen. Erst danach liest der [R3-Callback](../verification/test63/r3/protect.py) den Bildpuffer. Zeile 3 fällt vor der Prüfung des Bild-Hidden-States und vor der Übergabe an MTP durch. Der Fehler wird als `failed to process mtmd chunk` an Studio weitergereicht. Die übrigen acht Bilder wurden in diesem Auftrag nicht mehr verarbeitet.
4. Null Ausgabetokens, null Vorschläge und null Verifikationen. R3 meldet `buffers_cleared=1`, der Slot kehrt in den Leerlauf zurück und der spätere Speicherversuch wird abgewiesen. Das spätere Prozessende ist im Studio-Log als `killed` markiert. Es gab keinen unmittelbar beim Bild beobachteten Prozessabsturz.

Das letzte frühere Speichersample meldet 41.430 MiB frei laut HIP. Es gibt keine protokollierte fehlgeschlagene Speicherzuweisung. Ein kurzzeitiger Engpass ist damit nicht ausgeschlossen. Beim Aufwärmen meldet CLIP einen auf ROCm0 nicht unterstützten IM2COL-Operator und aktivierte Flash Attention. Dieselbe Warnung stand schon in R2. Weder diese Warnung noch die allgemeine Studio-Meldung belegt die Ursache. Der [R2-Fehler](FIELD63R2.md) wäre mit einem früher beschädigten Bildpuffer vereinbar. R2 hat das an dieser Stelle nicht gemessen.

## Textlauf

| Prompt | Frisch | Ausgabe | Generation in Tokens/s |
| ---: | ---: | ---: | ---: |
| 108.132 | 108.132 | 149 | 30,81 |
| 108.455 | 175 | 542 | 33,70 |
| 109.087 | 91 | 563 | 33,76 |
| 110.733 | 1.084 | 465 | 35,61 |
| 112.058 | 861 | 1.352 | 32,46 |

Der erste Prefill benötigte 149,174 s, also 724,87 Tokens/s. Alle 53 Textblöcke bis 108.131 bestanden die Prüfungen, darunter 40.960 bis 43.007. Vier Folgeanfragen nutzten jeweils den vollständigen vorhandenen Zustand. Am Ende waren 113.409 Positionen belegt. Ein R3-Snapshot wurde gespeichert.

3.071 erzeugte Tokens, 1.714 von 3.981 Vorschlägen angenommen (43,05 %). Die 1.327 MTP-Runden hatten Breite drei und dauerten im Mittel 67,95 ms. Die zeitgewichtete Generationsrate beträgt 33,27 Tokens/s nach Serverkonvention, je Anfrage ohne das erste Token im Zähler. Die 25 reinen Zielrunden sind kein vollständiger Vergleich ohne MTP. Weder ein Qualitätsurteil noch eine Messung bei 131.072 frischen Positionen oder ein gepaarter Gufo-Vergleich lässt sich ableiten.

## Nächster Vergleich

- Direkt nach `mtmd_batch_encode` die Zeilen von `mtmd_batch_get_output_embd` vor dem Aufruf von `mtmd_helper_decode_image_chunk` prüfen. Breite und Länge validieren, erste betroffene Zeile, Spalte und NaN-/Inf-Zähler erfassen. Bei defekten Werten die Übergabe an das Ziel verhindern. Den bisherigen Callback als zweite Kontrolle beibehalten. Auch den separaten Pfad über `add_prompt_mixed` absichern. Der beobachtete Fehler kam über `process_mtmd_chunk`.
- Dasselbe Bild bei gleicher Vorverarbeitung, Projektordatei und Eingabeform einmal mit ROCm und einmal mit CPU-Projektor prüfen. Die bestehende Option `--no-mmproj-offload` behält den Projektor und verlagert seine Berechnung auf die CPU. Die Textengine bleibt auf HIP. Der vorliegende Textlauf mit `projector=0` kann diesen Vergleich nicht ersetzen. Eine passende Studio-Option ist nicht nachgewiesen.
- Bei ungültigem Encoder-Ausgang den ersten fehlerhaften Vision-Schritt isolieren. Bei zunächst gesundem Ausgang Puffergrenzen, Lebensdauer, Kopie und Synchronisation bis zum Callback prüfen. Bei durchgehend endlichen Werten Bildinhalt, Positionsfolge und Zielausgabe gegen Referenz prüfen. Defekte Zeilen weder still ersetzen noch Bilder überspringen.

Der lokale Prüfer erwartet zuerst das Bildlog und danach das Textlog. Er gibt ausschließlich ausgewählte Zähler aus. Die Rohdaten bleiben privat.
