# Bestehende Erweiterungen in der Echtzeitsteuerung erhalten

20. Dezember 2026 · [Roadmap](ROADMAP.md) · [Test45 bedienen](TEST45.md) · [Prüfprotokoll](BENCHMARK_PROTOCOL.md)

**Historischer Befund für Test45.** Der [aktuelle Abarbeitungsstand](ROADMAP.md) trennt Quelländerungen, CPU-Nachweise und noch offene Modellprüfungen. Test45 kann bei passenden Textanfragen ältere Funktionen umgehen, obwohl sie beim Start als verfügbar erscheinen. Dieser Eintrag beschreibt den ausgelieferten [Quellstand 9de1ae4](https://github.com/Griggelor/Qwen4-Rulith/tree/9de1ae4bbdbe1aaf3dbe87601fbc737f3489ff44) und die geforderten Änderungen. Das bestehende Paket bleibt unverändert.

## 1 · Gekoppelte Kopiertiefe wiederherstellen

**Bestätigter Fehler bei aktiver Echtzeitsteuerung.** Laut [Test43](TEST43_COPY.md) wählt `Q4R_COPY43=0` die ältere, an die Modellgrenze gekoppelte Suche. In Test45 hängt die Freigabe des gesamten Wörterbuchs von `q4r_copy43::setting()>0` ab. Der Wert null sperrt so auch exakte Treffer, Lexikon und Phrasen. Beim Flash-Dualversuch fließt dieselbe Null in die maximale Kopierlänge ein.

Die [Serveränderung](../research/test45/engine.patch) enthält die Zuweisungen an `rt.dictionary`, `base.copy42.limit` und `base.independent43`. Die [Suchroutine](../research/test45/realtime45.h) verlässt die Suche bei ausgeschaltetem Wörterbuch oder fehlendem Platz vor dem ersten Indexzugriff.

### Nachweis am gebauten Quellstand

Alle 100 Dateien des [Prüfinventars](../research/test45/expected.json) stimmten per SHA-256 überein. Für die isolierte C++17-Prüfung wurden die originalen Funktionen `q4r_env_state` und `q4r_feature_on`, die Zuweisung von `dict45` und `rt.dictionary` sowie die Header `copy42.h` und `copy43.h` verwendet. Annahme war eine bereits für Test45 zugelassene Muse-Anfrage. Jede Zeile lief wegen der statischen Konfiguration in einem eigenen Prozess. Alle übrigen Q4R-Schalter waren ungesetzt.

| Einzige Einstellung | Test42-Limit | Test43-Limit | Wörterbuch in Test45 | Erwartetes Verhalten |
| --- | ---: | ---: | --- | --- |
| Standard | 7 | 7 | an | Unabhängige Grenze möglich |
| `Q4R_COPY43=0` | 7 | 0 | aus | Gekoppelte Suche erhalten |
| `Q4R_COPY43_MAX=8` | 7 | 0 | aus | Ungültige Entkopplung, gekoppelte Suche erhalten |
| `Q4R_COPY42=0` | 0 | 0 | aus | Frühere kurze Suche dort erhalten, wo der alte Pfad sie zulässt |
| `Q4R_LOOKUP32=0` | 7 | 0 | aus | Gesamte Suche aus |
| `Q4R_COPY43_MAX=3` | 7 | 3 | an | Eigene Obergrenze drei |

Die Zahlen sind Konfigurationswerte. Sie belegen keine verifizierte Kopie oder GPU-Leistung. Der Vergleich mit `Q4R_COPY43=0` ist im aktuellen Echtzeitmodus als Messung der gekoppelten Suche unbrauchbar. Eine feste Obergrenze drei bildet die dynamische Kopplung bei kleineren Modellgrenzen ebenfalls nicht ab.

**Aufgabe.** Die Freigabe der Suche, die Wahl zwischen kurzer, gekoppelter oder unabhängiger Kopie und das verfügbare Budget getrennt berechnen. Explizite Abschaltungen bleiben wirksam. Für den älteren Einzelpfad kann bis zur Korrektur `Q4R_REALTIME45=0` verwendet werden, sofern er das Modell und die Anfrage unterstützt. Dieser Wechsel ändert auch die Regelung und eignet sich daher nur als Referenz.

## 2 · Bisherige Funktionen einzeln nachweisen

Die folgenden Punkte sind anhand der Verzweigungen im Server belegt. Ob die neue Regelung im jeweiligen Anwendungsfall langsamer ist, muss gemessen werden. Ein älterer Regler darf als Vergleich wählbar bleiben, ohne dass zwei Regler gleichzeitig dieselbe Runde steuern.

| Offener Punkt | Was Test45 verändert | Kriterium für den Abschluss |
| --- | --- | --- |
| [Modellpausen](TEST43_PAUSE.md) bei Muse und Nano | `eligible43` verlangt `!routed45`. Die neue Wahl des Zielmodells allein hat andere Auslöser als die frühere Pause. | Bei passendem Sampling höchstens zwei Erfolge an Position eins in acht Modellrunden erzeugen. Danach 16 Gelegenheiten ohne Kopie auslassen und wieder anfahren. Kopien bleiben verfügbar und verbrauchen keine Pause. Den Schalter sowie die alternative zeitbasierte Wahl getrennt prüfen. |
| MTP bei Flash und Nano | Beim Start von `rt.enabled` werden `enabled30` und `fit_allowed32` zurückgesetzt. Der alte Pfad für die positionsabhängige Anpassung wird umgangen. | Frühere Anpassung und Zeitsteuerung einzeln und zusammen prüfen. Nur bestätigte Modellrunden dürfen die Modellstatistik aktualisieren. Explizite Skalierung, fester Sampling-Seed und nicht unterstützte Sampler behalten ihre Einschränkungen. |
| Muse-Tiefenwahl | `adapt39` verlangt `!routed45`. Damit entfällt die bisherige Auswahl über `Q4R_MUSE39_ADAPT` und `Q4R_DRAFT42` in diesen Runden. | Bisherige Wahl und neue Zeitregelung bei Tiefen 1, 2, 3 und 4 vergleichen. Anforderung, wirksames Maximum und tatsächlich angebotene Tiefe ausweisen. |
| Nano-Fortsetzungen | Die neue Einzelwahl umgeht die alte Auswahl mit `q4r_single_reset`. Die neue Kostenstatistik beginnt pro Anfrage neu. | Die bestehende vorsichtige Übernahme von Zeitwerten aus Test38 bei sauber angehängtem Präfix prüfen. Bei Bearbeitung, Slotwechsel, Restore oder anderer Konfiguration zurücksetzen. Keine Ausgabe- oder Akzeptanzhistorie übernehmen. |
| Wörterbuch und Schalter | Test45 berechnet die Zulassung von Index, zweitem Suffix, Lexikon und Phrasen erneut. Das ältere Lernen pro Trefferklasse wird bei aktiver neuer Steuerung übersprungen. | Modellschalter und globale Schalter in Kombination prüfen. `Q4R_EXACT_ONLY44=1` lässt nur exakte Treffer zu. `Q4R_ADVANCED45=0` entfernt nur die drei Zusatzverfahren. Im Beobachtungsmodus darf kein Kandidat in die Zielprüfung gelangen. |
| [TLAR-Vergleich](TEST40_TLAR.md) und Messwerte | Die bisherige Tokenaufnahme kann weiterlaufen. Die bisherigen Suchaufrufe liegen in den umgangenen MTP- und Muse-Zweigen. `rounds36.on` wird zugunsten von `Q4R_ROUTE45` abgeschaltet. | Bei einem kontrollierten Fehlschlag aller freigegebenen Quellen die vier TLAR-Varianten rein beobachtend auswerten. Sperrintervalle respektieren. Tatsächliche Suchaufrufe, Vollständigkeit und Kosten belegen. Alte und neue Rundenstatistiken abgleichen, ohne doppelt zu zählen. |

## 3 · Kopien bei Modellgrenze drei

**Bisherige Zusagen schützen.** Für passende Einzelanfragen gelten die [Test43-Voraussetzungen](TEST43_COPY.md). Bei Flash Next mit MTP und Sampling sowie bei Muse mit DFlash2 und Greedy oder Sampling sind bis zu sieben exakte Vorschläge vorgesehen. Nano mit internem MTP und Sampling erlaubt bis zu fünf. Die erreichbare Breite hängt von Ausgabeplätzen, Batch, Microbatch, Restkontext und Rücknahmefenster beider Kontexte ab. Bei vollständiger Wiederherstellung gilt weiterhin höchstens drei. Ein Nullbudget sperrt die Vorschläge.

**Neue Fälle getrennt entwickeln.** Für Greedy-MTP begrenzt Test45 die Kopierbreite zusätzlich auf die Modellgrenze. Der [Flash-DFlash2-Einzelpfad](FLASH45.md) unter Echtzeitsteuerung und der [Dualversuch](DUAL45.md) begrenzen die Verifikation auf drei Vorschläge. Diese Kombinationen lagen außerhalb der früheren Zusage für Flash-MTP mit Sampling. Prüfen, ob längere exakte Kopien unabhängig von der Modellrechnung sicher möglich sind. Bis zur erfolgreichen Prüfung bleiben die Schutzgrenzen bestehen. Die acht internen DFlash-Zeilen sind keine acht verifizierten Zieltokens.

**Abnahme.** Einen wiederholten Text mit mindestens 24 identischen Tokens und bestätigter Fortsetzung verwenden. Bei genügend Platz die tatsächlich geprüften Positionen ab vier bis zur jeweiligen Grenze zeigen. Für sieben ist eine erneute, vollständig bestätigte Fortsetzung einschließlich des zusätzlichen Ziel-Tokens nötig. Eine Reservierung allein zählt nicht. Volltreffer, Teiltreffer, erste Abweichung, Abbruch, Wiederaufnahme und erneute Verarbeitung nach Rücknahme prüfen. Medien- und Steuergrenzen dürfen nie überquert werden.

## 4 · Prüfung vor dem nächsten Standardwechsel

- [x] Die sechs Schalterfälle aus Abschnitt 1 als automatischen Test gegen die echte Serverentscheidung aufnehmen. Die [synthetischen Tests](../verification/test46/controls.py) liefen mit Muse.
- [ ] Zusätzlich für alle Familien die Freigaben, `Q4R_PROFILE=0`, die Minimalbreite, feste Seeds und Nullbudgets prüfen. Jeder Fall startet mit frischer Konfiguration.
- [ ] Pro unterstützter Kombination die ältere Einzelsteuerung, den unveränderten Test45-Bau und den neuen Kandidaten vergleichen. Den Flash-Dualversuch gesondert prüfen. Jeweils die angeforderte Einstellung, aktive Quelle, Sperrgrund, angebotene und angenommene Positionen protokollieren. Eine Startmeldung allein genügt nicht.
- [x] Synthetische Greedy-Serverläufe mit direkter Zielausgabe vergleichen. Die [Originalarchive](TEST50.md) lieferten in den geprüften Fällen dieselben Tokens.
- [ ] Bei Sampling die vollständige Kette einschließlich Verifikation, Ablehnung, Rücknahme und Verteilung gesondert prüfen. Kopien, direkte Zielschritte, Modellrunden und Wiederholungen getrennt zählen.
- [ ] Auf gfx1151 die [Modellversuche](ROADMAP.md) mit denselben Gewichten, Kontexten und Eingaben durchführen. Gesamtantwortzeit, Prefill, Decode, Suchzeit, Arbeitssatz und tatsächlichen HIP-Aufruf erfassen. Mindestens drei wechselnde Durchgänge je Variante mit Median und Streuung dokumentieren.
- [ ] Vor dem Wechsel der Voreinstellung je Modell festhalten, welche Funktion erhalten, gleichwertig ersetzt oder ausdrücklich eingeschränkt wurde. Bei fehlender Gleichheit, unerklärtem Wegfall oder unklarem Nettogewinn den bewährten Pfad verfügbar lassen und den neuen Versuch separat schaltbar halten.

**Nachweisstand ab Test46.** Der bestätigte Schalterfehler ist im Kandidaten korrigiert und gegen den isolierten Server geprüft. Die [Umsetzung](TEST48.md), die [Hostkontrollen](../verification/analysis49/README.md) und die [Chronik](STATUS.md) unterscheiden Teilnachweise und fehlende Gerätequalifikation. Die historischen Aussagen oben gelten für das unveränderte Paket Test45.
