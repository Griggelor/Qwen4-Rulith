# Test71 · Nano auf der Radeon 8060S

**[Test71-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51607251054/artifacts/17777181926)** · [Start in Studio](START_HERE.md) · [Prüfsummen](PORTABLE.md) · [Roadmap](ROADMAP.md) · [49 Aufgaben](COVERAGE71.md) · [Auswertung](../verification/test71/measurement.md)

**Der wichtigste reproduzierbare Fortschritt liegt beim Wörterbuch.** In einem künstlichen Verlauf zwang eine einzelne Abweichung Test70 immer wieder zur Prüfung derselben ungeeigneten Fortsetzung. Test71 erkennt genau diese Stelle wieder, wenn die Korrektur des Zielmodells tatsächlich in der Ausgabe angekommen ist. In der Windows-Probe waren dadurch 12 statt 36 direkte Prüfungen nötig. Wie häufig derselbe Fall im echten Chat auftritt, ist offen.

## Ein Testlauf für die erste Diagnose

Den Server frisch starten, das neue `hip` wählen und das bisherige Modell, den separaten Q8_0-Kopf und den Bildprojektor beibehalten. Batch und Microbatch je 2.048, ein Slot, positive Temperatur, automatischer Seed, probabilistischer MTP-Entwurf mit höchstens drei Tokens. Im gleichen Prozess den kurzen Chat mit vorformulierter Antwort, eine Folgerunde, den langen Werkzeugverlauf und die neun Bilder plus spätere Ergänzung prüfen. Für den Vergleich der beiden Textreste ist eine Wiederholung derselben Geometrie ohne Präfixtreffer hilfreich. Das Serverlog vom Modellstart bis zur letzten Antwort sichern.

Im Log sollte `Q4R_TEST63 build=54f5b154…` stehen. Der Starter fordert die Versuche mit folgender Zeile an.

```text
Q4R_TEST71 profile=Fast requested=1 base=0 active=1 p1=1 p2=1 decode=1 copy=1 rank=1 pair=1 track=1
```

Explizite Vorgaben bleiben vorrangig. Der Profilmarker allein belegt keine Ausführung. Ein alter Prozess, ein fremdes Modell, die Geometrie oder die Auswahl eines anderen Rechenwegs können einzelne Änderungen ausschließen. Die vollständige Diagnose unterscheidet Einreihung, Aufnahme, Replay, passende Zeitintervalle und bestätigte Vergleiche.

## Acht Änderungen

| Bereich | Was der Code tut | Beleg im Log |
|---|---|---|
| 1 · [Direkte QKV-Ausgabe](../verification/test71/prefill71.md) | Schreibt FP32-Fragmente direkt aus der BF16-Rechnung. Auch nicht durch 512 teilbare Blöcke können den Pfad verwenden. | `Q4R_P171`, bei Rückfall `Q4R_P170`, in Check `Q4R_BITS71` |
| 2 · [Experten im Prefill](../verification/test71/experts71.md) | Verarbeitet alle Listeneinträge mit kleinerem Gitter und berechnet die W1-Aktivierung nur für belegte Zeilen. | `Q4R_P271`, `Q4R_CHECK67 route=paired` |
| 3 · [W1 und W2 bei der Zielprüfung](../verification/test71/decode71.md) | Eine Wave32 bearbeitet zwei Ausgabezeilen und nutzt bereits geladene Aktivierungen erneut. | `Q4R_DECODE71`, in Check sowohl `Q4R_COMPARE71` als auch `Q4R_CHECK67` je Richtung |
| 4 · [Bestätigte Korrekturen](../verification/test71/copy71.md) | Gleiche Fehlstelle bei einem exakten Suffix von acht Tokens erkennen. Eine andere bestätigte Fortsetzung suchen, die Kopie kürzen oder sie auslassen. | `Q4R_COPY71`, Ertrag über `DICT66`, `MIX67` und `ROUND68` |
| 5 · [Dichte Draft-Zeilen](../verification/test71/rank71.md) | Gruppen mit 16 oder 32 Werten prüfen und nur eindeutig irrelevante Gruppen überspringen. Der normale Rückfall für unsichere Rangfolgen bleibt erhalten. | `Q4R_RANK71`, `Q4R_D270` und `Q4R_DIST70` |
| 6 · [Beobachter](../verification/test71/host71.py) | Aus dem ersten bereits bestätigten Übergang einer Runde lernen. Bei einem Kandidaten die Anpassung überspringen. | `Q4R_PAIR71` und `Q4R_JIT69` einschließlich ausschließlich vom Beobachter erzielter Treffer |
| 7 · [Zeitanteile](../verification/test71/measurement.md) | Vorlauf, Zielaufruf und Nachprüfung pro Quelle und Breite messen. Entwurfszeiten bis zum regulären Statistikaufruf ergänzen. | `Q4R_TRACK71`, `Q4R_DIST71`, `Q4R_SAMPLE71` |
| 8 · [Auswertung](../verification/test71/field71.py) | Präfixlängen, Zeit je bestätigtem Schritt und Abdeckung abgleichen. [Messpaare](../verification/test71/series71.py) nach gleicher Geometrie und Tiefe trennen. | Abgebrochene Antworten, Teilmessungen und Check-Zeiten separat behandeln |

## Was die Tests zeigen

| Windows-CPU-Probe | Test70 | Test71 |
|---|---:|---:|
| Unveränderte bekannte Folge | 52/52 bestätigt, 11 direkte Prüfungen | 52/52 bestätigt, 11 direkte Prüfungen |
| Folge mit Störung | 27/177 bestätigt, 36 direkte Prüfungen | 50/60 bestätigt, 12 direkte Prüfungen |
| Zustandsreparaturen in beiden Fällen | 0 | 0 |
| Auswertbare JIT-Prognosen in zwölf gleichen Teilprozessen | 436 | 610 |
| Zusätzliche Treffer in diesen Prozessen | 0 | 0 |

Im Störfall wurden zwei Korrekturen gespeichert und fünf Vorschläge umgeleitet. Die zwölf direkten Prüfungen decken den Kopieranteil ab. Am Ende bleibt eine Einzelziehung. Der Vergleich misst die Mechanik. Er liefert keine Durchsatzprognose für das reale Modell.

- **Windows-HTTP PASS** mit [15 Prozessen und 161 Anfragen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51605219993). Alle 1.493 gemessenen Runden haben passende Phasen und Längenzähler. 27 kompakte Strix-Verteilungen einschließlich RNG geprüft. Die zusätzlichen Statistikmeldungen erklären die höhere Zahl sichtbarer Vergleiche. 875 zusätzliche Übergänge, fünf übersprungene Einzelkandidaten, keine Solverabbrüche. Die Testform und das kleine CPU-Modell sind vom Nutzpaket getrennt. [Aggregierte Test71-Daten](../verification/test71/synthetic.json) und [Vergleich](../verification/test70/synthetic.json).
- **CPU und UBSan PASS** für 3.585 QKV-Gitter, alle 4.080 Expertengrößen von 17 bis 4.096, die Speicherübergaben im simulierten MMQ-Wrapper, 3.579.904 Eingaben vor der Wave-Reduktion, alle fünf Ablehnungspositionen und 100 zusätzliche Wörterbuchkombinationen. 4.280 D2-Vergleiche je geprüftem Befehlssatz. 3.096 Vorschlagszeilen mit Originalroutinen, darunter 1.032 Ziehungen mit 131 Annahmen und 901 Ablehnungen.
- **Native Builds PASS** für [Launcher](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51603666872), [Server](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51605220205) und [HIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51603428645). Die [statische Kontrolle](../verification/test71/gfx1151.md) belegt zehn zusätzliche Wave32-Varianten und die vorgesehenen BF16-WMMA-, Integer-WMMA- und Dot4-Instruktionen. Der höhere Registerbedarf der paarweisen W2-Ausgabe kann einen Teil der Einsparung kosten.
- **Paketprüfung PASS** im [Windows-Prüflauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51607251054). Die Programme des Pakets werden gegen synthetische Bild-, Overflow-, Template-, Werkzeug-, Cache-, Rücknahme- und Ausgabeproben geprüft. Der bisherige MTMD-Bildpfad mit BF16-Operanden und FP32-Akkumulation bleibt erhalten. Zwei vom Compiler dekorierte lokale Namen in der gemeinsamen Bibliothek sind verschoben. Die alten Namen stehen im Test70-Manifest. Die Prüfung erwartet dort genau einen historischen Eintrag je Name und findet keine anderen binären Verbraucher. Die Liste der Änderungen steht in den [Serverdaten](../verification/test71/server.json).
- **NOT_RUN** für reale Radeon-Ausführung, numerische Geräteparität, Studio am Zielsystem, echte Bilder, Flash-Next mit Anwenderdaten und die Geschwindigkeit von Test71. Es gibt bisher keinen gerätegestützten Grund, die Modellquantisierung, das Sampling, die Standardbreite oder den aktiven Entwurf zu wechseln.

## Kontrolle und Rückkehr

Für die erste Diagnose reicht Fast. Falls ein numerischer Vergleich nötig wird, den Prozess beenden und den äußeren Ordner exakt `Test71-Check` nennen. Check deaktiviert Graphen und vergleicht auf zugelassenen Wegen mit den Referenzen. Bei Abweichungen bricht die Prüfung ab. Die Check-Zeiten sind für die Leistung ungeeignet.

Der Ordnername `Test71-Base` startet die Test70-Profilvorgaben innerhalb derselben neuen Binärdateien. Ein explizit gesetztes `Q4R_RADEON67` überschreibt die Ordnerwahl. Wer exakt die vorherigen Binärdateien benötigt, kann weiterhin das [Test70-Original](https://github.com/Griggelor/Qwen4-Rulith/tree/test70-strix) auswählen. Weder Modelle noch bestehende Studio-Installationen wurden geändert.
