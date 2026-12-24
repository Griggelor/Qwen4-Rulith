# Test72 · Belegung der Nano-Experten

[Generator](experts72.py) · [Hostprüfung](experts72_test.py) · [Test71-Decode](../test71/decode71.md) · [Test71-Prefill](../test71/experts71.md)

## Auswahl und Auswertung

`Q4R_TEST72=1` und `Q4R_MOE72=1` schalten die Beobachtung gemeinsam ein. Ein explizites Aus bei Test67 bis Test71 oder beim Profil sowie der Kompatibilitätsmodus sperren sie. Die bisherigen Form- und Geräteprüfungen der Rechenwege bleiben zuständig.

**Fast** meldet `Q4R_MOE72` beim ersten Host-Aufruf und danach bei Zweierpotenzen. Im Decode zählen W1 und W2 separat je Breite und getrennt für E67 und den nativen MMVQ-Switch. Im Prefill zählt das gemeinsame Paar bei 512, 1.024, 2.048 und 4.096 Zeilen sowie in einer Sammelklasse für alle anderen Größen. `calls` zählt Einreihungen einschließlich Aufnahme (`capture=1`). Replay, Abschluss und Zeit lassen sich daraus nicht ableiten. Kein zusätzlicher Geräteabruf, keine Events und keine neue Stream-Synchronisation in Fast. Die Abfrage des Aufnahmestatus erfolgt nur bei einer Meldung.

**Check** setzt die vorhandene Test67-Prüfung mit abgeschalteten Graphen voraus. Nur hier liest der Host stichprobenartig Pläne zurück. Die Angaben enthalten keine einzelnen Experten-, Slot- oder Token-IDs. Die Stichproben ersetzen keinen Bitvergleich. Im Decode bleiben der Vergleich gegen den direkten Vorgänger und die native Kontrolle erhalten. Im Prefill prüft Test67 weiter den W2-Ausgang gegen das ursprüngliche Paar und übergibt das Referenzergebnis.

- `rows` zählt Tokenpositionen, `routes` die zehn Zuweisungen je Position. `distinct` zählt verschiedene Experten, `multi` Experten mit mindestens zwei Zuweisungen und `repeated` alle Zuweisungen nach dem ersten Treffer je Experte.
- Im E67-Decode für zwei bis vier Zeilen stammen `h1` bis `h4` aus den echten Planaufträgen. Lange Folgen gleicher Experten können mehrere Aufträge benötigen. `jobs` zählt nichtleere Aufträge, `weight_reuse` die darin zusätzlich mit denselben Gewichten bedienten Zuweisungen. Das ist logische Wiederverwendung. Physische Speichertransfers und Cachetreffer bleiben offen. `groups` zählt gestartete Gruppen, `busy` die laut Plan arbeitenden. Bei `pair=1` schreibt jede Wave zwei benachbarte Zeilen. Der native MMVQ-Switch meldet bei passenden Formen von eins bis sechs Zeilen nur die Einreihung mit `native=1`. Andere Abzweigungen wie Sparse54 und nicht erreichte Formen bleiben unbekannt. Die Planerkapazität bleibt unverändert.
- Im Prefill lesen beide Produkte dieselben gepackten P271-Listen. `long` beginnt nach den beiden Längenwörtern und `short` nach dem letzten langen Eintrag. `tiles` zählt alle Kacheln einer Liste, `full` die mit 64 Zeilen, `live` die belegten Zeilen und `slots` die auf 16 aufgerundete Summe der Einzelbreiten. `j16`, `j32`, `j48`, `j64` zählen die gewählten Breiten. `passes` und `last_groups` beschreiben die maximale Zahl von Schleifendurchläufen und die Gruppen mit Arbeit im letzten Durchlauf. Die Phasen haben keine globale Barriere zwischen diesen Durchläufen. `list_us` misst mit HIP-Ereignissen vom Start bis zum Ende der jeweiligen Liste, einschließlich möglicher Einreihungslücken. Die Zeit des letzten Schleifendurchlaufs allein bleibt unbekannt. Check-Zeiten gehören nicht in einen Leistungsvergleich.

## Gitterversuch und Abnahme

Nur bei zusätzlich gesetztem `Q4R_GRID72=1`, ausgewähltem P271 und genau 2.048 Zeilen steigt die Schrittweite von 48/96 auf 96/192. `wide=1` und `grid` belegen die Einreihung. Bei 32 W1- und sechs W2-Ausgabekacheln je Liste steigt die Gruppenzahl beider Listen zusammen von 4.224 auf 8.448. Jede Gruppe mit Y-Index y bearbeitet weiter sämtliche Einträge y + k × Schritt. Die Nummerierung bleibt vollständig und eindeutig. Speicherbedarf, W1/W2-Verbraucher und Quantisierung ändern sich nicht.

Zuerst in Check ungleich ausgelastete Listen und vollständige Parität untersuchen. Bei begründetem Bedarf ausschließlich das Gitter im selben Build umschalten, identische Eingaben und Präfixtiefen verwenden und mindestens drei alternierende Paare in Fast messen. Entscheidend ist die volle Blockzeit mit Nachführung. Ohne Gerätebeleg bleibt 48/96 der Ausgangswert.

## Lokale Prüfung

`python verification/test72/experts72_test.py` kompiliert den Diagnosecode mit G++ C++17 und UBSan. Als optionales Argument das Verzeichnis `ggml/src/ggml-cuda` des erzeugten Test71-Stands angeben. Dann prüft das Skript auch beide Adapter, ihre Ausgangshashes und die Ablehnung veränderter oder bereits gepatchter Quellen.

14 Profile × 4.080 Größen × zwei Pfade, simulierte HIP-Ereignisse und Transfers, leere und gemischte Listen, gesplittete Treffer, Kontrollbreite sechs und neun ungültige Zustände lokal bestanden. Die CPU-Probe prüft auch den Verzicht auf zusätzliche Synchronisation im simulierten Fast-Pfad und die Freigabe aller sechs Ereignisse je vertiefter Prefill-Stichprobe. Sie belegt weder reale GPU-Ausführung noch Leistung.

Eine Gegenprobe mit 170 gemeldeten, aber nur 122 verschiedenen Zeilen deckte eine Lücke in der Erstfassung auf. Check prüft nun jede Listenposition genau einmal. Eine Meldung über den nativen MMVQ-Weg hat immer `check=0`, da dort kein separater Vergleich läuft. Sie ruft den Prüfwächter nicht auf.
