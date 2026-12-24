# Test69 · Feldlauf auf der Radeon 8060S

24.12.2026 · [Gesamtroadmap](ROADMAP.md) · [49 Aufgaben](COVERAGE69.md) · [Test69 und Buildnachweis](TEST69.md) · [Vergleichslauf Test65](FIELD65.md)

**Der lange Prefill gewinnt 1,53 s. Die 48 vollen Textblöcke tragen zusammen nur 0,08 s dazu bei.** Im langen Verlauf wird jede Prüfung deutlich schneller, liefert aber weniger Tokens. Bei der kurzen Antwort steuert das Wörterbuch dagegen fast jeden dritten Folgeschritt bei. Der größte Zuwachs der Ausgaberate liegt im kurzen Chat.

## Umfang und Aussagekraft

- **PASS für den beobachteten Ablauf.** Windows, gfx1151, Test69-Server `0654fa3f`, Fast, Nano UD-Q4_K_XL, separater Q8_0-MTP-Kopf, probabilistischer Modus, ein Slot mit 262.144 Plätzen, Batch und Microbatch je 2.048. Acht Antworten, zuletzt 127.315 Kontextpositionen. Keine gemeldete Kürzung, Rücksicherung, Wiederholung des Prompts oder Unterbrechung. Sechs Antworten mit sieben vom Server geprüften und freigegebenen Werkzeugaufrufen, zwei Textantworten. Die tatsächliche Ausführung der Werkzeuge lässt sich daraus nicht beurteilen.
- **OBSERVED für die Messung.** Ein zusammenhängender Fast-Lauf. Test65 war der frühere reale Vergleich mit gleicher Blockgeometrie des großen Prompts. Die generierten Antworten, Folgerunden und Breiten unterscheiden sich. Kein kontrolliertes Test68/Test69-Paar, kein Beweis eines einzelnen Kernelgewinns, keine Aussage über statistische Signifikanz.
- **NOT_RUN für numerischen Gerätevergleich und kontrollierte Geschwindigkeitsabnahme.** Inhaltliche Qualität, Bildreihenfolge und Antworttreue sind durch Zähler allein nicht belegt. Keine neue Freigabe. Die [synthetischen Tests](TEST69.md) behalten ihren bisherigen Geltungsbereich.

| Messung | Test65 | Test69 | Änderung der Rate |
|---|---:|---:|---:|
| 6.001 neue Textpositionen, Prefill | 1.268,29/s | 1.285,20/s | +1,33 % |
| Kurze Antwort, Ausgabe | 31,83/s | 37,62/s | +18,2 % |
| 113.322 neue Positionen mit neun Bildern, Prefill | 969,32/s | 982,20/s | +1,33 % |
| Ausgabe ab dem großen Prompt, alle langen Antworten | 30,61/s | 31,01/s | +1,29 % |
| Ausgabe gesamt, unterschiedlicher Mix | 31,22/s | 31,96/s | +2,37 % |

Ausgaberate = Summe der Folgeschritte geteilt durch die gesamte ausgewiesene Generierungszeit. Je Antwort zählt der erste Token bereits zum Prefill. Test69 hat 3.697 Ausgabetokens, davon 3.689 Folgeschritte in 115,409 s. Test65 hatte sechs Antworten. Allein im kurzen Chat änderte sich die Länge von 1.733 auf 630 Ausgabetokens. Der Vergleich dort ist besonders empfindlich gegenüber dem Inhalt.

### Verlauf innerhalb von Test69

| Antwort im Lauf | Neue Positionen | Prefill in s | Ausgabe inkl. erstem Token | Tokens/s ab dem zweiten | Wörterbuch direkt und gemischt |
|---|---:|---:|---:|---:|---:|
| Kurzer Text | 6.001 | 4,669 | 630 | 37,62 | 188 |
| Neun Bilder | 113.322 | 115,376 | 78 | 32,27 | 15 |
| Fortsetzung | 203 | 0,439 | 547 | 31,26 | 45 |
| Fortsetzung | 6.393 | 6,576 | 511 | 32,03 | 52 |
| Fortsetzung | 1.048 | 1,276 | 463 | 32,24 | 51 |
| Fortsetzung | 741 | 0,968 | 302 | 30,84 | 24 |
| Fortsetzung | 212 | 0,432 | 262 | 31,15 | 36 |
| Zusätzliches Bild | 288 | 1,159 | 904 | 29,66 | 31 |

Die letzte Antwort ist mit 29,66/s die langsamste. Ihre Prüfungen dauern nur 57,23 ms, bringen jedoch im Schnitt lediglich 1,697 Schritte. In 360 von 532 Runden gab es genau einen MTP-Vorschlag. Auch hier erklärt der geringe Ertrag einen Teil der niedrigen Rate. Die Bildaufbereitung liegt im Prefill.

## Prefill · Wo die 1,53 Sekunden bleiben

Beide großen Anfragen haben dieselben protokollierten Größen, 2.048 wiederverwendete Positionen, 106.305 frische Text- und 7.017 Bildpositionen. Sämtliche 58 Textblöcke und neun Bildintervalle stimmen in Startposition und Länge überein. Die Bytegleichheit der Inhalte ist damit offen. Das zehnte Bild kam später. Die Summen enthalten weder dieses Bild noch die Folgeanfragen.

| Zeit in Sekunden | Test65 | Test69 | Differenz Test69 minus Test65 |
|---|---:|---:|---:|
| 48 volle Blöcke mit je 2.048 Zeilen | 85,154411 | 85,073911 | −0,080500 |
| 10 Restblöcke mit zusammen 8.001 Zeilen | 9,204243 | 8,476096 | −0,728147 |
| Bildaufbereitung, gesamte Batchfenster | 13,848059 | 13,930802 | +0,082743 |
| Verarbeitung der Bildpositionen im Sprachmodell | 8,332677 | 7,548795 | −0,783882 |
| Nicht zugeordneter Rest | 0,369635 | 0,346373 | −0,023262 |
| **Gesamter Prefill** | **116,909025** | **115,375977** | **−1,533048** |

Die vollen Blöcke binden **73,74 %** des aktuellen Prefills. Ihr Durchsatz steigt um rund 0,095 %. Alle Textfenster zusammen kommen auf 1.136,34 Positionen/s. Die im Zugriff auf NextN verbrachten 79,162 s liegen bereits in den Fenstern. Synchrones Abholen kann noch ausstehende GPU-Arbeit abwarten. Der Zähler isoliert weder CPU-Rechenzeit noch ein zusätzliches Einsparpotenzial von 79 s.

| Startposition im Kontext | Volle Blöcke | Median Test65 | Median Test69 | Test69 je Medianblock |
|---|---:|---:|---:|---:|
| 0–32.767 | 15 | 1,652 s | 1,624 s | 1.261/s |
| 32.768–65.535 | 13 | 1,734 s | 1,735 s | 1.180/s |
| 65.536–98.303 | 13 | 1,858 s | 1,869 s | 1.096/s |
| ab 98.304 | 7 | 1,956 s | 1,963 s | 1.044/s |

**Konsequenz für 2.000/s.** Für diesen Mischfall dürften insgesamt 56,661 s vergehen. Selbst wenn alle Restblöcke und Bilder kostenlos wären, dauern die vollen Blöcke allein heute länger. Bei unveränderten übrigen Kosten blieben für sie 26,359 s, also rund ein Drittel des heutigen Budgets. Deshalb volle Textblöcke und den Anstieg bei großer Präfixtiefe getrennt optimieren. Ein warmer pp2048/tg128-Vergleich mit Gufo und ein kalter Lauf mit 131.072 neuen Textpositionen sind eigene Messfälle.

## Ausgabe · Kosten und Ertrag pro Verifikation

| Lange Antworten ab dem Neun-Bilder-Prompt | Test65 | Test69 |
|---|---:|---:|
| Folgeschritte / Prüfungen | 1.646 / 778 | 3.060 / 1.642 |
| Angeboten je Prüfung, alle Quellen | 3,000 | 1,815 |
| Angenommene Vorschläge / angebotene | 37,19 % | 47,58 % |
| Folgeschritte je Prüfung, einschließlich Basisschritt | 2,116 | 1,864 |
| Gesamte Generierungszeit je Prüfung | 69,12 ms | 60,10 ms |
| Zeit je Folgeschritt | 32,67 ms | 32,25 ms |

Im langen Abschnitt sinkt der Zeitaufwand pro Prüfung um 13,0 % und der Ertrag pro Prüfung um 11,9 %. Der Durchsatz ist der Quotient beider Größen. Häufigere kurze Entwürfe drücken die Zahl der angebotenen Tokens. Die höhere Annahmequote gleicht das nur teilweise aus. Welche Breite im selben Zustand gewonnen hätte, bleibt offen.

**Gesamter Test69-Lauf.** 1.963 Prüfungen + 1.726 angenommene Vorschläge = 3.689 Folgeschritte. Von 3.598 Angeboten wurden 47,97 % angenommen. Bei unverändert 1,879 Schritten pro Prüfung müssten 58,79 ms auf **37,59 ms für 50/s** bzw. **26,85 ms für 70/s** sinken.

| Gemessene Hostfenster der Ausgabe | Sekunden | Anteil an 115,409 s |
|---|---:|---:|
| Zielmodell | 90,472 | 78,4 % |
| Entwurf | 16,319 | 14,1 % |
| Verifikation und Sampling | 3,980 | 3,4 % |
| Zustandsübergabe | 1,930 | 1,7 % |
| Rest außerhalb dieser Fenster | 2,709 | 2,3 % |

Das sind Zeitfenster des Servers einschließlich möglicher Wartezeit. Wäre bei gleichem Ertrag ausschließlich das Entwurfsfenster kostenlos, ergäben sich rechnerisch 37,23/s. Für 50/s braucht es eine schnellere Zielrechnung, mehr bestätigte Tokens je Prüfung oder beides.

### GPU-Stichproben

Nur eindeutig zugeordnete Graphen. Anteile sind Summen der gemessenen Intervalle geteilt durch die beobachtete Graphzeit der jeweiligen Phase. Gruppierte Operationen können unter einem Produktnamen erscheinen. Diese Stichproben ersetzen keine vollständige Aufzeichnung.

- **Zielmodell während der Ausgabe, 33 Graphen.** Dichte Produkte 43,10 %, Experten 29,73 %, Ausgabekopf 8,77 %. Große Einzelgruppen sind 3.072/3.072 mit 16,96 %, Experten 4.096/768 mit 16,62 % und 768/4.096 mit 13,10 %. Zuerst 2–4 Zeilen einschließlich Quantisierung und Übergängen messen.
- **Entwurf, 41 Graphen.** Der Kopf beansprucht 74,81 % dieser Stichprobe. Er wirkt nur auf einen Teil der Gesamtzeit. Eine kompakte Übergabe allein beseitigt das Vollprodukt nicht.
- **Prefill, 10 Graphen, davon sechs mit 2.048 Zeilen.** Experten 29,23 %, dichte Produkte 27,07 %, GDN 8,04 %, Index 6,16 %, Flash Attention 5,37 %. Noch zu wenige volle Blöcke für einen belastbaren Vergleich über alle Präfixtiefen.
- 31 weitere Graphen gehören zur Zustandsübergabe. Sechs außerhalb eindeutig zuordenbarer Fenster blieben unberücksichtigt. Ein verworfener GPU-Marker ist mit der Optionszeile für den gleichnamigen Schlüssel erklärbar. Keinen Gerätefehler daraus ableiten.

## Wörterbuch · Was tatsächlich übernommen wurde

In Test65 war die Wörterbuchsuche im Beobachtungsmodus. Jetzt waren alle acht Antworten zugelassen. **432 direkt + 10 hinter MTP = 442 bestätigte Wörterbuch-Tokens**, 12,0 % aller Folgeschritte und 25,6 % aller angenommenen Vorschläge. Der Rest der angenommenen Vorschläge sind 1.253 reine MTP-Tokens und 31 MTP-Präfixtokens in gemischten Runden. Aufbau und direkte Suche benötigen zusammen nur 79,041 ms. Den größeren Hebel bietet die Auswahl lohnender Fortsetzungen.

| Quelle über alle Antworten | Runden | Bestätigt / angeboten | ms je Folgeschritt im Rundenfenster |
|---|---:|---:|---:|
| Direkt, Übereinstimmung ab 8 Tokens | 54 | 220 / 266 | 12,38 |
| Direkt, 4–7 Tokens | 117 | 176 / 577 | 31,68 |
| Direkt, 3 Tokens mit doppeltem Beleg | 30 | 36 / 51 | 25,05 |
| MTP und Wörterbuch gemeinsam | 29 | 41 / 70 | 25,32 |
| Nur MTP, Breite 1 | 1.028 | 604 / 1.028 | 32,08 |
| Nur MTP, Breite 2 | 509 | 463 / 1.018 | 32,62 |
| Nur MTP, Breite 3 | 196 | 186 / 588 | 37,08 |

Die drei direkten Zeilen ergeben zusammen 432/894. Die Dreiersuche ist darin enthalten. In 25 von 29 gemischten Runden wurde die Kopie nach dem MTP-Präfix erreicht. Nur 10/35 angebotenen Kopiertokens zählen zum Wörterbuch. Die Rundenfenster umfassen 114,330 s, die gesamte Ausgabe 115,409 s. Breiten und Quellen haben unterschiedliche Einsatzbedingungen. Aus den Mittelwerten lässt sich keine universell optimale Wahl ableiten.

- **Kurzer Textchat.** 187 direkte und ein gemischter Treffer bei 629 Folgeschritten, also 29,9 %. In 36 Runden mit langem Treffer wurden 177 von 180 möglichen Tokens bestätigt. Hier lohnt ein kontrollierter Versuch über die bisherige Fünfergrenze hinaus.
- **Langer Verlauf.** 245 direkte und neun gemischte Treffer bei 3.060 Folgeschritten, also 8,3 %. Die häufigste kurze Trefferklasse bringt 166/557 bei 32,13 ms je Schritt. Lange Übereinstimmungen liefern 43/86 bei 20,60 ms, die Dreiersuche mit zwei Belegen 36/49 bei 24,62 ms. Den Zusatznutzen der schwachen Klasse gegen den im gleichen Zustand verfügbaren MTP-Pfad messen.
- **Steuerung.** Die reine MTP-Breite variiert. Der gesonderte Kostenregler der Mischketten meldet in allen Antworten `adaptive=0`. Kein erneut verwendeter verworfener Entwurf. Die Suche nach wiederholten Texten kann nur zugängliche, bestätigte Tokens verwenden. Aus den Zählern lässt sich keine vollständige Wiederverwendung einer intern formulierten Antwort ableiten.

## Welche Wege Fast wirklich erreicht hat

| Bereich | Beobachtung und Konsequenz |
|---|---|
| P2, E1/E2, G1 | Gepackte Expertenlisten für 2.048 und 1.905 Zeilen sowie beide Expertenprodukte, gepaarte Ladevorgänge und serielles GDP für 2/3/4 Zeilen im Dispatch belegt. Keine parallele GDP-Ausführung belegt. Ein Einreihen beim Graphaufbau beweist weder Wiederholungszahl noch Geschwindigkeitsgewinn. |
| P1, QKV | Kein positiver Startmarker. Die einzige protokollierte Ablehnung betrifft 396 Zeilen. Die Quellprüfung zeigt einen frühen Ausstieg bei MMB-Eignung vor dem P1-Versuch. Die [MMB-Standardschwelle](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/mmb.cu) beginnt für passende Q8_0-Produkte bei 512 und überlappt damit 512/1.024/2.048. Das Log nennt eine geerbte MMB-Einstellung ohne Wert. Die vermutete Sperre bleibt unbestätigt. Auch Form, Fusionsfähigkeit und effektive Einstellungen erfassen. MMB als Vergleich erhalten. |
| P3, Blockaufteilung | Keine Entscheidung erfasst. Der Slot setzt `prompt.tokens.has_mtmd` bereits bei geladenem Projektor. Der erste Prompt hatte null Dateien und null Bildpositionen, trotzdem melden alle acht Abschlusszeilen Medien. Dieselbe Bedingung sperrt P3 sogar beim rechnerisch passenden Rest von 3.953 Textpositionen. Andere Zulassungen bleiben separat zu prüfen. Auswertungen nach pauschalem Medienflag wären hier falsch. |
| D2, kompakte MTP-Auswahl | Vom Starter angefordert, kein D2-Marker. Die [Bedingung](../verification/test69/d2/d269.py) verlangt ausdrücklich nichtprobabilistisches Drafting. Im echten Lauf war probabilistisches Drafting aktiv. Der gemeldete Kopfmodus 1 berechnet die volle Breite von 262.144. Das bisherige Fast-Profil reicht für diesen D2-Test nicht aus. Sampling unverändert lassen. |
| JIT-Beobachter | Embedding-Prüfung negativ, Beobachter aus. Der Starter prüft die Metadaten des geöffneten Modellteils. Bei zwei Teilen ist der genaue Ablehnungsgrund offen. Zusätzlich beendet das Medienflag die [Beobachtung](../verification/test69/host69.py). Keine Felddaten zu Zusatztreffern, auch kein Nullergebnis. |
| I2/I3, Kontrolle | Einteilige gefilterte Auswahl belegt. Der Lauf blieb unter 131.073 Kontextpositionen. Keine zweiteilige Auswahl und keine bitweisen Gerätevergleiche nachgewiesen. |

## Bilder und Speicher

Zehn erfolgreiche GPU-Batches (neun gemeinsam, ein späteres Bild mit 271 Positionen), keine gemeldete CPU-Rettung, keine nichtendlichen Werte an den beobachteten Projektionen. Am vierten Bild erreicht der Betrag am Eingang 66.068. Am Ausgang liegt das Maximum bei 362.496, insgesamt liegen dort 21.483 Messwerte außerhalb des endlichen FP16-Bereichs. **Q4_K_XL sowie BF16 mit FP32-Akkumulation beibehalten.** Der Bedarf an größerem Wertebereich ist weiterhin messbar.

Neun finale HIP-Diagnosen für zehn Batches. Beim Projektor-Warmup wird eine nicht unterstützte F32-IM2COL-Form gemeldet, Flash Attention des Projektors ist aus. Die Zähler belegen erfolgreiche Bildverarbeitung mit GPU-Batches, jedoch keine lückenlose Geräteausführung jedes Operators. Künftig pro Bild den tatsächlich gewählten Backend-Pfad und Graphwiederverwendung ausweisen.

Höchster beobachteter Verbrauch im lokalen Windows-Budget 66.135 MiB, minimal frei laut HIP 40.469 MiB, minimal frei auf dem Host 13.126 MiB. Die Messreihen überlappen sich auf dem gemeinsamen Speicher und sind weder addierbar noch eine Zusage für größere Zwischenspeicher.

## Reproduktion für die Entwicklung

1. [Logauswerter](../verification/test69/field69.py) über einen vollständigen Prozess laufen lassen. `END68` gegen `INPUT64` und `LIMIT64` prüfen. Für diesen Vergleich erste Antwort separat, anschließend alle Antworten ab dem ersten Neun-Bilder-Prompt. Runden nach Quelle und Breite summieren. Die Kosten je Schritt ergeben sich aus der Summe der Rundenzeiten geteilt durch die Summe aus Rundenzahl und angenommenen Tokens.
2. [Paarvergleich](../verification/analysis69/paired.py) mit `python verification/analysis69/paired.py LOG65 LOG69` lokal ausführen. Er erwartet einen Slot und neun frisch verarbeitete Bilder in der ersten Anfrage mit Dateien. Er prüft Zähler, Blockgrenzen, Intervalle und geometrische Übereinstimmung. Textzeit reicht vom Beginn des Zielaufrufs in Runde null bis zum Ende von BLOCK64. Bildzeit kommt aus IMAGE64 und separat dem Decode von IMAGE57. Der Rest schließt die Summe auf die Serverzeit. Keine Eingabetexte oder Anfragenummern im Ergebnis.
3. **PASS** für den [synthetischen Paarvergleich](../verification/analysis69/test_paired.py), die bisherigen Feld- und Zeitfenstertests sowie die Rekonstruktion aus den verfügbaren Test65-Messzeilen und dem Test69-Prozess. Die Prüfung umfasst keine neue Engine-Ausführung. Private Logs verbleiben außerhalb des Repositorys.
