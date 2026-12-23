# Test63 Complete R2 · Bildchat und Kontextablehnung

23.12.2026 · [Status](STATUS.md) · [Roadmap](ROADMAP.md) · [Aggregierte Daten](../verification/analysis63/field63r2.json) · [Lokaler Prüfer](../verification/analysis63/field63r2.py)

**Ergebnis.** Der Schutz hat den Abbruch im MTP-Sampler aus [R1](FIELD63R1.md) beim beobachteten Bildlauf abgefangen. Die Antwort blieb unbrauchbar. Beim folgenden Versuch überschritt bereits die Eingabe das Kontextlimit. Das sind zwei getrennte Fehler. Die [Browserwarnung](FIREFOX63R2.md) bleibt unabhängig davon offen.

Von drei übergebenen Logs ist eines bytegleich mit dem früheren R1-Kurzlauf und reproduziert dessen vollständige MTP-Statistik. Die beiden übrigen Prozesse melden `Q4R_MTP63R2 guard=1 embedded=0 backend=1`. Das identifiziert den aktiven Schutz. Der Protokollmarker ersetzt keine Prüfung des heruntergeladenen Archivs. Die beiden R2-Prozesse zeigen zusammen drei Anfragen. Nach den Anfragen stehen Leerlauf und spätere Zustandsspeicherung im Log, am Ende jeweils ein von Studio als `killed` protokolliertes Prozessende. Kein erneuter Assert im vorliegenden Material.

## Was ankam

Ein Slot mit 262.144 Plätzen, Nano UD-Q4_K_XL, separater Q8_0-Kopf. Top-k 0, Min-p 0,01, Wiederholungsfaktor 1, Präsenz- und Frequenzstrafe 0. Die deaktivierte adaptive Tabelle schaltet MTP nicht ab.

| Anfrage | Prompt | Temperatur | Top-p | Ergebnis |
| --- | ---: | ---: | ---: | --- |
| Kurz, Prozess A | 5.763 | 1 | 1 | 1.391 Ausgabetokens, reguläres Ende |
| Bildchat, Prozess A | 115.132 | 0,7 | 0,95 | MTP pausiert vor dem ersten Vorschlag, Stream nach 281 Tokens abgebrochen |
| Neuer Versuch, Prozess B | 751.174 | 1 | 1 | Kontextfehler vor Prefill und Ausgabe, 0 Tokens |

Im Bildchat sind Top-p und Temperaturskalierung in der geloggten Samplerkette aktiv. Das Profil aus der Abbildung passt zur ersten und dritten Zeile. Für den Langchat mit diesem Profil liegt damit kein gültiger A/B-Vergleich vor.

### Kurzlauf

1.277,72 Tokens/s Prefill und 31,64 Tokens/s Ausgabe. 674 von 2.148 Vorschlägen angenommen (31,38 %). Feste Breite drei, 716 Runden, 1,94 Folgetokens in 61,36 ms je Runde. In R1 waren es 1,48 in 61,47 ms. Die größere Ausbeute erklärt den höheren Durchsatz rechnerisch. Unterschiedliche Antworten und Präfixe erlauben keine Aussage über einen Gewinn durch R2. Der reguläre Stop bewertet keine Inhaltsqualität.

### Bildchat

- 2.048 Positionen aus einem Checkpoint, 113.084 neu. Neun Bildabschnitte mit insgesamt 7.017 Zeilen und Status 0. Rund 107,96 s zwischen Promptmeldung und letztem Checkpoint, etwa 1.047 neue Positionen/s einschließlich Nebenarbeit. Kein kalter 131.072-Test.
- Der letzte Zielbatch hat 521 Zeilen. Unmittelbar nach dem Checkpoint an Position 115.131 meldet der [R2-Schutz](../verification/test63/recovery/recovery.patch) bei Position 115.132 `stage=backend reason=nan count=10 prefix=0 pending_bad=3072 pending_match=1`. Mindestens ein NaN in zehn Backend-Kandidaten vor der ersten Draft-Ziehung. Zehn ist die Anzahl geprüfter Werte. Der übergebene Zustand passt zur Position, alle 3.072 Komponenten wurden als nicht endlich gezählt. Der Zähler unterscheidet NaN und Unendlich nicht.
- Im rekonstruierten Quellstand setzt `src/models/nemochonk.cpp` im Zielgraphen `t_h_nextn` aus dem Hidden State vor der Ausgabeprojektion. In `common/speculative.cpp` gelangen Zielzeilen über `llama_get_embeddings_nextn_ith` und `verify_h` nach `pending_h`. Der Diagnosezähler liest diesen Speicher beim Fehler nach der Draft-Berechnung. Wir müssen den Wert schon vor der Übergabe messen. Der genaue Entstehungsort und die Integrität der Ziel-Logits sind offen. Die Draft-Ziehung kann den bereits beobachteten Fehler nicht erklären.
- Alle 280 protokollierten Folgerunden liefern je ein Zieltoken ohne Vorschlag. 279 Intervalle in 13,674 s entsprechen rund 20,4 Tokens/s. Die Meldung über die Zeichenschleife stammt vom Nutzer. Das Log enthält keine Ausgabezeichen zur unabhängigen Bestätigung. Diese Rate ist kein nutzbares Leistungsergebnis.
- Nach dem Abbruch wurde der Slot mit 115.412 Positionen gespeichert und im Folgeprozess restauriert. Bis zur Klärung diesen Zustand als potenziell fehlerhaft behandeln. Keine pauschale Löschung fremder oder bestehender Caches.

### Kontextablehnung

`server_task::n_tokens()` in `tools/server/server-task.h` zählt die Einträge des neuen tokenisierten Prompts. Der Zweig für aufteilbare Prompts in `tools/server/server-context.cpp` meldet bei Eingabe ≥ Slotkapazität `ERROR_TYPE_EXCEED_CONTEXT_SIZE` und gibt den Slot frei. Hier lag die Eingabe 489.030 über der Kapazität, ohne Ausgabereserve. Das Herabsetzen der Ausgabelänge allein hilft diesem bereits erzeugten Prompt nicht.

Nur 7.941 Positionen stimmen mit dem gespeicherten Präfix überein. Die 115.412 früheren Positionen werden für diesen Vergleich nicht zur neuen Eingabe addiert. Die Annahme eines identischen erneuten Prompts ist damit unhaltbar. Wie Studio den Verlauf, Medien und Werkzeuge zusammengestellt oder vorgekürzt hat, steht nicht im Log. Keine weitere verkürzte Anfrage im selben Prozess erkennbar. Kein Beleg, dass ein bestimmtes Bild, eine Textkodierung oder eine Wiederholung den Sprung verursacht hat.

## Reihenfolge der Fehleranalyse

1. **A0/A1, P0.** Vor dem ersten Ausgabetoken rohe Ziel-Logits und letzte NextN-Zeile auf ungültige Zahlen prüfen. Bitweise Zähler vor und nach Kopie, vor dem Draft, bei jeder Bildgrenze und jedem Prefill-Block. Erste fehlerhafte Position und Schicht eingrenzen. Bei fehlerhafter Zielausgabe kontrollierter Abbruch vor dem Stream, betroffene Zustände von Wiederverwendung und Speicherung ausschließen. Nur bei gesundem Ziel und isoliertem Draft-Defekt weitergenerieren. Gegenproben mit künstlich defektem Ziel und isoliert defektem Draft sowie gesundem Folgeauftrag. Das war in R2 noch offen. [R3](TEST63R3.md) ergänzt die Prüfungen an den Blockgrenzen und den Wiederanlauf. Die Eingrenzung innerhalb der Schichten steht aus.
2. **Gezielter Vergleich.** Die 67 protokollierten Zielgraphen vor dem Checkpoint decken genau 113.084 neue Zeilen ab, kleinster Batch 266. [I1/I4](../research/test63/engine.patch) setzen im Einzelstream höchstens vier Zeilen voraus. Damit haben sie für diese Zielbatches geringe Priorität. Das schließt Einflüsse früherer Zustände oder späterer kleiner Graphen nicht aus. Zuerst frischen Start ohne Resume, identisches Modell und identische Eingabe, gruppierten Prefill gegen Referenz und MTP aus/an isoliert messen. Bildübergänge und den Restblock separat prüfen. [Test62](FIELD62.md) hatte andere Gewichte und eingebettetes MTP.
3. **Eingangsgröße.** Vor der Kontextprüfung nur aggregierte Zahlen zu Nachrichten, gerenderten Texttokens, Medienplätzen, Werkzeuganteilen und Reserve erfassen. Vor und nach der Chatvorlage vergleichen. Herkunft der Differenz bei 7.941 gemeinsamen Positionen eingrenzen. Keine stille Kürzung, kein Abschneiden innerhalb von Bild- oder Werkzeugblöcken, keine Rohdaten im Repository.

Der lokale Prüfer erwartet die beiden R2-Logs in zeitlicher Reihenfolge. Er prüft Zähler, Batchsumme, Abbruch, Profil und Übergang zum nächsten Prozess. Die Rohlogs bleiben privat.
