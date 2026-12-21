# Test59 auf der Radeon 8060S · Erste Studio-Serie

[Baustand 87ce97c](https://github.com/Griggelor/Qwen4-Rulith/commit/87ce97c88191b11e1ff9f9b36cdf7aab7af29d23) · [Test57](FIELD57.md) · [Test55](FIELD55.md) · [Speicherregeln](VRAM59.md) · [Nächste Schritte](ROADMAP.md)

**Beide Flash-Next-Drafter arbeiteten auf der GPU. Beim kurzen Text blieb die Ausgabe hinter Test57 zurück. Der große Prefill mit Bildern dauerte fast genauso lange wie in den beiden früheren Serien.** Bei zwei späteren Anfragen mit neuen Bildern sank die angezeigte Prefill-Rate deutlich. Im langen Verlauf war DFlash2 geparkt.

Die drei privaten Windows-HIP-Protokolle stammen vom selben Test59-Bau mit einem Slot, Batch und Microbatch 2.048 und Temperatur 0,6. Insgesamt 22 abgeschlossene Antworten mit 7.635 Ausgabetokens. Anfrage- und Endzähler stimmen bei allen überein. Kein gemeldeter Abbruch, keine Wiederherstellung und kein terminales Replay. Diese Aussage betrifft abgeschlossene Serveranfragen. Sie belegt weder die inhaltliche Qualität noch die Zeit bis zur Darstellung im Client.

Der [zusätzliche Nano-Agentenlauf](AGENT59.md) ist eine eigene Serie. Er fließt nicht in die 22 Antworten oben ein. [Strix-Vergleich und Planung für Test60](STRIX60.md).

## Flash Next im Vergleich

| Messung | Test55 | Test57 | Test59 |
| --- | ---: | ---: | ---: |
| Kalte große Eingabe mit Bildern | 126.218 | 126.247 | 126.247 |
| Prefill der großen Eingabe | 128,286 s | 129,634 s | 128,389 s |
| Durchsatz der großen Eingabe | 983,88 t/s | 973,87 t/s | 983,32 t/s |
| Decode bei reinem Text | 37,53 t/s | 36,25 t/s | 31,22 t/s |
| Decode bei Bildhistorie | 33,67 t/s | 30,18 t/s | 32,27 t/s |
| Decode über alle Flash-Antworten | 34,33 t/s | 31,14 t/s | 32,08 t/s |
| Anzahl Text / Bildhistorie | 4 / 16 | 2 / 14 | 2 / 11 |

Im Vergleich zu Test57 liegt Text um 13,9 % niedriger, Bildhistorie um 6,9 % höher und die gesamte beobachtete Decode-Rate um 3,0 % höher. Gegenüber Test55 liegt der gesamte Decode um 6,5 % niedriger. Zahl, Länge und Inhalt der Antworten unterscheiden sich. Die Reihen sind keine gepaarten Versuche. Für 13 Antworten mit 3.824 Ausgabetokens summieren sich 151,520 s Prefill und 118,787 s Decode auf 270,307 s. Der Server meldete den Slot nach rund 32,1 s erstmals bereit. Dieser Start und Pausen zwischen Aufträgen sind separat zu betrachten.

### Wohin die Zeit beim Prefill ging

- Die erste Textanfrage brauchte 7,821 s für 8.920 Tokens, also 1.140,56 t/s. Test55 hatte 1.151,90 t/s bei 8.690 Tokens. Die zweite verarbeitete nur 383 neue Tokens in 0,682 s und übernahm 8.919 Positionen.
- Beim Wechsel in die lange Bildhistorie leerte der Server den bisherigen Textzustand von 9.595 Positionen. Der große Auftrag begann bei `cached=0`. Es gibt keinen Beleg dafür, dass ein bereits aufgebauter 126k-Bildzustand verloren ging. Das Protokoll zeigt vom Start der Verarbeitung bis zum Ende 131,396 s. Die Aufteilung in 128,389 s Prefill und 3,006 s Decode erklärt diese Zeit bis auf Rundung und wenige Millisekunden. Vorverarbeitung im Client und Übertragung sind damit nicht gemessen.
- Neun Bilder beanspruchten im großen Prefill 2,919 s für das Kodieren und 18,524 s für den Bild-Decode einschließlich Callback. Die Summe von 21,443 s entspricht rund 16,7 % des Prefills. Abschnittszeiten können Synchronisation enthalten. Sie sind bereits in der Gesamtzeit enthalten. Der kumulativ angezeigte Durchsatz fiel von 1.292,60 t/s bei 32.768 Positionen auf 983,32 t/s am Ende. Die internen Grenzen für dichte Bildeingaben gingen im großen Auftrag auf 1.792, 1.280 und 1.024 zurück. Die 768er-Grenze kam erst bei einer späteren Bildanfrage. Schon Test55 zeigte dieses Muster.
- Alle zehn Folgeanfragen übernahmen jeweils den vollständigen Kontextstand der vorigen Antwort. Nur zwei von ihnen verarbeiteten ein weiteres Bild. Ein anderer Schritt mit 4.206 frischen Tokens und ohne neuen Bild-Decode dauerte 4,516 s bei 931,38 t/s.

| Folgeanfrage mit neuem Bild | Vorhanden | Neu | Prefill | Bildkodierung + Bild-Decode | Anteil | Angezeigte Rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Erstes Zusatzbild | 135.654 | 544 | 3,203 s | 2,850 s | 89,0 % | 169,87 t/s |
| Zweites Zusatzbild | 136.328 | 230 | 1,542 s | 1,196 s | 77,6 % | 149,16 t/s |

Alle elf Bildpaare aus Kodierung und Decode meldeten Status 0. Die 44 Positionswarnungen passen zahlenmäßig zum [früheren M-RoPE-Befund](FIELD55.md#48-positionswarnungen-bei-zwölf-bildblöcken). Ein Vergleich mit einer kalten Referenzausgabe bleibt erforderlich. Die niedrigen Raten einzelner Nachträge sind real. Bei kleinen Eingaben mit einem neuen Bild dominiert die Bildarbeit. Die letzte Antwort brauchte dagegen nur 0,487 s Prefill und 33,231 s Decode für 944 Ausgabetokens.

### VRAM und tatsächlicher Modus

`Q4R_ADMISSION59 requested=1 gpu=1 legacy58=1`. Die neue Regel wurde angewandt. Auch die Budgetprüfung von Test58 hätte bei diesem Start das Paar zugelassen. Test57 nutzte in der früheren Serie durchgehend Einzel-MTP. Test56 mit der alten Schätzung von 24.677 MiB hätte abgelehnt. `Q4R_VRAM59=0` allein ist deshalb kein verlässlicher Einzel-MTP-Vergleich.

| Messwert in MiB | Vor dem Paar | Nach dem Laden | Kleinster beobachteter freier Wert einschließlich Antwortenden |
| --- | ---: | ---: | ---: |
| HIP frei | 38.113 | 31.348 | 27.084 |
| Windows LOCAL, Budget minus Nutzung | 42.098 | 35.563 | 30.561 |
| Windows-RAM frei | 20.125 | 19.622 | 13.973 |

Das LOCAL-Minimum ist die kleinste Differenz aus Budget und Nutzung in den 15 auf MiB gerundeten Messungen. Bei 11.365 MiB Schätzwert und 2.048 MiB GPU-Reserve war ausreichend Platz. HIP-frei sank beim Laden um 6.765 MiB, LOCAL-Nutzung stieg um 6.535 MiB und Host-frei sank um 503 MiB. Das sind zeitnahe Differenzen verschiedener Zähler. Sie dürfen auf der APU weder addiert noch mit dem Allokationsmaximum gleichgesetzt werden. Alle gemeldeten VRAM-Prüfungen waren erfolgreich. Keine Druckumschaltung erfasst. Kurze Spitzen zwischen Messpunkten bleiben offen.

| Drafter | GPU-Modell | GPU-Kontext | GPU-Rechenpuffer | Summe der drei Kategorien |
| --- | ---: | ---: | ---: | ---: |
| MTP | 2.437,01 MiB | 576,31 MiB | 449,13 MiB | 3.462,44 MiB |
| DFlash2 | 611,45 MiB | 80,50 MiB | 2.057,89 MiB | 2.749,84 MiB |

Beide Meldungen zeigen `weights=1 ok=1`, `other_model=0` und `other_kv=0`. Host-Rechenpuffer bleiben separat. Die beiden Drafter melden keine eigenen Ein- oder Ausgabetabellen. Beim Ziel ist die Eingabe `q8_0` und der Ausgabekopf `exl3_m6`. Eine Optimierung für einen Q8_0-Ausgabekopf wäre auf diesen Kopf nicht direkt anwendbar. Die Gufo-Vorschläge bleiben zurückgestellt.

### Zeitverteilung bei kurzem Text

`Q4R_LOAD56 mode=dual` und tatsächliche Vorschläge beider Drafter in beiden Antworten bestätigen die Ausführung. Die vollständigen Summen stammen aus `Q4R_ROUTE45`. Die begrenzt protokollierten Beispiele `Q4R_DUAL_CYCLE` dienen nur als zusätzlicher Nachweis. Die vier Quellgruppen erklären 21,002 s der 21,012 s Decode-Zeit. Die zusammen 656 Ausgaben nach dem ersten Token beider Antworten stimmen mit den Endzählern überein.

| Ausgewählte Quelle | Runden | Angenommen / angeboten | Ausgegeben | Zeit | Durchsatz in diesen Runden |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direkter Zielschritt | 171 | – | 171 | 6,017 s | 28,42 t/s |
| MTP | 239 | 159 / 312 | 398 | 10,908 s | 36,49 t/s |
| DFlash2 | 45 | 27 / 86 | 72 | 3,604 s | 19,98 t/s |
| Kopierquellen | 10 | 5 / 14 | 15 | 0,474 s | 31,65 t/s |

MTP lieferte in beiden Antworten mehr Ausgaben pro Sekunde als DFlash2, zunächst 35,17 gegenüber 18,08, danach 37,35 gegenüber 23,01. DFlash2 beanspruchte 17,2 % der Decode-Zeit für 11,0 % der Ausgabe nach dem ersten Token. Der erste Auftrag verbrachte 162 von 279 Runden im direkten Zielpfad und erreichte 29,17 t/s. Der zweite hatte nur neun direkte Schritte bei 186 Runden und erreichte 34,20 t/s. Der kumulierte Zeitwert für die aufgeschobene Nachführung betrug 90,851 ms. Die beiden Suchzeitwerte summierten sich auf 41,174 ms. Diese kleinen Teilzeiten erklären den Rückgang für sich genommen nicht.

Der [Paarregler](../research/test56/engine.patch) beginnt bei geändertem Auftrag mit leeren Kostenwerten und dem direkten Zielpfad. Er glättet Zeit pro Ausgabe jeweils pro Runde, verlangt zum Wechsel einen Kostenvorteil und testet ältere Alternativen erneut. Das macht die Startphase und erneute Proben zu Prüfkandidaten. Wie viele Runden tatsächlich erzwungene Proben waren, ist nicht protokolliert. Die ausgewählten Runden sind keine randomisierte Gegenprobe. 36,49 t/s im MTP-Anteil sind daher keine Prognose für einen kompletten Einzel-MTP-Lauf.

### Decode im langen Bildverlauf

Alle elf Anfragen liefen mit MTP, aktivem Medienregler und geparktem DFlash2. Die Gewichte bleiben resident. Ein erneuter Wechsel zurück zu einer reinen Textanfrage wurde in dieser Serie nicht beobachtet. Die 3.166 Ausgabetokens benötigten 97,776 s Decode. Auf die letzte Antwort allein entfielen 33,231 s bei 28,38 t/s. Ohne sie erreichten die übrigen zehn gewichtet 34,27 t/s.

In der letzten Antwort nutzten 446 von 522 MTP-Runden Breite eins. Über alle elf Medienanfragen erreichten die gewählten Breiten eins, zwei und drei jeweils 29,48, 35,20 und 34,39 t/s. Innerhalb der letzten Antwort lagen eins und zwei bereits nahe beieinander, bei 28,99 und 29,65 t/s. Ein erzwungener Wechsel auf zwei ist durch diese Daten nicht abgesichert. Zunächst getrennt nach Kontextlänge und tatsächlicher Annahme vergleichen.

## Nano mit Bildern

- Sieben reguläre Antworten mit 2.426 Ausgabetokens bei gewichtet 30,22 t/s. Alle sieben zeigten `Q4R_GUARD58 armed=1`. Kein `Q4R_REPEAT58`, kein Abbruch. Die alte Schleife ist damit nicht reproduziert. Es gab keinen Eingriff, der die Wirksamkeit des Schutzes im konkreten Chat belegen würde.
- 134.073 frische Positionen mit neun Bildern benötigten 210,593 s oder 636,65 t/s. Davon entfielen 9,107 s auf Bildkodierung und 14,673 s auf Bild-Decode. Ein weiteres Bild kam später hinzu. Alle zehn Bild-Decodes gelangen. Der Test57-Langlauf hatte keinen aktiven Projektor, 2.048 wiederverwendete und 136.102 frische Textpositionen bei 945,63 t/s. Die Eingaben und Ausführungspfade sind verschieden. Die gemessenen Bildabschnitte erklären allein nicht die 66,665 s Zeitunterschied.
- `Q4R_PROFILE55 eligible=0 projector=1`, `Q4R_PROFILE53 active=0` und `Q4R_PROFILE54 active=0` passen zur [historischen Startbedingung](../research/test39/engine.patch) mit leerem Projektorpfad. Die eigentliche Modellinitialisierung erkannte Nano. Internes MTP war aktiv. Alle 1.157 protokollierten Runden nutzten Breite drei, 1.262 von 3.471 Vorschlägen wurden angenommen. Die dritte Position wurde in 185 der 1.157 Runden angenommen (16,0 %). Eine pauschale Aktivierung aller Textoptimierungen bei Vision wäre ungetestet.
- Nächste Trennung mit gleichem Textpräfix und denselben Cache- und Batchparametern durchführen. Erst ohne Projektor, dann mit geladenem Projektor ohne Bild, anschließend mit Bild. Profilwahl, tatsächlich ausgeführte Berechnung, Prefill-Zeit und Qualität getrennt prüfen.

## Muse Glimmer 1.5

Der kalte Prefill lag mit 8.884 Positionen in 18,606 s bei 477,47 t/s gegenüber 476,32 in Test57. Der erste große Zeitblock meldet bei deaktivierter Synchronisationsmessung rund 17,472 s im Abruf und 80 ms beim Zusammenführen. Aus diesem Wert lässt sich die reine Transferdauer nicht ableiten.

Die längere Antwort erreichte 25,53 t/s bei 1.174 Ausgabetokens gegenüber 21,52 t/s bei 1.296 in Test57. Die kürzere Folgeantwort lag bei 17,72 t/s. Die Annahmequote aller Quellen sank von 62,0 auf 32,6 %. Bei ähnlich langen Runden von rund 96 ms sank der Ertrag von 2,45 auf 1,69 Tokens pro Runde. Gewichtet über beide Antworten 23,93 t/s. Zwei Antworten reichen nicht für eine allgemeine Leistungszusage.

## Nachrechnung und nächster Vergleich

1. [Lokale Auswertung](../verification/analysis59/report.py) mit den drei privaten Protokollen. Den letzten gestarteten Prozess je Datei auswerten. Nach `Q4R_MODE56` und `Q4R_MEDIA55` trennen. Die Rate für Prefill ist `1000 × Σ pp / Σ pp_ms`, für Decode `1000 × Σ(gen − 1) / Σ gen_ms`. Das erste Token jeder Anfrage steckt im Prefill. Zeitwerte und Endzähler wurden zusätzlich unabhängig aus den Markern nachgerechnet.
2. Für Flash Next im selben Test59-Bau mindestens drei alternierende Paare mit identischem Text, gleichen Einstellungen, Temperatur 0,6 und offenem Seed messen. Standard gegen `Q4R_DUAL56=0` bei automatischer Auswahl. Im Kontrolllauf `Q4R_ENGINE55 owner=mtp` bestätigen. Kalten und warmen Start trennen. Antwortqualität, Zeit zum ersten Token, Decode und gesamte Antwortzeit vergleichen.
3. Den langen Bildverlauf mit denselben Bildern und gleicher Reihenfolge separat messen. Die Kontrollvariante prüft auch einen möglichen indirekten Einfluss der zusätzlich residenten Modelle. `Q4R_VRAM59=0` eignet sich zur Prüfung der Speicherregel. Dieser Schalter garantiert keinen Einzelbetrieb.
4. **Offen** bleiben Spitzenspeicher, Druckreaktion auf dem Gerät, Rückkehr aus Bildhistorie zu reinem Text, Output-Parität unter kontrollierten Bedingungen und NPU-Ausführung. Keine Rohprotokolle, Prompts, Tokenfolgen, Dateipfade oder Modellgewichte in Git.
