# Flash Next · 129 Antworten im Agentenlauf

20. Dezember 2026 · [Roadmap](ROADMAP.md) · [Kopiergrenzen](TEST43_COPY.md) · [Auswertung](../verification/analysis44/README.md)

**Ergebnis.** Das Wörterbuch lieferte 9.571 bestätigte Tokens, davon 7.907 durch exakte Textkopien. Alle 129 Antworten enthalten bestätigte Wörterbuchvorschläge. Für diese Arbeitslast lohnt sich zuerst der Vergleich des Decodes mit und ohne exakte Kopien. Rund 90 % der erfassten Zeit für Prefill und Decode entfielen auf die Ausgabe.

**Zuordnung.** Ein Studio-Prozess unter Windows, Einzelanfragen, Flash Next mit passendem MTP, Ziel-KV Q8_0, Draft-KV F16, Kontext 262.144, Ziel-Batch und Microbatch 8.192, Draft-Microbatch 2.048. Build-Kennung `a789d30`. Die 129 Meldungen `Q4R_COPY42` zeigen jeweils `active=1 cap=3 wide=0`. Es fehlen `Q4R_COPY43`-Nachweise. Die Beobachtung entspricht der gekoppelten Grenze aus Test42. Die genaue Paketversion bleibt offen. Dieser Lauf qualifiziert weder die Test43-Entkopplung noch eine Test44-Engine.

## Zeit und Kontext

| Messung | Ergebnis |
| --- | ---: |
| Abgeschlossene Antworten ohne Kürzung | 129 |
| Höchster Endkontext | 152.666 Tokens |
| Neu ausgewertete Eingabe inklusive Wiederholungen | 97.664 Tokens in 195,426 s |
| Erster kalter Prompt | 8.841 Tokens in 7,177 s, 1.231,93 Token/s |
| Ausgabe einschließlich der ersten Tokens | 74.174 Tokens |
| Decode ab dem zweiten Token jeder Antwort | 74.045 Tokens in 1.766,711 s, **41,91 Token/s** |
| Verifikationsrunden | 29.090 mit 60,73 ms und 2,545 Tokens je Runde |
| Bild-Decodierungen im Prefill | 21 Ereignisse in 20 Anfragen, 58,435 s |
| Anfragen mit wiederverwendetem Präfix | 128 |

Die Summe der Modellzeiten beträgt 32 min 42 s. Der Server lief rund 128 min 31 s. Zwischen dem Ende der 64. Antwort und dem nächsten Auftrag lagen rund 81 min 36 s ohne aktiven Slot. Die Ursache der Pause ist unbekannt. Die Bildzeiten sind im Prefill enthalten. Die über alle Aufträge gewichteten 499,75 Token/s beim Prefill vermischen kurze Ergänzungen, Bilder und längere Texte.

| Endkontext in Tokens | Antworten | Decode-Token/s | Angenommene Vorschläge | Wörterbuchanteil am Decode |
| --- | ---: | ---: | ---: | ---: |
| unter 32.768 | 12 | 53,75 | 76,26 % | 9,87 % |
| 32.768–65.535 | 23 | 48,10 | 70,02 % | 7,63 % |
| 65.536–98.303 | 28 | 41,09 | 67,05 % | 14,28 % |
| 98.304–131.071 | 39 | 38,90 | 66,38 % | 15,19 % |
| ab 131.072 | 27 | 37,60 | 64,46 % | 16,26 % |

Die Gruppen verwenden den belegten Kontext am Antwortende. Der Durchsatz ist die Summe der zeitlich gezählten Tokens geteilt durch die Summe der Sekunden. Inhalte und Bilder variieren. Die Tabelle isoliert den Effekt der Kontextlänge nicht.

## Beitrag der Vorschlagsquellen

| Quelle | Runden | Vorgeschlagen | Bestätigt | Annahme |
| --- | ---: | ---: | ---: | ---: |
| MTP | 24.074 | 54.276 | 35.384 | 65,19 % |
| Exakte Texte | 3.955 | 9.871 | 7.907 | 80,10 % |
| Lexikon | 986 | 2.137 | 1.588 | 74,31 % |
| Phrasen | 75 | 139 | 76 | 54,68 % |
| Gesamt | 29.090 | 66.423 | 44.955 | 67,68 % |

Die Tokenbilanz geht in jeder Antwort auf. 29.090 Ziel-Tokens plus 44.955 bestätigte Vorschläge ergeben 74.045 zeitlich gezählte Tokens. Das Wörterbuch stellt 21,29 % der bestätigten Vorschläge und 12,93 % der Decode-Tokens. Es gab 1.685 vollständig angenommene exakte Dreierkopien bei 2.355 Versuchen. Wie oft ein viertes Token gepasst hätte, wurde nicht gemessen.

Die Modellrunden verteilen sich auf Tiefe 1, 2 und 3 mit 2.992, 11.962 und 9.120 Runden. Das belegt die Anpassung der Tiefe. Die protokollierten Suchzeiten für exakte Fortsetzungen und Chat-Tabellen addieren sich auf 0,834 s. Darin fehlen unter anderem die GPU-Verifikation und mögliche Kosten zusätzlicher Reservierungen. Aus der Annahmequote allein lässt sich kein Geschwindigkeitsgewinn ableiten.

## Wiederaufnahme und offene Punkte

Bei der großen Präfixänderung waren nach dem Abgleich 89.185 Tokens gemeinsam. Der passende Checkpoint enthielt 79.565 Tokens. 18.951 Tokens wurden in 21,584 s ausgewertet. Davon liegen rechnerisch 9.620 im gemeinsamen Bereich. Ob sie sich unter den tatsächlichen Rücksetz- und Bildgrenzen einsparen lassen, braucht einen separaten Versuch. Die beiden Kontextwiederherstellungen und der Zähler für spekulative Rücknahmen erfassen verschiedene Vorgänge.

Neun zusätzliche HTTP-400-Meldungen betrafen leere Nachrichtenlisten. Nach der letzten fertigen Antwort folgten Leerlauf, Speichern von Checkpoints und Draft-Zustand und die Studio-Endmeldung `reason=killed`. Ein GPU-Absturz oder eine Auslagerung auf die SSD ist damit nicht belegt.

**Nächster Versuch.** Gleiche Eingabe, Modellgrenze und Sampling-Konfiguration bei abgeschaltetem Wörterbuch, mit exakten Treffern bis drei und mit unabhängiger Kopiertiefe vergleichen. Die [Test43-Marker](TEST43_COPY.md) für Reservierung, Grenze und tatsächliche Treffer auswerten. Bildwechsel, kurze Aufgaben, freie Texte und lange kopierbare Passagen getrennt prüfen. Rohprotokoll und Einzeldaten bleiben privat.
