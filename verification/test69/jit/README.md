# Test69 · Online gelernte Entwürfe für Nano

[Paper](https://arxiv.org/abs/2612.35758) · [Volltext v1](https://arxiv.org/html/2612.35758v1) · [Referenz](reference.py) · [Nativer Prädiktor](kernel69.h) · [Roadmap](../../../docs/ROADMAP.md)

**Empfehlung für R1/R2, D2/D4 und R5.** Im Schattenbetrieb zuerst die Qualität eines einzelnen Vorschlags messen. Die entscheidende Frage ist, ob der kleine Prädiktor dort richtige Fortsetzungen liefert, wo die Textsuche keinen Treffer findet oder MTP teuer wird. Vor einer Ausgabeänderung müssen die Kosten pro zusätzlichem Folgetoken, die genaue Verteilung der Vorschläge, die Rücknahme und die Zustandsgrenzen geprüft werden.

## Was aus der Arbeit übertragbar ist

Hammal, Zweigenbaum und Corro beschreiben in [§§ 3–4](https://arxiv.org/html/2612.35758v1#S3) eine Kernel-Ridge-Regression. Ein Trainingspaar verbindet den echten Zustand des Elternknotens und die Einbettung des darauffolgenden Tokens mit dem echten Zustand dieses Tokens. Auch ein verworfener Zweig liefert verwendbare Zielwerte, sofern der Zielrechner ihn tatsächlich ausgewertet hat. Seine Tokens gehören weiterhin **nicht** zum bestätigten Dialog. Die Verifikation einer Runde endet vor dem nächsten Lernschritt.

Die [Versuche in § 6](https://arxiv.org/html/2612.35758v1#S6) vergleichen mit autoregressiver Ausgabe. Die berichteten Faktoren von 2,0 bis 2,7 stammen aus einer anderen Umgebung mit BF16 auf H100, sieben Modellen, zehn Datensätzen und dynamischen Bäumen mit 59 Knoten. Die Messzeit umfasst den Prefill. In der Hauptreihe gibt es keine Top-k- oder Top-p-Kürzung. Für Nano mit MTP, Wörterbuch und Radeon 8060S lässt sich daraus kein Geschwindigkeitsfaktor ableiten.

## Zwei unterschiedliche Implementierungen

### Mathematische Referenz

[reference.py](reference.py) enthält eine unabhängige Implementierung. Die Referenz bildet den Eingabevektor aus dem Elternzustand und der mit β skalierten Einbettung. Der Kernel addiert Skalarprodukt und Gaußterm. Die Vorgaben sind λ = 100 und ω = 2h. Die anfängliche Skalierung verwendet den gesamten Prompt und die Einbettungstabelle. Der Fit enthält maximal die letzten ⌊ω/2⌋ bestätigten Paare. Verifizierte Nebenpfade füllen die verbleibenden Plätze.

Für eine Eingabematrix Z und echte Folgezustände T werden die Inverse P der regularisierten Kernelmatrix und die Koeffizienten C = PT gehalten. Die Referenz fügt einen Block hinzu und entfernt die ältesten überzähligen Zeilen der beiden Warteschlangen mit Schur-Komplementen. Sie berechnet Zwischenergebnisse explizit in FP64. Ungültige Elternpfade, nichtendliche Matrizen und entartete Skalierung verhindern das Lernen. Bei jedem neuen Dialogturn muss der Aufrufer eine frische Instanz erzeugen.

Die Schnittstelle akzeptiert verifizierte Bäume mit expliziter Elternzuordnung. Die Tests erzeugen auch mehrstufige Feature-Vorhersagen. Die [synthetische Simulation](probe.py) verwendet eine einzelne spekulative Position pro Runde, echte und verworfene Verzweigungen und eine Korrekturziehung. Der vollständige dynamische Baum mit mehrstufiger Annahme aus dem Paper und dessen Benchmarks sind hier nicht nachgebaut.

### Eigene Erweiterung für den großen Ausgabekopf

Für eine feste, geordnete Auswahl S von Vokabularzeilen und einen linearen Kopf W gilt in exakter Arithmetik

```math
(k^T P T) W_S = k^T P (T W_S).
```

Der rechte Ausdruck lernt unmittelbar aus bereits berechneten **rohen** Ziel-Logits für S. Er benötigt keine erneute Multiplikation mit dem ganzen Ausgabekopf. Für den ersten Vorschlag können die Koeffizienten für den vorhergesagten Hidden-Zustand vollständig entfallen. Weitere rekursive Vorschläge brauchen wieder geeignete Zustände. Ein Wechsel der Reihenfolge oder der IDs in S setzt die bisherige Zuordnung außer Kraft. Die Auswahl muss feststehen, bevor die zu bewertende Zielantwort bekannt ist.

Diese Umformung ist an Bedingungen gebunden. Bei Aktivierungsquantisierung, nichtlinearem Kopf oder nachträglichen Filtern können die Ergebnisse abweichen. Die direkten Schätzungen wären dann eine eigene Entwurfsverteilung q. Beim Sampling wäre exakt diese tatsächlich verwendete Verteilung mit ihrer Masse null außerhalb S einzufrieren. Das Ziel p und die Korrekturziehung müssen über das vollständige zulässige Vokabular laufen. Ein Top-1-Treffer auf der Liste ist kein Nachweis der korrekten Verteilung.

[kernel69.h](kernel69.h) setzt diese Erweiterung für die Diagnose in C++17 um. Der Prädiktor hat keine Ausgabe- oder Samplerfunktion. Er verarbeitet ausgewählte echte Kanten nacheinander, aktualisiert P und C in FP64 und hält die ursprünglichen Eingabezeilen und Rohwerte in FP32. Bei höchstens 32 Paaren erhalten die bestätigten Übergänge höchstens 16 Plätze. Verifizierte Nebenpfade verwenden den Rest. Ohne Nebenpfade sind höchstens 16 Paare aktiv. Die Reihenfolge für die Verdrängung richtet sich nach dem Einfügezeitpunkt innerhalb jeder Gruppe. Der Aufrufer entscheidet, welche gültigen Kanten er bereitstellt.

Die ersten acht beobachteten Übergänge bestimmen einmalig die mittlere Energie von Elternzuständen und Token-Einbettungen sowie die beiden Kernelskalen. Damit entfallen ein vollständiger Durchlauf über die Einbettungstabelle und eine Anforderung aller Prompt-Logits. Diese Näherung weicht von der Initialisierung des Papers ab. Der Solver ist kopierbar, hält keine fremden Zeiger und reserviert seine Vektoren in `init`. Bei einem ungültigen Rechenschritt wird der Lernzustand verworfen.

### Einbindung in Test69

[Servereinbau](../host69.py) · [Messung](../shadow69.inc). Bei zugelassenem Text speichert der Server einmalig bis zu 64 verschiedene gültige IDs aus den letzten 1.024 Einträgen des Textindexes. Vor der Verifikation sagt er aus der zuletzt bestätigten Zielzeile und der Einbettung des aktuellen Tokens die beste ID dieser Liste voraus. Die ID geht ausschließlich in die Statistik. Die echten Ziel-Logits für die feste Liste werden vor dem Sampling gelesen. Bei passender Vorgängerposition lernt der Solver aus der Wurzel. Zusätzlich kann er die erste verworfene Kante mit gesichertem Elternzustand verwenden. Die im Paper betrachteten vollständigen Bäume sind hier nicht nötig.

Der Logmarker `Q4R_JIT69` nennt die Zahl der erfolgreichen Einfügungen für Wurzeln und verworfene Kanten, die auswertbaren Vorschläge, die Abdeckung der Liste und die Zeit der Messung. `hits` und `existing` zählen die Übereinstimmung der ersten ID des neuen bzw. des bisherigen Vorschlags mit der resultierenden ersten Ausgabe. `both` zählt gemeinsame Treffer, `extra` ausschließlich zusätzliche Treffer des Schattens. Ein Vergleich braucht auch die exklusiven Treffer des bisherigen Verfahrens, also `existing − both`. Der bestehende Entwurf hat die tatsächliche Stichprobe durch die Annahmeregel mitbestimmt. Das Ergebnis ist daher eine Diagnose und kein unverzerrter Vergleich zweier unabhängiger Sampler. Fehlende Tests und Sperrgründe separat ausweisen. Die Stichprobe endet früh im Verlauf. Den Nutzen auf langen Antworten kann sie allein nicht belegen.

## Kosten

| Variante bei h = 3.072 | Paarbudget | Breite der Zielwerte | Speicher der drei Matrizen |
|---|---:|---:|---:|
| FP64, volle Zustände | 6.144 | 3.072 | 720 MiB |
| FP64, volle Zustände | 3.072 | 3.072 | 288 MiB |
| FP64, volle Zustände | 256 | 3.072 | 18,5 MiB |
| FP64, feste Logit-Auswahl | 256 | 128 | 12,75 MiB |
| Nativer Solver, maximale Form | 32 | 64 | 800 KiB |

FP64-Kernzustand in Byte bei n Paaren und m Ausgabewerten pro Paar ist 8n(2h+n+m). Die native Variante belegt 4n(2h+m)+8n(n+m) Byte. Dazu kommen Verwaltungsdaten, die feste Auswahlliste und Arbeitsbereiche des Aufrufers. Die Python-Referenz erzeugt zusätzliche temporäre Kopien und hält eine Einbettungstabelle. Die allgemeine stark begrenzte Variante mit weniger Paaren hat keine belegte Qualitätsgleichheit mit dem großen Regressor.

Der einzelne native Schritt benötigt O(nh + n² + nm) für ein Update und O(nh + nm) für eine Vorhersage. Der Aufwand für das Abrufen der Einbettung kann eine Synchronisation enthalten. Auf der verwendeten Linux-CPU ergab [native_time.cpp](native_time.cpp) bei h = 3.072, m = 64 und 32 belegten Plätzen mit g++ -O3 folgende Einzelmessungen. Jeweils 100 Schritte zum Aufwärmen und 1.001 Messschritte. Die Spalten sind getrennte Mediane.

| Wiederholung | Vorhersage in µs | Einfügen einer Kante in µs | Beide zusammen in µs |
|---|---:|---:|---:|
| 1 | 168,353 | 167,673 | 372,801 |
| 2 | 168,975 | 170,737 | 368,595 |
| 3 | 177,127 | 172,040 | 398,621 |

Die Eingaben lagen bereits im CPU-Speicher. Es fehlen insbesondere Modellzugriff, Rücklesen, Verifikation und Sampling. Bei mehreren Kanten pro Runde fallen mehrere Einfügekosten an. Der [separate Python-Formtest](size_probe.json) nutzt andere Fenstergrößen, zwei Kanten, explizite Kopien und 128 Zielwerte. Beide Messreihen erlauben keine Aussage über den Durchsatz des Windows-Servers.

## Prüfung und Grenzen

* **PASS, CPU.** [Sieben Referenztests](test_reference.py) decken die Kalibrierung, 3.072 eingefügte Baumkanten mit direkter Kontrolllösung, Verdrängung, Mehrschrittvorhersage, Listenprojektion, Einzelziehung, ungültige Zeilen und getrennte Instanzen ab.
* **PASS, CPU.** Der [native Test](test_kernel.py) vergleicht 820 Vorhersagen des C++-Codes nach jeder Einfügung mit einer separaten FP64-Neulösung. Die größte absolute Differenz bei 3.072 Eingabedimensionen und 64 Logits betrug 1,36 × 10⁻¹². UBSan meldete keinen Fehler.
* **PASS, CPU.** Die [synthetischen Versuche](probe.json) prüfen 512 Ausgabeverteilungen bei Annahme und Korrektur. Mit linearem Kopf blieben die direkte und die umgeformte Verteilung innerhalb von 10⁻¹⁰ Totalvariation. Eine bewusst vereinfachte Rundung von Aktivierungsblöcken änderte in einer von 256 Runden die beste ID. Die maximale Totalvariation erreichte rund 0,00695. Das ist ein Gegenbeispiel zur unbedingten Gleichheit, keine Messung des GGML-Quantisierers.
* **NOT_RUN.** Echte Nano-Gewichte, Übertragungszeiten, GPU-Wirkung, korrekte Zufallsfolge mit dem realen Sampler und wirkliche Beschleunigung. Die Simulation nutzt vollständig künstliche Matrizen. Die dort gemessenen angenommenen Tokens sind keine Prognose für einen Chat.

### Nächste Schritte zur Geräteprüfung

1. Nur eindeutige Zeilen eines zusammenhängenden Textverlaufs verwenden. Zuordnungen anhand echter Positionen prüfen. Keine Vermischung von Aufträgen, Slots, Medien, Rücknahme, Versionswechsel oder einer veränderten Auswahlliste. Keine Speicherung von IDs, Logits oder Hidden-Zeilen im Log.
2. Vorhersagen vor der Zielsichtung festlegen. Pro Antwort Zahl der gelernten Kanten, auswertbaren Vorschläge, Abdeckung durch S, Treffer, Auslassungen und gesamte Zusatzzeit getrennt erfassen. Bei gleichem Präfix direkte Kopien, MTP und den Online-Prädiktor vergleichen. Bei sehr geringer Abdeckung kann die Liste unabhängig von der Regressionsgüte kaum helfen.
3. Vor einer aktiven Integration q nach allen tatsächlichen Filtern erfassen, die Korrektur gegen das volle p prüfen und die Kosten je bestätigtem Folgetoken mit der bisherigen Engine vergleichen. Eine statistische Übereinstimmung mit einem zufällig gezogenen Token reicht dafür nicht.

### Reproduktion der Entwicklungsprüfungen

Linux, Python 3.12, NumPy 2.3.5 und g++ mit C++17. Im Verzeichnis dieser Datei ausführen. Unsloth Studio benötigt diese Werkzeuge nicht.

```sh
export OPENBLAS_NUM_THREADS=1
python3 test_reference.py
python3 test_kernel.py
python3 probe.py
python3 size_probe.py
g++ -std=c++17 -Wall -Wextra -Werror -O3 native_time.cpp -o native_time
./native_time
```
