# Test67 · MTP-Ausgabekopf für Nano

Der [Test65-Feldbefund](../../docs/FIELD65.md) ergibt für 95 zugeordnete Entwurfsgraphen durchschnittlich 3,813 ms am Kopf bei insgesamt 4,946 ms. Dieser Anteil gilt nur für die betreffende Stichprobe. Er lässt sich weder auf den Zielgraphen noch auf die gesamte Generierung übertragen.

## Einbau und Rücknahme

Der [Installer](head67.py) ergänzt die bestehende HIP-Bibliothek. Die [Zulassung](head67_dispatch.cuh) verlangt gfx1151, Wave32, lokale zusammenhängende Puffer, eine Q8_0-Ausgangsmatrix mit 262.144 Zeilen zu 3.072 Spalten und eine einzelne Ausgabezeile. Zusätzlich muss der Eingabegraph von der gewichteten RMS-Norm mit `blk.40.nextn.shared_head_norm.weight` stammen. Ein gleich großer Zielkopf genügt daher nicht. Mehrdeutige Graphen behalten die ursprüngliche Berechnung.

| Q4R_HEAD67 | Modus | Wirkung |
|---|---|---|
| nicht gesetzt oder 0 | Referenz | Unveränderter MMVQ-Pfad. |
| check | 2 | Neuer vollständiger Kopf gegen den bisherigen MMVQ-Pfad, bitweiser Vergleich aller Zeilen, bisherige Ausgabe bleibt maßgeblich. |
| exact | 1 | Neuer vollständiger Kopf mit fester Geometrie, vier unabhängigen Wave32 pro Arbeitsgruppe und zwölf entrollten Teilprodukten pro Lane. Erst nach bestandener Kontrolle für Leistungstests verwenden. |
| shadow | 3 | Vorauswahl und exakte Nachrechnung von 2.048 Zeilen. Der Verifizierer vergleicht jede ausgewählte Zeile bitweise mit der vollen Entwurfsreferenz. Nur die Referenz geht an den Sampler. |
| shortlist | 4 | Experimentelle Vorschlagsverteilung aus den nachgerechneten 2.048 Zeilen. Nur nach erfolgreicher Kontrolle verwenden. Die Zielverteilung wird nicht gekürzt. |

Die Modi 2, 3 und 4 verlangen `GGML_CUDA_DISABLE_GRAPHS=1` und lehnen laufende Graphaufzeichnungen ab. Für den Vergleich muss der Referenzlauf die gleiche Graphkonfiguration verwenden. Das Abschalten der Graphen kann selbst Zeit kosten. Nach einer Änderung der Umgebung ist ein neuer Serverprozess erforderlich. `Q4R_TEST67=0` oder `Q4R_PROFILE=0` sperrt den neuen Kopf. Das reguläre Profil aktiviert keine Näherung.

## Vorauswahl und Kosten

Die [HIP-Kernel](head67.cuh) verwenden alle 3.072 Spalten für die Vorauswahl. Sie implementieren die Vollbreitenvarianten von H0. Die in D1 vorgeschlagene Auswahl von 1.536 Spalten bleibt eine [CPU-Referenz](../test63/head/README.md).

- Mit `Q4R_HEAD67_BITS=1` bestimmt der Mittelwert der absoluten Gewichte je 32er-Block die Skalierung der Vorzeichen.
- Mit `Q4R_HEAD67_BITS=2` oder ohne Angabe bestimmt das Betragsmaximum die vier Stufen. Die Gitterpunkte sind −1, −⅓, ⅓ und 1. Bei gleichem Abstand gilt der kleinere Wert.
- Die GPU erzeugt einmalig eine oder zwei Bitflächen plus eine FP32-Skala je Block. Die Kopie gehört dem unveränderlichen Gewichtspuffer. Fehlende Reserven, abweichende Besitzer, ein Wechsel der Packung oder ungültige Gewichtsmaßstäbe verhindern den Einsatz. Die Allokation setzt nach Abzug der Packung mindestens 2 GiB freien Speicher voraus.
- Je 2.048 benachbarte Vokabeln gewinnt eine Liste von 16 Einträgen mit stabiler ID-Reihenfolge bei Gleichstand. Die 128 disjunkten Listen ergeben 2.048 Kandidaten. Der zweite Durchgang verwendet für diese Zeilen dieselben ursprünglichen Q8_0-Gewichte, Q8_1-Eingaben und die gleiche Lane-Zuordnung wie die vollständige Berechnung.

| Pro Einzelvorschlag | Nominelle Gewichtslesemenge |
|---|---:|
| Vollständiger Q8_0-Kopf | 816 MiB |
| Vorzeichengitter mit Skalen | 192 MiB |
| Zweibitgitter mit Skalen | 288 MiB |
| Zusätzliche Q8_0-Nachrechnung bei beiden Gittern | 6,375 MiB |

Diese Mengen dienen als Rechenkontrolle. Realer Verkehr, Laufzeit, Speicherbelegung und Trefferquote erfordern Messungen. Die dichte Übergabe mit 262.144 Float-Werten bleibt erhalten. D2 mit einer kompakten Rückgabe von IDs und Scores zum Host ist weiterhin offen. Im Modus 4 erhalten die übrigen Zeilen einen endlichen Wert von −10²⁰. Der unveränderte Sampler filtert und zieht aus dem tatsächlich vorliegenden Angebot. Dadurch können sich Annahmequote, Generierung und einzelne Antworten ändern. Weder ein Modellgewicht noch eine Zielzeile wird umquantisiert.

## Prüfung und Auswertung

`python3 verification/test67/test_head67.py` kompiliert die Produktionsfunktionen unter Linux mit C++20 und UndefinedBehaviorSanitizer. Geprüft werden 24.576 künstliche 32er-Blöcke mit vorzeichenbehafteten Skalen, alle 32 Lanes der exakten Berechnung, die parallele Gruppenauswahl einschließlich Nullvorzeichen, Gleichstand und nichtendlicher Vergleichswerte sowie die Ablehnung eines gleich großen Zielkopfes. Die Prüfung bildet die Hostlogik und ausgewählte Geräteoperationen nach. Sie führt keine HIP-Kernel auf einer Radeon aus.

Ein Eintrag `Q4R_HEAD67 enqueued=1` belegt eine Übergabe oder Aufzeichnung. `packed=1` belegt nur den erfolgten Aufbau des Hilfspuffers. Erst `check=1 mismatches=0` nach Synchronisierung belegt die Übereinstimmung der jeweils geprüften Zeilen. Modus 3 meldet den Treffer des Maximums sowie `raw_mass` als Anteil der ungefilterten Softmax-Masse bei Temperatur 1 vor Präsenzkorrektur. Das ist keine Annahmequote nach Sampling. Ein Fehler im Kontrollvergleich bricht den Versuch ab.

Für die Geräteabnahme je Variante Aufbauzeit, Speicherreserve, Warm- und Kaltlauf, mittlere Kopflaufzeit, tatsächliche Annahme je MTP-Position und Folgetokens je Millisekunde prüfen. Die Kontrollmodi synchronisieren und kopieren Vergleichsdaten. Sie eignen sich nicht zur Durchsatzmessung. Feste Breiten 1, 2 und 3 bei identischem Verlauf und unveränderten Samplereinstellungen getrennt prüfen. Erst ein nachgewiesener Gewinn über vollständige Aufgaben rechtfertigt eine automatische Freigabe.
