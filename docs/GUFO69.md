# Gufo und Just-in-Time Speculative Decoding · 24.12.2026

[Roadmap](ROADMAP.md) · [Nano-Aufgaben](NANO_BACKLOG63.md) · [Quellstand der Benchmarks](https://github.com/gufo-org/gufo/blob/9ae6b89296a39bb448af7bd21d567d714c07ee63/docs/internal/models/nemochonk-nano/BENCHMARKS.md)

## Warum der Sprung relevant ist

Der größte Hinweis für uns ist die schnellere **autoregressive Ausgabe**. Bei 131.072 gecachten Tokens wächst sie um 32,1 %, die gemischte MTP-Ausgabe um 23,0 %. Auch ohne Draft hat sich die Grundrechnung deutlich verbessert. Bei gleicher Hardware lohnt es sich daher, die Kosten der einzelnen Verifikation und die Zeit zwischen GPU-Aufträgen ebenso sorgfältig zu untersuchen wie die Zahl der übernommenen Vorschläge.

Die [Aktualisierung #2465](https://github.com/gufo-org/gufo/pull/2465) vergleicht Gufo `c9d91a33` vom 20.12. mit `722812fb` vom 24.12. Für den neuen Stand gelten Ryzen AI Max+ 395 mit Radeon 8060S auf Strix Halo, Nix-Build unter Linux, Performance-Profil, HTTP, ein aufgewärmter Messpunkt je Fall, Greedy und Seed 1. Nano UD-Q4_K_XL, für MTP dazu Q8_0. Alle Angaben in Tokens/s.

| 131.072 Tokens im Cache | 20.12. | 24.12. | Änderung |
| --- | ---: | ---: | ---: |
| AR, Prefill | 1.927,73 | 2.226,71 | +15,5 % |
| AR, Ausgabe | 36,09 | 47,68 | +32,1 % |
| MTP, gemischte Ausgabe | 59,27 | 72,91 | +23,0 % |
| MTP, repetitive Ausgabe | 62,83 | 73,89 | +17,6 % |

**2.048 neue Tokens und 128 Ausgabetokens** kommen zu dem jeweiligen Präfix hinzu. Die MTP-Tabelle meldet pro Tiefe die höchste Prefill-Rate beider Textarten. Bei 131.072 gecachten Tokens sind das 2.194,55 Tokens/s. Ohne Präfix sind es 2.623,63 und 85,13 für die gemischte Ausgabe. Der [lokale Auswerter](../verification/test69/field69.py) kennzeichnet passende Längen gesondert. Er bewahrt die tatsächlichen Größen einschließlich Vorlage und weist bei 128 Ausgaben 127 Folgeintervalle aus. Damit sind Betriebsart, Uhrengrenzen und Textinhalt noch nicht angeglichen. Der bisherige Rulith-Kaltlauf mit 131.072 **neuen** Tokens, die Bildserie und die Studio-Ausgabe mit Sampling bleiben eigene Messreihen.

## Was aus den Änderungen folgt

| Quelle | Belastbare Beobachtung | Entscheidung für Rulith |
| --- | --- | --- |
| [#2350 · Prefill](https://github.com/gufo-org/gufo/pull/2350) | 4.096 anstelle von 2.048 Zeilen ergaben unter Windows ab 4.096 Tokens 7–13 % mehr HTTP-Durchsatz. Gleichzeitig stieg die mittlere Wartezeit eines parallelen kurzen Prompts von 619 auf 869 ms. Die zusätzlichen 14–21 % der Kernelserie wurden auf Gorgon Halo unter Linux gegenüber einem bereits verbreiterten Stand gemessen. | P2 verringert die abhängigen Adresszugriffe im vorhandenen 64er-Layout. P3 bekommt einen getrennten Versuch für größere Blöcke. Danach Gewichtsaustausch innerhalb der Wave und P4 für überlappende Arbeit prüfen. Die Prozentwerte lassen sich nicht addieren. |
| [#2455 · Decode](https://github.com/gufo-org/gufo/pull/2455) | Eine Runde, ein Nutzer mit MTP, Standard-Sampling 62,0 → 67,0. Mit Top-p 62,7 → 63,0. Gufo kombiniert vorausschauende Gewichtszugriffe, zwei parallele Abschnitte im Q8-Produkt, GDP, kompaktes Sampling und eine probabilistische Vorauswahl am Kopf. | E2 versucht das Laden zweier Abschnitte im MXFP4-Abwärtsprodukt. D2 verwendet die vorhandenen zehn MTP-Kandidaten, sofern verfügbar. H0 bleibt ein separater Versuch. Den Wahrscheinlichkeitsfilter am Ziel und die geänderte Folge von Zufallsziehungen übernehmen wir nicht. |
| [#2426 · Flash-Next und Qwen4](https://github.com/gufo-org/gufo/pull/2426) | Andere Modellfamilien und Rechenformen. | Als Vergleich für die gemeinsame Nutzung dekodierter Gewichte vormerken. Flash-Next und sein bestehender Wörterbuchpfad bleiben unberührt. |
| [Hammal et al. · arXiv:2612.35758v1](https://arxiv.org/html/2612.35758v1) | Online gelernte Zustandsübergänge aus verifizierten Eltern und Kindern. Faktor 2,0–2,7 gegenüber AR unter anderen Bedingungen, BF16 auf H100, Baum mit 59 Knoten. | [Mathematische Referenz und kompakte Projektion](../verification/test69/jit/README.md) für R1/R2/D4. Ein Schritt im Server als Beobachter. Treffer zusätzlich zur tatsächlichen ersten Wahl und Zeitbudget messen. |

### Größere Blöcke und Speicher

Gufo verwendet bei residenten Experten regulär 4.096, am Ende bis zu 5.632 Zeilen. Der zusätzliche Arbeitsspeicher für den breiteren Abschluss betrug dort 469 MiB. Ein früher Fehler betraf einen zurückgewiesenen Cache-Checkpoint. Diese Werte beschreiben Gufos Speicherlayout. In Rulith können schon die P2-Indizes bei 40.960 Routen nicht durchgängig in 15 Bit dargestellt werden. Das Test69-Format gilt für höchstens 20.480 Routen. Auch P1-Formen, Scatter, Zwischenspeicher, MTP-Nachführung, Batchgrenzen und die Liste akzeptierter Checkpoints brauchen einen eigenen Nachweis.

Der [Offline-Planer](../verification/test69/wide69.py) verwendet 16 Bit für die Startposition, 9 für den Experten und 6 für die Länge minus eins. Er verlangt ein ausdrückliches Kapazitätslimit, Kosten und Speichergrenzen pro Form. Er hält angenommene Checkpoints als feste Grenzen ein und erlaubt mehr als 4.096 Zeilen ausschließlich im letzten Block. Bei gestreamten Experten bleibt die Grenze 2.048. [512 synthetische Pläne und die Indexgrenzen](../verification/test69/test_wide69.py) sind getestet. Der Server verwendet weiter die bestehende Kostenmessung für bis zu 2.048 Zeilen. Eine Schalteränderung würde die fehlenden GPU-Formen nicht ergänzen.

### Wie der Draft-Versuch zu lesen ist

Die Abdeckung der maximal 64 bestätigten Text-IDs begrenzt die erreichbare Trefferquote. Verglichen wird mit dem ersten tatsächlich vorgeschlagenen Token, unabhängig davon, ob es aus dem Wörterbuch oder MTP kam. Ein zusätzlicher Treffer setzt voraus, dass die Projektion das bestätigte Token getroffen und der bisherige Vorschlag es verfehlt hat. Das ist bei stochastischer Verifikation eine Beobachtung unter der bisherigen Ziehung. Eine veränderte Vorschlagsverteilung kann andere Ziehungen ergeben. Die Zahl ist kein Beleg für eingesparte Runden.

Die [synthetische HTTP-Reihe](../verification/test69/synthetic.json) hat bei 436 Vorhersagen 166 gemeinsame und null zusätzliche Treffer. Sie erzwingt die Zielantwort per Logit-Bias und prüft primär Zustandsführung und Abbruch. Zwei Folgen mit degenerierter Kalibrierung stoppten nur den Beobachter. Im [Test69-Feldlauf](FIELD69.md) blieb der Beobachter nach negativer Embedding-Prüfung aus. Zusätzlich sperrt der geladene Projektor den Textpfad. Die Messung im kurzen Chat und Werkzeugverlauf steht deshalb noch aus. Bei geringer Abdeckung zuerst die Kandidatenquelle verbessern. Bei hoher Abdeckung und fehlendem Zusatznutzen den Beobachter für Zeitmessungen abschalten. Vor aktivem Drafting sind Kosten, echte Verteilung q, Ablehnungskorrektur, Rücknahme und Gleichheit der Zielverteilung zu prüfen.
