# Test40 auf der Radeon 8060S

20. Dezember 2026 · [Tiefenanalyse](TEST41_ARCHITEKTUR.md) · [Test41 und Flash Next](TEST41.md) · [Messregeln](BENCHMARK_PROTOCOL.md)

**Sechs Studio-Sitzungen mit 30 abgeschlossenen Anfragen.** Im kurzen ersten Durchgang liest Flash Next etwa gleich viele Token wie Muse und ist nach 38,0 s fertig. Muse braucht 76,0 bzw. 88,5 s. Das Wörterbuch ist für wiederholten Text nützlich. Der größte Teil des Zeitabstands entsteht bei der Ausgabe.

## Erster Durchgang ohne Präfix im Cache

| Lauf | Neue Eingabe | Prefill s | Token/s | Ausgabe inkl. erstem Token | Decode s | Token/s | Aktiv s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Muse M4 | 8.806 | 21,375 | 411,97 | 1.789 | 67,091 | 26,65 | 88,466 |
| Muse M3 | 8.806 | 22,213 | 396,43 | 1.353 | 53,828 | 25,12 | 76,041 |
| Nano N4 | 7.359 | 22,290 | 330,15 | 1.286 | 39,069 | 32,89 | 61,359 |
| Nano N3 | 7.359 | 21,960 | 335,11 | 1.568 | 44,688 | 35,07 | 66,648 |
| Flash kurz | 8.838 | 7,317 | 1.207,92 | 1.721 | 30,668 | 56,09 | 37,984 |
| Flash lang, mit Bildern | 126.203 | 117,673 | 1.072,49 | 83 | 2,590 | 31,65 | 120,264 |

Die Aufgaben von Muse und Flash kurz sind nach Angaben des Nutzers sehr ähnlich. Die Tokenzahlen unterscheiden sich im Prompt um 32 bzw. 0,36 %. Verschiedene Tokenizer, Vorlagen und Ausgaben verbieten die Gleichsetzung einzelner Token. Die langen Flash-Anfragen sind ein eigener Anwendungsfall. Das erste lange Einlesen ist pro Position rund 11 % langsamer als beim kurzen Lauf.

**Wo die 50,48 s Differenz M4 gegen Flash kurz entstehen.** Der Prefill erklärt 14,06 s. Bei gleicher rechnerischer Ausgabelänge von 1.788 zeitlich gezählten Token erklärt die abweichende Ausgaberate 35,21 s. Die 68 zusätzlichen Token zu Flash-Geschwindigkeit erklären 1,21 s. Für M3 ergeben sich +14,90 s, +29,72 s und −6,56 s, insgesamt 38,06 s. Die Längenbereinigung dient der Einordnung. Sie ist eine Rechnung mit den gemessenen mittleren Raten und keine weitere Messung.

## Komplette Sitzungen

| Lauf | Antworten | Neue Eingabe gesamt | Ausgabe gesamt | Prefill s | Decode s | Decode Token/s | Aktiv s | Start bis Server bereit s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Muse M4 | 3 | 8.838 | 3.019 | 21,832 | 131,637 | 22,91 | 153,47 | 8,02 |
| Muse M3 | 3 | 8.832 | 2.471 | 22,611 | 103,976 | 23,74 | 126,59 | 8,84 |
| Nano N4 | 3 | 7.694 | 2.209 | 23,542 | 68,788 | 32,07 | 92,33 | 22,61 |
| Nano N3 | 3 | 7.376 | 2.536 | 22,263 | 74,840 | 33,85 | 97,10 | 22,85 |
| Flash kurz | 3 | 8.877 | 2.168 | 7,820 | 41,136 | 52,63 | 48,96 | 29,31 |
| Flash lang | 15 | 132.940 | 3.743 | 137,643 | 103,792 | 35,92 | 241,43 | 29,09 |

- Aktivzeit ist die Summe der Serverzeiten für Prefill und Decode. Der direkte Vergleich von Aufgabenstart und -ende weicht je Sitzung um höchstens 0,055 s ab. Ladezeit und Denkpausen des Nutzers stehen außerhalb. Das erste Ausgabetoken entsteht aus den Prompt-Logits. Die Decode-Rate verwendet `(Ausgabe − Antworten) / Decode-Sekunden`.
- Die letzten beiden Anfragen von Muse mussten insgesamt nur 32 bzw. 26 neue Eingabetoken verarbeiten. Bei Nano N4, Anfrage 3, waren von 8.971 gespeicherten Positionen 8.962 gemeinsam, 8.652 tatsächlich nutzbar. Von 327 verarbeiteten Token waren 310 Wiederholungen durch den Rücksprung zum gültigen Zustand. Zeit für Wiederaufnahme und kalter Prefill sind verschiedene Größen.
- Im langen Flash-Verlauf endet der Kontext bei 136.668 Positionen. 12 Bilder belegen zusammen 6.738 Tokenpositionen. Die protokollierten Bildintervalle von zusammen rund 31,5 s liegen innerhalb der Anfragezeit. 48 Hinweise auf Positionssprünge sind Anlass für einen gesonderten Verlaufstest mit Bildern. Sie belegen für sich keinen Bildfehler.
- Muse mit Q4_K und DFlash-2 sowie Nano mit MXFP4-MoE und internem MTP liefen mit F16-KV und 2.048 / 2.048 Batch. Bei Flash Next EXL3 liefen 8.192 / 8.192, Q8_0 für den Hauptcache, F16 für die Hilfsseite und ein geladener Projektor. Ein Slot, AMD Ryzen AI Max+ PRO 395, Radeon 8060S. Unterschiedliche Arbeit pro Token, Cachetypen und Batchgrößen sind mögliche Ursachen für den Abstand.
- M4, M3, N4 und N3 bezeichnen jeweils die angeforderte Obergrenze. Beide Muse- und Nano-Läufe enthalten Modellvorschläge der Breiten 1–3. Es gibt keinen nachgewiesenen Vierer-Vergleich. Muse meldet `PAIR_LAUNCH` für 2.048 Zeilen und Kachel 128. Die separaten Kachel-, Down-, N5- und GDP-Versuche sind damit nicht gemessen.

## Treffer pro Quelle

| Modell | Exakt angenommen / angeboten | Annahme | Exakt / gesamte Ausgabe | Lexikon angenommen / angeboten | Phrasen angenommen / angeboten |
| --- | ---: | ---: | ---: | ---: | ---: |
| Muse | 684 / 735 | 93,1 % | 12,5 % | 29 / 50 | 8 / 12 |
| Nano | 492 / 528 | 93,2 % | 10,4 % | 23 / 42 | 2 / 2 |
| Flash kurz | 230 / 249 | 92,4 % | 10,6 % | aus | aus |
| Flash lang | 211 / 339 | 62,2 % | 5,6 % | aus | aus |

Die erste kurze Flash-Antwort nimmt 226 von 233 exakten Vorschlägen an. Beide Folgeantworten zusammen nehmen 4 von 16 an. Die Suche selbst dauert im kurzen Prozess insgesamt 0,91 ms, im langen 6,08 ms. Die Verifikation beansprucht zusätzlich rund 4,43 bzw. 10,37 s, in denen auch reguläre Ausgabetoken entstehen. Der Nutzen hängt von den dadurch ersetzten MTP-Runden ab. Ein passender An/Aus-Vergleich fehlt.

Bei Muse und Nano kamen durch Lexikon und Phrasen zusammen 37 bzw. 25 akzeptierte Token aus diesen Quellen, rund 0,67 % bzw. 0,53 % der Ausgabe. Auch akzeptierte Token sind keine garantierte Zeitersparnis. In der zusätzlichen TLAR-Beobachtung wurden sämtliche korrekten ersten Muse-Treffer der vier Varianten bereits vom Entwurf getroffen. Bei Nano liegen in Variante 1 von 239 Angeboten 63 beim ersten Token richtig, davon 44 bereits im Entwurf und 19 auf einer Zielposition. Varianten überlappen. Die Beobachtung bleibt passiv.

## Prüfbarkeit

Die 30 Anfragen erfüllen jeweils `Prompt = gecacht + neu`, `Endkontext = Prompt + Ausgabe − 1` und `Ausgabe − 1 = angenommen + Verifikationsrunden`. Keine der Anfragen meldet Trunkierung oder Wiederherstellung. Alle sechs Prozesse wurden nach den abgeschlossenen Antworten von außen beendet. Erfolgreicher Dauerbetrieb, sauberes Herunterfahren und Antwortqualität lassen sich daraus nicht ableiten.

Die [Auswertung](../verification/analysis41/evidence41.py) trennt fehlende Marker von fehlenden Treffern. Die [Fensteranalyse](../verification/analysis41/windows41.py) trennt Zeitbereiche und tatsächliche Breiten. In Test40 fehlen Flash die Detailrunden je Quelle, deshalb werden dort keine MTP-Breiten rekonstruiert. Die Messdaten bleiben privat. Die unveränderten Sitzungen bilden eine Beobachtungsreihe mit verschiedenen Ausgabelängen, ohne gepaarte Kontrolle gegen Test39, AR oder Stock.
