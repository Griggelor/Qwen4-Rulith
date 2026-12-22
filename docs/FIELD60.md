# Test60 auf der Radeon 8060S · Vier Studio-Starts

**22.12.2026** · [Baustand 50b2b7c](https://github.com/Griggelor/Qwen4-Rulith/tree/50b2b7cdaf1ca51e83328af2f5f8dbbb7cb31d1e) · [Nano, Tool Calls und Referenzprojekte](TOOLS61.md) · [Test61-Plan](ROADMAP.md) · [Lokale Nachrechnung](../verification/analysis61/README.md)

**Nano hat im langen Verlauf eine Schleife im Thinking produziert.** Die Sicherung hat sie begrenzt. Der neue Regler für die MTP-Breite war bei beiden Starts ausgeschaltet. Unabhängig davon lässt sich im Windows-CPU-Test zeigen, dass der Server unvollständige Tool Calls behalten kann. Für den gemeldeten Fehlschlag beim Speichern fehlt die Verbindung zwischen Serveranfrage, Werkzeugausführung und dem später gelesenen Zustand.

## Was die vier Protokolle enthalten

Alle Starts melden denselben Test60-Bau, einen Slot und die Radeon 8060S. 26 Anfragen mit Zeitmessung und übereinstimmenden Endzählern ergeben 15.187 Ausgabetokens. 25 endeten mit `stop=1`, eine mit `stop=3`. Ein zusätzlicher Auftrag wurde vor der ersten Ausgabe abgebrochen. Kein gezähltes Restore oder terminales Replay. `stream_through` entspricht jeweils `gen`. Diese Zähler belegen weder eine vollständige Übertragung an den Client noch einen erfolgreichen Werkzeugaufruf.

| Modell und Abschnitt | Batch / Microbatch | Antworten | Ausgabe | Decode | Gewichtet |
| --- | ---: | ---: | ---: | ---: | ---: |
| Flash Next, Text, Paar | 2.048 / 2.048 | 4 | 1.044 | 27,041 s | 38,46 t/s |
| Flash Next, Bildhistorie, MTP | 2.048 / 2.048 | 10 | 2.577 | 88,931 s | 28,87 t/s |
| Nano, erster Start | 1.024 / 1.024 | 2 | 2.258 | 70,413 s | 32,04 t/s |
| Nano, zweiter Start, reguläre Enden | 2.048 / 2.048 | 8 | 6.341 | 198,454 s | 31,91 t/s |
| Nano, begrenzte Wiederholung | 2.048 / 2.048 | 1 | 2.675 | 58,535 s | 45,68 t/s |
| Muse Glimmer 1.5, DFlash2 und Kopien | 2.048 / 2.048 | 1 | 292 | 20,206 s | 14,40 t/s |

Gewichtung wie in [Test59](FIELD59.md) mit `1000 × Σ(gen − 1) / Σ gen_ms`. Erstes Token im Prefill. Zeit bis zur tatsächlichen Aufgabenerfüllung, Clientpausen, MCP und Leistung an der Steckdose sind nicht gemessen. Ungleiche Antworten und Stichprobengrößen erlauben keinen kausalen Versionsvergleich.

## Nano · Was wann passiert ist

1. Beide Starts meldeten `nemochonk`, MXFP4 MoE, Projektor und eingebetteten MTP-Kopf. Beim ersten kurzen Prefill mit jeweils 7.547 Positionen brauchte 1.024 insgesamt 7,558 s (998,60 t/s), 2.048 brauchte 6,086 s (1.240,04 t/s). Der Unterschied beträgt rund 24 % beim Durchsatz. Batch und Microbatch änderten sich gemeinsam. Identischer Inhalt und numerische Gleichheit sind offen. Der abgebrochene dritte Auftrag des ersten Starts hatte null Ausgabetokens, die Ursache ist unbekannt.
2. Beim zweiten Start wurden im großen Auftrag 2.048 Positionen übernommen und 132.025 frisch verarbeitet. 211,230 s oder 625,03 t/s, darin neun Bilder mit 8,948 s Kodierung und 14,874 s Bild-Decode. Die Antwort mit 334 Tokens endete regulär. [Test59](FIELD59.md) verarbeitete 134.073 frische Positionen mit neun Bildern in 210,593 s. Die Gesamtzeiten liegen eng beieinander, die Cachelagen unterscheiden sich.
3. **Erst der Folgeauftrag** übernahm 134.406 Positionen, verarbeitete weitere 130 und geriet in die Schleife. Bei Ausgabetoken 1.855 erkannte `Q4R_REPEAT58` drei Wiederholungen mit Periode 409 im Thinking und pausierte die Kopiensuche. Bei Token 2.675, rund 16,96 s später, beendete `action=limit` nach fünf Wiederholungen den Auftrag. `source=1` und später `source=0` beschreiben nur das jeweilige Ereignistoken aus angenommenem Entwurf bzw. Zielpfad. Die Pause schaltet MTP nicht ab. Es gibt keinen Beleg für fünf ausgeführte MCP-Aufrufe.
4. Der nächste Auftrag übernahm 134.536 Positionen, genau den Stand vor der Ausgabe der Schleife, und fügte 163 hinzu. Die sechs weiteren Antworten endeten regulär, zuletzt bei 146.176 Positionen. Das passt zu einer verworfenen Antwort. Eine bestimmte Bedienhandlung oder Zuordnung zum Schreibfehler lässt sich daraus nicht ableiten.

### Warum die gemessene Leistung täuscht

| Abschnitt | Annahmen / Vorschläge | Annahme | Treffer an Position 3 / Runden |
| --- | ---: | ---: | ---: |
| 1.024, regulär | 1.105 / 3.453 | 32,0 % | 104 / 1.151 |
| 2.048, regulär | 3.384 / 8.847 | 38,3 % | 504 / 2.949 |
| 2.048, Schleife | 1.854 / 2.460 | 75,4 % | 459 / 820 |

Mit der Schleife steigt der gewichtete Decode des zweiten Starts von 31,91 auf 35,05 t/s. Wiederholungen sind für den Drafter leicht vorherzusagen. Ein Regler darf daraus keinen Vorteil für brauchbare Antworten ableiten. Die [Test59-Agentenserie](AGENT59.md) erreichte 33,97 t/s bei anderem Verlauf und einem Bild. Die neun damaligen Ablehnungen wegen der Rollenfolge sind hier nicht als `Q4R_TEST60 action=reject` zu sehen. Der damalige Fehler ist damit nicht erledigt.

In allen 4.920 erfassten Verifikationsrunden meldet `Q4R_ROUND36` MTP mit Breite drei. Kein eigener Wörterbuchpfad ist darin erkennbar. Beide Starts melden `Q4R_NANO60 active=0 projector=1 fixed=0`, keinen Auswahlblock, `Q4R_NANO36 learn=0` und `Q4R_FAMILY33 matched=0 embedded=1`. Die älteren Profile 53 und 54 waren inaktiv. `reason=family_or_head` gilt für den älteren Regler. Die separate Test60-Bedingung in `q4r_configure_profile` verlangt weder `matched=1` noch einen fehlenden Projektor. Auch `Q4R_PROFILE adapt=0` beschreibt ein anderes Feld. Der neue Pfad protokolliert seinen Ablehnungsgrund bislang nicht.

[Isolierte Zulassung](../verification/analysis60/admission.py) änderte die Familienerkennung und die Platzierungsbedingung im CPU-Test. Das frühere PASS bleibt auf diesen Test beschränkt. Für Test61 zuerst jedes Veto und die tatsächlich benutzte Breite erfassen. Keine pauschale Lockerung der Schutzbedingungen.

## Flash Next · Text und Bildhistorie getrennt

| Messung | Test59 | Test60 |
| --- | ---: | ---: |
| Erster Text-Prefill, 8.920 Positionen | 7,821 s | 7,984 s |
| Kalter Bild-Prefill, 126.247 Positionen | 128,389 s | 128,526 s |
| Durchsatz des großen Prefills | 983,32 t/s | 982,27 t/s |
| Text-Decode | 31,22 t/s (2) | 38,46 t/s (4) |
| Erste zwei Textantworten | 31,22 t/s | 37,01 t/s |
| Bildhistorie | 32,27 t/s (11) | 28,87 t/s (10) |
| Gesamter Decode | 32,08 t/s (13) | 31,10 t/s (14) |

Die große Eingabe brauchte 0,137 s mehr. Neun Bilder beanspruchten 2,932 s Kodierung und 18,877 s Bild-Decode. Vier spätere Bildeingaben mit 544, 544, 770 und 155 frischen Positionen benötigten rund 3,08, 3,12, 4,29 und 1,17 s. Alle neun Folgeaufträge übernahmen den vorigen Kontextstand vollständig. Der Durchsatz mit Bildhistorie liegt rund 10,6 % unter Test59. Die letzte Antwort allein beanspruchte 34,0 der 88,9 Decode-Sekunden. Antwortmix und Einfluss der Breitenwahl müssen getrennt werden.

Beide GPU-Budgetprüfungen für das Paar bestanden. Nach dem Laden meldete der Prozess 31.348 MiB nutzbar bei 11.365 MiB angefordert und `host_input_mib=0`. Alle zehn Bildaufträge meldeten `parked=1` und `Q4R_VISION60 active=1`. DFlash2 machte dort keine Vorschläge. Eine mögliche Speicherwirkung des geladenen Paars bleibt separat zu messen.

| Nur vier Textantworten · Quelle | Zyklen | Davon Proben | Ausgaben | Zeit | Ausgaben/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Zielmodell | 7 | 7 | 7 | 0,308 s | 22,74 |
| MTP | 597 | 11 | 976 | 24,198 s | 40,33 |
| DFlash2 | 18 | 18 | 29 | 1,687 s | 17,20 |
| Wörterbuch | 16 | 0 | 28 | 0,836 s | 33,49 |

Die 1.040 Ausgaben entsprechen genau den 1.044 Tokens abzüglich vier erster Tokens. `catchup_us` ist bereits enthalten. Alle DFlash2-Zyklen waren Proben, rund 6,2 % der Text-Decode-Zeit für 2,8 % der Tokens. Die Stichproben sind selektiv und enthalten Anlaufkosten. Der nächste Vergleich prüft Einzel-MTP, das geladene Paar mit Test60-Regler und dasselbe Paar mit altem Regler. Bei Bildhistorie isoliert `Q4R_FLASH_VISION60=0` die neue Breitenwahl.

## Muse · Ein kurzer Lauf

8.884 frische Positionen in 19,038 s (466,65 t/s), gegenüber 18,606 s in Test59. Das große `Q4R_MUSE57`-Fenster meldet 17,846 s im Abruf. Bei `fenced=0` können darin vorangegangene GPU-Arbeiten stecken. Eine reine Transferzeit ist nicht bestimmt.

72 von 303 Vorschlägen wurden angenommen (23,8 %). 168 Modellrunden mit 71 von 300 Treffern, eine Kopierrunde mit einem von drei Treffern und 50 direkte Runden ergeben zusammen 291 Tokens nach dem ersten. 13 Pausen, 50 übersprungene Versuche. Eine einzige Kopierchance reichte bis Tiefe 15. Daraus folgen weder acht unabhängige Chancen noch der Nutzen einer breiteren Prüfung. Die 14,40 t/s sind auffällig gegenüber 23,93 t/s in den zwei Test59-Antworten. Ein längerer, tatsächlich als Muse ausgewiesener Agentenlauf sowie ein gesonderter synchronisierter Test fehlen.
