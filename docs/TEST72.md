# Test72 · Nano auf der Radeon 8060S

[Start in Studio](START_HERE.md) · [Archiv und Prüfsummen](PORTABLE.md) · [Stand](STATUS.md) · [Roadmap](ROADMAP.md) · [49 Aufgaben](COVERAGE72.md)

**Ziel des Versuchs.** Im [Test71-Feldlauf](FIELD71.md) brauchten 2.046 der 2.177 langen Prüfungen zwei bis vier Zielzeilen. Die Zielrechnung beanspruchte 77,17 % der Ausgabezeit. Test72 koppelt in dieser Form benachbarte Ausgabezeilen der QKV-Projektion. Außerdem soll der Regler die Kosten je bestätigtem Schritt verringern. Die Messwerte 32,36 Folgetokens/s im langen Kontext und 1.020,83 neue Positionen/s im Mischfall gehören zu Test71. Für Test72 gibt es noch keine Radeon-Messung.

## Was Fast verändert

| Bereich | Implementierung | Nachweis |
|---|---|---|
| [QKV im Decode](../verification/test72/gdp72.md) | Zwei Q8_0-Ausgabezeilen pro Wave32 teilen eine Q8_1-Aktivierung. 2.112 Gruppen mit je vier Waves. Getrennte Akkumulatoren, dieselben Projektionsgrenzen und 16.896 Ausgabewerte je Token. | `Q4R_GDP72` meldet die Einreihung. `Q4R_SAMPLE72 path=gdp72` markiert eine Stichprobe. `Q4R_CHECK72` vergleicht gegen GDP70 und drei Einzelprodukte. |
| [Experten](../verification/test72/experts72.md) | W1 und W2 melden in Fast stichprobenartig das Gitter und die Aufnahme. Geräteabrufe von Auftragslisten und neue HIP-Ereignisse nur in Check. | `Q4R_MOE72` trennt Decode und Prefill, native Wege und Paarung. Check liefert Belegung, Mehrfachtreffer, Listenlängen und Zeit pro Liste. |
| [Wörterbuch](../verification/test72/copy72.md) | Bei 4–7 übereinstimmenden Tokens und fünf möglichen Fortsetzungen prüft der Regler zusätzlich Länge drei. Bestätigte lange Wiederholungen ab acht, sichere Fortsetzungsfenster, Konsens und Verifizierung bleiben erhalten. | `Q4R_COPY72` und `_ARM` zählen Proben, Änderungen, MTP-Ausweichfälle sowie bestätigte Präfixe. Wiederkehrende Fehlstellen vor und nach Ablauf sowie über Grenzen hinweg werden nur gezählt. |
| [MTP](../verification/test72/width72.inc) | Kosten reiner MTP-Runden derselben Anfrage und Tiefe durch bestätigte Schritte teilen. Mindestens acht Proben je zulässiger Breite. Erforderlicher Vorteil über 2 % in den jüngsten acht und über 4 % in bis zu 32 Runden. | `Q4R_MTP72` und `_ARM` zeigen Datenmangel, Ausschlüsse und Vorschläge zur Umwahl. Die bisherige Haltefrist, feste Vorgaben und Kontrollproben für veraltete Messungen bleiben wirksam. |
| [Einzelrunden](../verification/test72/host72.py) | Der Server meldet Quelle, Breite, bestätigte Länge, Trefferklasse, Tiefe sowie Runden- und Zielzeit. Keine Token-IDs im neuen Datensatz. | `Q4R_STEP72` gegen `ROUND63`, `TRACK71`, `ROUND68`, `END68` und `END55` abgleichen. `mapped=0` ist kein gültiges Zielzeitfenster. |
| [Ladeargumente](../verification/test72/launcher72.py) | Argumente unverändert weiterreichen. Der Starter zählt die Optionen vor der Pfadkorrektur. Der Server meldet Zahl und geparsten Modus. | `Q4R_TEST72 load_options` und `Q4R_LOAD72 options/mode/env` vergleichen. `none` ist der erwartete Parameter der bisherigen Konfiguration. Die tatsächliche Dateioperation muss gesondert belegt werden. |

Die neuen Regler ändern die Vorschlagswahl. Die Zufallsfolge eines probabilistischen Laufs kann sich dadurch verschieben. Weder der Zielverifizierer noch das Samplingverfahren wurden ersetzt. Das reguläre Kopfprodukt bleibt vollständig. D1/H0 bleibt ein getrennter Schattenversuch. JIT69 beobachtet weiter. BF16 mit FP32-Akkumulation für Bilder, der bisherige Loader und die bisherigen Flash-Next-Pfade bleiben erhalten.

## Ein Archiv für die Kontrollen

Vor einem Wechsel den ganzen Prozess beenden. Im Normalfall genügt ein frisch entpackter Ordner mit seinem ursprünglichen Namen. Zum Umschalten den äußeren Ordner umbenennen und sein `hip` erneut wählen. Explizite Prozessvorgaben prüfen. Insbesondere hat `Q4R_RADEON67` Vorrang vor den Ordnernamen.

| Ordner oder Prozessvorgabe | Zweck |
|---|---|
| `Test72-Base` | Test71-Fast-Vorgaben im neuen Build. Die neuen Marker für Einzelrunden und Loader entfallen. `Test71-Base` führt weiter zurück zu Test70. |
| `Test72-Check` | Graphen aus, Referenzvergleiche und Expertenlisten. Für 2, 3 und 4 Zeilen jeweils `equal=1 gdp70=1 reference=1 previous_native=1 disabled=0` verlangen. Bei Abweichung wird das Referenzergebnis verwendet und der fehlerhafte Weg gesperrt. Kein Zeitvergleich. |
| `Test72-Control` | Bisheriges Kontrollprofil mit ausgeschalteten Versuchen. |
| `Test72-Grid` | Nur bei 2.048 Zeilen das Expertengitter von 48/96 auf 96/192 erhöhen. Die übrigen Größen behalten ihre bisherigen Grenzen. |
| `Test72-NoDict` | Wörterbuch abschalten. Die daran gebundenen Regler können ebenfalls entfallen. |
| `Test72-MTP1`, `Test72-MTP2`, `Test72-MTP3` | Feste Breite. Alle Modell-, Restbudget- und Zulassungsgrenzen bleiben wirksam. |
| Jeweils genau eine Vorgabe `Q4R_GDP72=0`, `Q4R_COPY72=0` oder `Q4R_MTP72=0` | Einzelvergleich gegen den jeweiligen bisherigen Weg. `Q4R_MOE72=0` schaltet die Expertenmessung und das größere Gitter aus. `Q4R_TRACK72=0` unterdrückt Einzelrunden und Ladeprotokoll. |

## Prüfergebnisse und Grenzen

- [Server](../verification/test72/server.json), [HIP](../verification/test72/hip.json), [Starter](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51630309501) und [Paketablauf](../.github/workflows/test72.yml) sind separat nachvollziehbar. Die beiden geänderten Server- und alle drei geänderten HIP-Quelldateien stimmen bytegenau mit der lokal nachgestellten Quellenerzeugung überein. Das vollständige Archiv bindet die Bibliotheken, den Starter und die Herkunft im Manifest.
- [Windows-HTTP](../verification/test72/synthetic.json) lief mit einem isolierten kleinen CPU-Modell. 15 Prozesse, 161 Anfragen und 1.493 vollständig zugeordnete Runden. Davon 499 MTP, 218 kurze und 718 lange Kopien, 56 Mischrunden und zwei Konsensfälle. Die Regler wurden bei sechs Anfragen zugelassen. Kein passendes schwaches Fünferangebot und nur drei verwertbare reine MTP-Beobachtungen im neuen Regler. Somit **kein nachgewiesener Reglerwechsel im HTTP-Test**. Die steuernden Fälle wurden separat im C++-Test erzwungen. Vier Fehler im nachgestellten Protokoll wurden abgewiesen.
- [GDP-Referenz](../verification/test72/gdp72_test.py) mit 24 Auswahlfällen und 152.064 Ausgaben auf der CPU. [Expertenprüfung](../verification/test72/experts72_test.py) mit 14 Profilen, je 4.080 Größen in zwei Pfaden und neun negativen Fällen. Ein früher Prüfer akzeptierte 170 Einträge mit nur 122 verschiedenen Zeilen. Der korrigierte Prüfer erkennt Überschneidungen und Lücken. Die frühere HIP-Fassung ist als Paketquelle ausgeschlossen.
- Lokale Regression über 38 Aufrufe einschließlich der erzeugten Quellen, separater Medientest und 33 Tests der Diagnosen. LeakSanitizer scheiterte lokal unter Prozessverfolgung. Im lokalen Wiederholungslauf blieb die Lecksuche aus. Die GitHub-Linux-Prüfung verwendete die normale Konfiguration.
- Der [historische Abgleich](../verification/test72/baseline72.json) reproduziert 163 zugeordnete Graphen und sechs außerhalb liegende Stichproben. Zehn von elf Antworten erreichten über die gesamte Anfrage acht MTP-Runden je Breite. Sieben enthielten mehr als sechs schwache Fünferangebote. Dies sind Obergrenzen für verfügbare Daten. Reihenfolge, Tiefenwechsel und Sperren können die nutzbare Zahl verringern.

### Fertiges Paket und Gerätecode

- Die [Windows-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51634116714) umfasste F32/BF16-Grenzen, neun synthetische Bilder und ein Zusatzbild, ungültige PNG-Daten, getrennten MTP-Kopf, absichtliche Rechenfehler, weitere gesunde Anfragen, Werkzeugvorlagen, Abbruch, Präfixwiederverwendung und Rücknahme. Bei doppeltem `--load-mode` meldeten Starter und Server beide Optionen, der letzte Wert `none` blieb wirksam. Die Geräteprüfung mit zwei zusätzlichen Bildern steht aus.
- Die [statische Prüfung](../verification/test72/gfx1151.md) zeigt 37 unveränderte Kernelkörper und drei Neuzugänge. Für 2/3/4 Tokens steigt der VGPR-Bedarf von 28/35/43 auf 37/49/62. Keine gemeldeten Auslagerungen. Auf dem Gerät sind zuerst Registerdruck, aktive Waves, Zeit für das vollständige QKV-Intervall und Kosten pro korrekter Antwort zu prüfen.
- Der [Archivabgleich](../verification/test72/verify_archive.py) prüfte die erneut geladene ZIP-Datei und alle 335 Einträge. 330 unverändert gegenüber Test71, darunter alle 57 Dateien im Lizenzordner. Die alte Starterdatei, ein altes HIP-Archiv und gezielt abweichende Server- und GPU-Quellen wurden verworfen. Das Entpacken in einen frischen Unicode-Pfad gelang. Die statische Prüfung umfasst 4334 lokale Importbindungen in 23 x64-Dateien. Dynamische Auflösung, Gerätetreiber und Studio-Start beim Anwender bleiben offen.
- Das Paket enthält keine Modellgewichte. Die Test64-Kontrolle bleibt eine interne Bauabhängigkeit. Die Laufzeitdateien von DS41 und dessen Router sind ausgeschlossen. Vorhandene Lizenznachweise bleiben erhalten. Die internen Build-Artefakte haben eine kürzere Aufbewahrung als das fertige Archiv. Nach Ablauf sind neue native Läufe und neu geprüfte Bindungen nötig.

## Auswertung im Repository

```sh
python verification/test72/field72.py studio.log
python verification/test72/gpu72.py studio.log
python verification/test72/series72.py A.log B.log B2.log A2.log A3.log B3.log
```

Der [Hostprüfer](../verification/test72/field72.py) trennt Kalibrierung, Diagnose, Schattenläufe, Beobachter und Ausschlüsse. Ein Schritt umfasst das bestätigte Präfix plus die weitere Entscheidung. Die Zahl versandter Folgetokens stammt unabhängig aus dem Stream. Die Kostenregler verwenden die Bänder ab 0, 16.384, 65.536 und 131.072 Positionen.

Die [GPU-Auswertung](../verification/test72/gpu72.py) verwendet für den Verlauf Bänder von 32.768 Positionen. Nur eindeutige Zeitfenster mit passender Stichprobe, gültigen Summen und abgeschlossenen Anfragen werden verwendet. Die Daten in `path_subsets_us` sind bereits in den Graphzeiten enthalten. Marker bei Zweierpotenzen liefern keine Gesamtzahlen für Replay. Der Zähler `head` ist vom Hostabruf getrennt. Zeitanteile in Check, nicht zugeordnete Graphen und fehlende Tiefen separat behandeln. Das Zeitfenster der Schutzprüfung beginnt erst nach Übergabe der Zielrechnung.

Der [Serienvergleich](../verification/test72/series72.py) verwendet drei wechselnde Paare als erste Orientierung. Die beiden gemeinsam vererbten Studio-Optionen für MMB und Q6 bleiben von Starts ohne diese Vorgaben getrennt. Diagnose, Driften und Kalibrierungen prüfen. Ein Signal für die Auswahl im Log genügt nicht für eine Leistungsfreigabe. Zusätzlich gleiche Eingaben, tatsächliche Gerätearbeit, Folgezustand, Ausgabequalität, Laufzeit bis zur korrekten Aufgabe und Ressourcenverbrauch belegen. Bei überlappender Streuung nachmessen. [Gesamtprotokoll](BENCHMARK_PROTOCOL.md).

### Was die Ladeparameter belegen

Die [ursprüngliche Parserdefinition](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/common/arg.cpp) trennt `none` und `dio`. Im [Modelllader](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/src/llama-model-loader.cpp) aktiviert `none` weder reguläres mmap noch die Direct-IO-Option. Unter Windows ruft der [normale Dateileser](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/src/llama-mmap.cpp) für Rohdaten `ReadFile` auf. Separate Leser für einzelne Tensoren haben eigene Voraussetzungen und Rückfälle. Im Test71-Feldlauf stehen zwei Meldungen über geladene Tensoren mit `load_mode = none`. Aus dem Log lässt sich kein Betrieb ohne Dateicache ableiten.

Bei doppelter Übergabe akzeptiert der deskriptive Serienvergleich nur zwei übereinstimmende Tensorladungen mit `none` und gleiche Optionszahlen über alle Läufe. Der zweite Prozessmarker muss bei aktivem Tracking übereinstimmen. Fehlende, abweichende oder dreifache Bestätigungen sind in diesem Fall Sperrgründe. Der Test mit den echten Test71-Daten und einem simulierten Test72-Base-Kopf erkannte neun auswertbare Antworten und zwei Kalibrierungen. Das ist eine Prüferprobe mit historischen Daten.
