# Test45 · Flash Next, Muse und Nano

[**Test45 für Windows x64 und gfx1151 herunterladen**](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50683026769/artifacts/17389108693) [Paket und Prüfsummen](PORTABLE.md) · [Prüfstand](STATUS.md) · [Messplan und Quellen](ROADMAP.md)

## In Studio starten

1. Das GitHub-Artefakt herunterladen. Das darin enthaltene `Qwen4-Rulith_Portable_gfx1151_Test45-Studio.zip` vollständig in einen neuen Ordner entpacken. In Studio den Unterordner `hip` wählen. `.kpack` bleibt direkt daneben. Keine DLLs nachkopieren. Die frühere Installation bleibt unverändert.
2. Modell und zugehörigen Kopf wie unten auswählen. Für den ersten Vergleich einen Slot und reinen Text verwenden. Greedy mit dem Ziel allein vergleichen, dann automatische Tiefe bis drei mit Minimum null oder eins. Beim Leistungsversuch mit Sampling den Standard-Seed beibehalten. Die Engine enthält keine Modellgewichte.
3. `Q4R_TEST45 build=9de1ae4bbdbe1aaf3dbe87601fbc737f3489ff44` identifiziert den Bau. `Q4R_REALTIME45 active=1` bestätigt die Zulassung des Einzelkopfs. Erst `Q4R_ROUTE45` belegt tatsächlich ausgeführte Runden. Im Dualversuch zusätzlich `Q4R_DUAL_CYCLE` prüfen.

| Modell | Wahl und Besonderheit |
| --- | --- |
| Flash Next | Gewohnter MTP-Kopf oder passender [Flash-Next-DFlash2-Kopf](FLASH45.md) mit `draft-dflash2`. Beim neuen Flash-DFlash2-Pfad berechnet der Kopf acht Zeilen. Die Automatik prüft maximal drei Vorschläge pro Runde. [Beide gleichzeitig laden](DUAL45.md) ist eine gesonderte Greedy-Option. |
| Muse Glimmer 1.5 INT4 | Eigener Muse-DFlash2-Kopf. Exakte Kopien und Modellvorschläge haben getrennte Kosten und Grenzen. Die Entfernung einer Kopie hilft bei der Auswertung langer Prompts. |
| Mistral Nano MXFP4 | Internes MTP mit `draft-mtp`. Kein zusätzlicher DFlash2-Kopf. Für den ersten Gerätetest Batch und Microbatch 2.048 verwenden. |

## Bekannte Einschränkung beim Vergleich mit Test43

Bei aktiver Echtzeitsteuerung schaltet `Q4R_COPY43=0` im ausgelieferten Test45-Paket die Wörterbuchsuche ab. Damit lässt sich die frühere gekoppelte Kopiertiefe nicht isoliert messen. Für eine Kontrolle des bisherigen Einzelpfads beide Schalter `Q4R_REALTIME45=0` und `Q4R_COPY43=0` setzen, sofern der frühere Pfad die Anfrage unterstützt. Dabei wechselt auch die Regelung. `Q4R_COPY43_MAX=3` setzt nur eine feste Obergrenze.

Die bisherigen Modellpausen und die ältere Muse-Tiefenwahl greifen in von Test45 gesteuerten Runden nicht. Die [Bestandsaufnahme](REGRESSION45.md) dokumentiert weitere Unterschiede und die geplanten Vergleichstests.

## Steuerung

Die Auswahl ist im Testpaket für passende Textanfragen automatisch aktiv. Sie verwendet einen bereits geladenen Modellkopf, das Wörterbuch oder direkte Zielausgabe. Das Zielmodell prüft jede vorgeschlagene Folge. Die [Entscheidungsregel](POLICY45.md) berücksichtigt die verstrichene Zeit je ausgegebenem Token. Das Ziel ist eine kürzere gesamte Antwortzeit. Ein hoher Anteil angenommener Vorschläge allein reicht dafür nicht.

Einzelanfrage, ein Slot, passende Modelle, kompatibler Sampler und eingeschaltete Adaption sind erforderlich. Bei Sampling mit explizitem Seed, Bild- oder Audioeingaben, nicht unterstützten Auffächerungen oder abweichender Mindesttiefe bleibt die neue Einzelsteuerung inaktiv. Unpassende explizite DFlash2-Kombinationen werden abgewiesen. Das Paket ändert keine Gewichte, Quantisierungen oder Templates.

| Option vor dem Start | Wirkung |
| --- | --- |
| `Q4R_REALTIME45=0` | Vorherige Einzelsteuerung als Vergleich. Im expliziten Dualversuch entfällt die neue Wörterbuchstufe. |
| `Q4R_LOOKUP32=0` | Suche für die neue Steuerung abschalten. |
| `Q4R_SHADOW32=1` | Kandidaten suchen, ohne sie zur Verifikation anzubieten. |
| `Q4R_EXACT_ONLY44=1` | Nur exakte Kopien zulassen. |
| `Q4R_ADVANCED45=0` | [Zähler, Skipgramm und Suffix-Konsens](ADVANCED45.md) abschalten. Lexikon und Phrasen bleiben separat steuerbar. |
| `Q4R_MUSE_CHAT39=0`, `Q4R_NANO_CHAT45=0`, `Q4R_FLASH_CHAT41=0` | Wörterbuch des jeweiligen Modells in der neuen Steuerung abschalten. |
| `Q4R_PREFILL45_BUFFER=1` | [DFlash-Puffer wiederverwenden](PREFILL45.md). Bei Flash zusätzlich `Q4R_DFLASH_FEATURE_BATCH=1`. |
| `Q4R_DMTP_EXPERIMENT=1` | [Dualversuch](DUAL45.md) mit passendem MTP, lokalem Kopf über `Q4R_DMTP_DFLASH_MODEL` und Temperatur null. |

## Zähler und Auswertung

`Q4R_ROUTE45` meldet pro Quelle und angeforderter Breite die Runden, angebotenen und angenommenen Tokens, gezählten Ausgabetokens und Mikrosekunden. Die Nummern 0 bis 8 stehen in Reihenfolge für Ziel allein, MTP, DFlash2, exakte Kopie, Lexikon, Phrase, Skipgramm, Zähler und Suffix-Konsens. `Q4R_SEARCH45` summiert die Suchkosten, zusätzliche Kandidaten und Wiederherstellungen. Die Suchzeit ist bereits in den Runden enthalten.

`Q4R_DISTANCE45` zählt geprüfte exakte Kopien in sechs Gruppen mit Obergrenzen von 512, 2.048, 8.192, 32.768 und 131.072 Tokens sowie einer offenen letzten Gruppe. Diese Messung sagt aus, wo der kopierte Text stand. Ob DFlash2 allein dort dieselbe Ausgabe vorgeschlagen hätte, erfordert einen Kontrolllauf. Die [lokale Auswertung](../verification/analysis45/README.md) liest ausschließlich die numerischen Marker.

## Nachweise und Grenzen

- [CPU-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50683026688) PASS. Die Referenz lädt beide echten Q8_0-Flash-Drafter. Sie bestätigt fünf Schichten, Breite 2.560, 32/8 Köpfe, Selector 16, Fenster 2.048, 248.320 Tokens und Maske 248077. Der Flash-Zielverbund wurde nicht ausgeführt.
- Muse PASS mit künstlichen Gewichten im isolierten Testserver. Greedy-Gleichheit zweier Antworten mit jeweils 32 Tokens gegen das Ziel allein bei Beobachtung und aktiver Auswahl. Der Puffer wurde benutzt. Das normale Produktionsprogramm weist das absichtlich unpassende kleine Paar ab.
- Nano PASS mit künstlichen Gewichten. Die isolierte Steuerung prüfte MTP-Tiefen 1 bis 5. Drei Antworten mit jeweils 24 Tokens stimmten bei ein- und ausgeschalteter Steuerung mit dem direkten Ziel überein, einschließlich geändertem und erneut verwendetem Präfix.
- Host PASS. Die reale Indexsuche bestand elf Abstände bis 200.000 Tokens und die Grenzfälle aller sechs Gruppen. Die Tests für den Dual-Controller, die Einzelsteuerung, den Puffer und das Wörterbuch liefen mit UBSan. Die 36 bisherigen Wörterbuchkombinationen wurden erneut geprüft.
- [Windows-HIP-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50683026769) und [unabhängige Paketprüfung](PORTABLE.md) sind getrennt dokumentiert. [Herkunft der DLLs](PORTABLE45.md) und [Test44-Geräteoptionen](TEST44.md) ergänzen den Prüfstand.
- **NOT_RUN** für die echten Zielmodelle, gemeinsame Flash-Inferenz mit zwei Köpfen, vollständige Sampling-Parität, Radeon-Ausführung, Studio, Speicherspitzen und Beschleunigung. Die CPU-Tests entscheiden den historischen Nano-Absturz bei Batch 8.192 nicht.
