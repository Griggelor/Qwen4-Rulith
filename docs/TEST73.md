# Test73 · Nano auf der Radeon 8060S

[Start in Studio](START_HERE.md) · [Archiv und Prüfsumme](PORTABLE.md) · [Messprotokoll](BENCHMARK_PROTOCOL.md) · [Roadmap](ROADMAP.md) · [49 Aufgaben](COVERAGE73.md)

**Ziel.** Die häufigen Zielaufrufe mit zwei bis vier Zeilen verbilligen und bei kurzen Texttreffern weniger nutzlose Vorschläge prüfen. Für Test72 lag noch kein neuer Geräteversuch vor. Grundlage bleiben der [Test71-Feldlauf](FIELD71.md), der [Test72-Gerätecode](../verification/test72/gfx1151.md) und die gemessene geringe Abdeckung in der bisherigen CPU-Probe. Die neuen Wege sind experimentell.

## Was Fast ändert

| Bereich | Änderung | Woran die Ausführung erkennbar ist |
|---|---|---|
| G1 | [QKV](../verification/test73/gdp73.md) verarbeitet weiterhin zwei Nachbarzeilen je Wave32. Die Schleife über die Q8-Blöcke verwendet den Unroll-Faktor eins statt zwei. | `Q4R_GDP73` beim Einreihen. Zugeordnete Intervalle unter `Q4R_SAMPLE73 path=gdp73` getrennt nach direct, capture und replay. |
| R1 | [Kurze Kopien](../verification/test73/copy73.md) mit 4–7 übereinstimmenden Tokens vergleichen zwei, drei und fünf Vorschläge. Der früheste reguläre Vergleich liegt bei Gelegenheit 11 im selben Band. | `Q4R_COPY73` meldet gültige Entscheidungen, Proben, reguläre Vergleiche und geänderte Längen. `Q4R_COPY72_ARM` liefert die gemessene Zeit und die tatsächlich erreichten Präfixe. |
| L2 | [MTP-Breite](../verification/test73/width73.md) vergleicht bei unvollständiger Datenlage zwei hinreichend oft geprüfte Breiten. Bei vollständigen Daten bleibt Test72 zuständig. | `Q4R_MTP73` trennt Paarvergleiche, Vorschläge, überstimmte und bestätigte Entscheidungen sowie die unmittelbar belegte reine MTP-Runde. |

Die Vorschlagswahl kann den weiteren Zufallsverlauf verändern. Zielprüfung, Ziehung und Korrektur bei Ablehnung bleiben erhalten. Die Länge starker Treffer ab acht Tokens, die ursprünglichen Grenzprüfungen, Rücknahme, Bildpfad BF16 mit FP32-Summen, Experten, kompletter Entwurfskopf und direkte Lesevorgaben bleiben unverändert. Kein Eingriff in Flash Next oder die installierte Engine. Das optionale 2.048er-Gitter bleibt eine Kontrolle. Kein größerer Batch, kein früher Router und keine neue approximative Auswahl im Zielmodell.

## Eine Installation, getrennte Vergleiche

Studio und Server vor einem Wechsel schließen. Nur den übergeordneten Ordner mit `hip` und `.kpack` umbenennen und `hip` neu wählen. Die Namen gelten exakt. Eine ausdrückliche Umgebungswahl hat Vorrang. Vor der Auswertung Profil, angeforderte Optionen, geerbte Einstellungen und tatsächlich belegte Pfade kontrollieren.

| Äußerer Ordner | Zweck |
|---|---|
| Üblicher Entpackname | Test73 Fast mit allen drei Versuchen |
| `Test73-Base` | Test72 Fast im selben Build |
| `Test73-QKV72` | Nur die QKV-Schleife auf Test72 zurückstellen |
| `Test73-Copy72` | Nur die frühere Kopierwahl nutzen |
| `Test73-MTP72` | Nur die bisherige MTP-Wahl nutzen |
| `Test72-Base` | Test71 Fast im selben Build |
| `Test73-Grid` | Geändertes Expertengitter nur bei vollen 2.048 Zeilen |
| `Test73-NoDict` | Wörterbuch und daran gebundene Regler aus |
| `Test73-MTP1`, `Test73-MTP2`, `Test73-MTP3` | Breite fest einstellen. Dies deaktiviert auch adaptive Kopierregeln. |
| `Test73-Check` | Graphen aus, Referenzprodukte und weitere Prüfungen. Keine Zeitwertung. |
| `Test73-Control` | Ältere breite Kontrollkonfiguration. Mehrere Wege ändern sich. |

`Q4R_TEST73=0` sperrt die neuen Vorgaben. Die Einzelschalter heißen `Q4R_GDP73`, `Q4R_COPY73` und `Q4R_MTP73`. Das explizite Überschreiben kann `requested=0` bewirken. Die definierten Kontrollordner vermeiden eine unbeabsichtigte Mischung. Bei einer Abweichung im Check oder fehlerhaftem Inhalt Prozess beenden und die vorherige funktionierende Installation nutzen. Eine Prozesssperre im Check gilt nicht nach einem Neustart.

## Welche Aussagen die Tests erlauben

- [Host und Kernel](../verification/test73/gdp73.md). Die CPU-Simulation stimmt an 152.064 Positionen bitweise mit GDP70 überein. Alle acht Kombinationen aus Erfolg und Abweichung wurden geprüft, einschließlich des Folgeaufrufs im simulierten Host. Die [Analyse des Gerätecodes](../verification/test73/gfx1151.md) ergibt für 2/3/4 Tokens einen Rückgang von 37/49/62 auf 26/33/39 Vektorregister. Die Metadaten melden keine Auslagerungen. Aktive Waves, Speicherverkehr, Gerätesynchronisation und Laufzeit bleiben offen.
- [Windows mit kleinen CPU-Modellen](../verification/test73/probe73.md). 161 bisherige Anfragen plus zwei zusätzliche Aufgaben. Die unabhängige Nachrechnung bestätigt alle 42 zulässigen Kopierentscheidungen, darunter vier Proben und drei reguläre Änderungen. Der erste reine MTP-Versuch hat 32 gültige Beobachtungen und keinen Paarvergleich. Die [gezielte Mischserie](../verification/test73/sparse73.json) lieferte 24 Paarvergleiche in sechs Anfragen, ohne Wechselvorschlag. Die Umwahl selbst ist bisher nur mit vorgegebenen Kosten belegt.
- [Neun Einstellungen](../verification/test73/matrix73.json). Alle 18 Antworten treffen dieselbe vorgegebene Folge. Bei der zweiten Aufgabe wurden 117 Wörterbuchtokens mit Fast und 118 bei Test72-Regeln angeboten. Die feste MTP-Breite ergab je 216. Diese Zahlen sind arbeitslastabhängig. Das Modell hat absichtlich vereinfachte Residualupdates und eignet sich nicht für einen Nachweis kompletter Zustandsparität.
- [Starter](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51649153302). 100 Profilprüfungen auf der bisherigen Testumgebung. Die Paketprüfung wiederholt die Startertests mit der ausgelieferten Kombination. Die isolierten CPU-Server mit geänderten Formgrenzen sind vom Export ausgeschlossen.
- [Paket](PORTABLE.md). Die Windows-Prüfungen und der unabhängige Abgleich des Downloads bestanden. Defender und ClamAV meldeten keinen Fund. 330 von 335 Dateien sind bytegleich mit Test72, einschließlich `llama-common.dll`, `mtmd.dll`, der Laufzeitbibliotheken und beider Kpack-Dateien. Die fünf Änderungen betreffen Starter, Serverimplementierung, HIP-Modul, Manifest und Starthinweise. Keine Gewichte oder privaten Logs im Paket.

## Nächster Gerätelauf

Für die erste Diagnose genügt ein [durchgehendes Fast-Log](START_HERE.md). Die [Einzelauswertung und Zeitvergleiche](../verification/test73/field73.md) und die [GPU-Zuordnung](../verification/test73/gpu73.md) sind getrennt. Alle 43 Tests der Auswerter bestanden nach Bindung an den Server-Commit. Einschließlich unvollständiger und falscher Protokolle gilt weiterhin, dass ein registrierter Pfad weder numerische Gleichheit noch bessere Antwortzeit belegt.

Vor Übernahme jede Form im Check gegen die drei unabhängigen Projektionen, GDP70 und GDP72 prüfen. Danach identische Aufgaben auf demselben Gerät paarweise wiederholen. Korrekte Werkzeugeffekte durch Rücklesen, Bilder, Anschlussantwort, Abbruch und Wiederanlauf prüfen. Graphaufnahme und Wiederverwendung auseinanderhalten. Bei zu wenigen Entscheidungen den Nutzen des jeweiligen Reglers als offen markieren. Die Zusatzkosten aller Proben gehören zur Antwortzeit.
