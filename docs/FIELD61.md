# Test61 im Feld · 22.12.2026

[Status](STATUS.md) · [Test62-Plan](ROADMAP.md) · [Andere Strix-Projekte](STRIX62.md) · [Test60](FIELD60.md) · [Lokale Auswertung](../verification/analysis62/field.py)

**Kein belastbarer Geschwindigkeitssprung.** Der Nano-Lauf erklärt erstmals genau, weshalb die automatische MTP-Breite ausblieb. Er zeigt außerdem eine abgewiesene Folgeanfrage. Flash Next übernimmt seine Bildhistorie korrekt und bleibt bei rund 130 Sekunden für den großen Prefill. Bei Muse liegt die vergleichbare erste Antwort praktisch auf Test60-Niveau. Das sind Beobachtungen aus drei Starts mit echten Gewichten auf der 8060S.

## Messbasis

Windows x64, HIP, Ryzen AI MAX+ PRO 395, Radeon 8060S, gfx1151. Alle Starts melden [Test61 fc32449](https://github.com/Griggelor/Qwen4-Rulith/tree/fc32449e89b571897d2ba8a929ae02c1f3b5efa9) mit `enabled=1`. Ein Slot, Kontextkapazität 262.144, Batch und Microbatch je 2.048. Sampler laut Server `temp=0.600 top_k=20 top_p=0.950 min_p=0.000 presence_penalty=1.500`. Ein identischer Sampler allein macht Antworten verschiedener Länge und Inhaltsart noch nicht vergleichbar.

| Modell und Einsatz | Reguläre Enden | Frische Positionen | Prefill | Ausgaben | Decode | t/s gewichtet | Treffer / Vorschläge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Nano MXFP4, integriertes MTP, Projektor geladen | 4 | 322.639 | 668,806 s | 13.224 | 397,345 s | 33,27 | 7.544 / 17.028 |
| Flash Next EXL3 4,05 Bit, Bildhistorie | 10 | 143.155 | 156,918 s | 2.722 | 92,044 s | 29,46 | 1.269 / 1.960 |
| Muse Glimmer 1.5 INT4 Q4_K, DFlash2, Kurzchat | 3 | 8.895 | 19,127 s | 764 | 48,207 s | 15,79 | 244 / 897 |

Der erste Token jeder Antwort liegt in der Prefill-Zeit. Decode-Rate = `Σ(gen − 1) / Σ(gen_ms / 1000)`. Die 17 normalen Enden ergeben 474.689 frische Positionen, 16.710 Ausgaben, 9.057 Treffer aus 19.885 Vorschlägen in 7.519 Prüfungen. Die Serverzeiten betragen zusammen 844,850 s Prefill und 537,597 s Decode. Zusätzlich gab es einen abgebrochenen Prefill und eine abgewiesene Anfrage bei Nano. Beide sind aus den Antwortzeiten ausgeschlossen. Die Feldmessung erfasst weder die komplette Wartezeit des Nutzers noch Werkzeugdauer, Leistungsaufnahme oder Qualität pro Sekunde.

Alle 17 regulären `Q4R_END55` melden `stop=1`, `stream_through=gen`, `restores=0` und `replay=0`. Kein `Q4R_REPEAT58`. Das bestätigt die Serverzähler. Clientempfang, semantisch korrekte Antworten und vollständige Ausführung lassen sich daraus nicht ableiten.

### Zeitgewinn bei gleicher Aufgabe

Die folgenden Rechenbeispiele halten Ausgabelänge und alles außerhalb der jeweils veränderten Phase konstant. Sie zeigen, wo sich ein gleich großer relativer Fortschritt für diese Art von Nutzung stärker auswirkt. Sie sind keine Prognose.

| Abgeschlossene Antworten | Anteil Prefill an PP + TG | Ersparnis bei 20 % mehr PP-Durchsatz | Ersparnis bei 20 % mehr TG-Durchsatz |
| --- | ---: | ---: | ---: |
| Nano | 62,7 % | 111,5 s | 66,2 s |
| Flash mit Bildhistorie | 63,0 % | 26,2 s | 15,3 s |
| Muse | 28,4 % | 3,2 s | 8,0 s |

Berechnung je Phase aus der beobachteten Dauer geteilt durch sechs. Bei Flash kehrt sich der Schwerpunkt nach dem ersten Aufbau des Kontexts um. In den neun Folgeanfragen entfallen 76,8 % der erfassten Zeit auf Decode.

## Nano · Simulation und Werkzeugkette

| Antwort | Aus Cache | Frisch | Prefill s | PP t/s | Ausgaben | Decode s | TG t/s | Serverfreigabe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 36.864 | 183.158 | 440,922 | 415,40 | 6.843 | 207,363 | 33,00 | Text, 9 Werkzeuge angeboten |
| 2 | 2.048 | 124.271 | 188,972 | 657,62 | 393 | 11,023 | 35,56 | 1 von 1, 39 angeboten |
| 3 | 126.711 | 3.833 | 8,492 | 451,35 | 1.491 | 42,349 | 35,18 | 3 von 3, 39 angeboten |
| 4 | 132.034 | 11.377 | 30,420 | 374,00 | 4.497 | 136,610 | 32,91 | Text, 39 angeboten |

Der erste Startversuch mit 220.022 Promptpositionen endete vor der Ausgabe. Bei der Wiederaufnahme waren bereits 36.864 Positionen vorhanden. Beim nächsten großen Kontext mit 126.319 Positionen suchte der Server einen Checkpoint für 7.911 gemeinsame Positionen und stellte 2.048 wieder her. Mehr Checkpoints allein hätten hier bestenfalls weitere 5.863 gemeinsame Positionen erschlossen. Die drei Antworten mit 39 angebotenen Werkzeugen erreichen zusammen 33,57 t/s. Die Eingaben selbst werden nicht rekonstruiert.

**Befund zur Simulation.** `Q4R_TOOL61` meldet der Reihe nach `text`, `validated`, `validated`, `text`. Bei beiden Gruppen stimmen Rohprüfung, Parser und Freigabe mit 1 bzw. 3 überein. Kein `interrupted` oder `invalid_tool_call`. Die Simulation sollte nichts schreiben. Inhalt und Ziel der vier Aufrufe sind aus den Zählern nicht bestimmbar. Die manuell bestätigte frühere fehlende Speicherung bleibt ein eigener Befund. Ein gedanklich richtiger Plan beweist keine vollständige native Schreibanfrage.

Etwa 0,7 s nach Antwort 3 wurde eine **neue** Anfrage mit HTTP 400 und `reason=consecutive_assistant` zurückgewiesen. Der Zweig in `tools/server/server-common.cpp` (Test61, Zeilen 1738–1746) erkennt bei aktivem Assistant-Prefill ohne explizite Fortsetzung zwei abschließende Assistant-Nachrichten. Rund vier Sekunden später folgte ein gültiger Auftrag mit dem gesamten vorherigen Präfix. **Nachtrag nach der zweiten Serie.** Die Häufigkeit folgt exakt der alten Budgetzählung bei parallelen Aufrufen in [Studio #24800](FIELD61B.md). Auch eine Hilfsanfrage an `/apply-template` durchläuft die Rollenprüfung. Eine fehlende Werkzeugantwort ist daraus nicht ableitbar. Ein ähnliches Signal gab es in [Test59](AGENT59.md). Für den Nachbau Rollen und Anzahl zugeordneter Ergebnisse prüfen. Keine Nachrichten stillschweigend entfernen, zusammenführen oder als Schreibversuch wiederholen.

Die [isolierten Test62-Versuche](../verification/test62/README.md) zu Feldreihenfolge, Bestätigungsparametern, Bindestrichen und mehrzeiligen Vorlagen bleiben wichtig. Die erzwungenen Unterbrechungen bei anderer Feldreihenfolge traten in diesen Feldzählern nicht auf. Eine Bestätigung des damaligen Fehlers erfordert einen isolierten Schreibversuch samt Rücklesen.

### Weshalb immer drei Vorschläge entstanden

`Q4R_NANO61 admission active=0` meldet bei passenden Modell-, Slot-, GPU-, Breiten- und Reglerbedingungen als einzige Sperre `overrides=0`. Der [Code](../research/test61/engine.patch#L374-L390) verlangt, dass keine der drei betreffenden Variablen vorhanden ist. `switches` zeigt `qscale_set=0 slots_set=1 sampled_slots_set=1`. Damit reichen bereits die vorhandenen `STRIX_SPEC_DRAFT_BY_SLOTS` und `STRIX_SPEC_DRAFT_BY_SLOTS_SAMPLED` für die Sperre. Ihr Inhalt und ihre Herkunft sind unbekannt. Der [Upstream-Manager](https://github.com/rulith-dev/rulith-inference/blob/4b745dfd5561c013fd9359bc6f1fa624a79342cf/tools/manager.py#L1931-L1946) ist ein Beispiel für automatisch gesetzte Tabellen. Ein Nachweis für deren Ursprung in diesem Studio-Prozess fehlt.

Der Projektor schließt andere reine Textprofile aus. Die aktuelle Sperre des Nano-Reglers folgt unmittelbar aus der Variablenprüfung. `leading_none=1` verhinderte hier weder die Erkennung noch MTP. Eine erzwungene Breite im gesperrten Regler ist kein gültiger A/B-Versuch. Bei Test60 fehlen die entsprechenden Startdaten weiterhin.

- 5.676 MTP-Runden, alle Breite 3, 44,3 % der Vorschläge angenommen. Keine separate Kopierrunde. Alle 5.676 Clone-Vorgänge blieben aktiv.
- An Position 1, 2 und 3 kamen 3.947, 2.340 und 1.257 Vorschläge durch. Bezogen auf alle Runden sind das 69,5 %, 41,2 % und 22,1 %. Das dritte Token bringt im Mittel 0,221 zusätzliche Ausgaben pro Prüfung. Seine Mehrkosten sind ungemessen.
- 33,27 t/s gegenüber 31,91 bei regulären Test60-Enden mit 2.048er Batch (+4,3 %) und 33,97 beim früheren Test59-Agentenlauf. Unterschiedliche Ausgaben und Kontexte verhindern eine kausale Zuordnung.

### Wo die Zeit verloren geht

Die beiden großen Prefills beanspruchen 629,894 s und damit 94,2 % der abgeschlossenen Nano-Prefill-Zeit. Ein neu verarbeitetes Bild mit 883 Zeilen in Antwort 1 kostete 1,536 s Kodierung und 1,394 s Bild-Decode, rund 0,66 % ihres Prefills. Im zweiten großen Prefill gab es keine neue Bildkodierung.

| Innenintervalle der frischen Positionen | Anfang | Zweites Intervall | Drittes Intervall | Ende |
| --- | ---: | ---: | ---: | ---: |
| 183.158 frisch, 36.864 vorhanden | 681,6 | 507,3 | 354,4 | 292,8 |
| 124.271 frisch, 2.048 vorhanden | 1.060,7 | 756,1 | 606,3 | 458,9 |

Angaben in t/s aus Differenzen gerundeter Fortschrittsmeldungen. Grenzen im ersten Fall 6.144 / 49.680 / 94.736 / 139.792 / 182.800, im zweiten 6.144 / 34.816 / 65.536 / 94.208 / 122.880. Der Abfall zeigt sich auch ohne neue Bildkodierung. Die 172 protokollierten `Q4R_NANO34`-Zielgraphen mit 2.048 Zeilen einschließlich abgebrochener Arbeit zeigen zwischen 0 und 64 Index- und Maskenknoten, `cpu=compact=fused=0`. Das sind Strukturzähler. Der Zeitanteil von Indexer, Top-k, Maske, Attention und MTP-Nachführung muss auf der GPU getrennt gemessen werden.

## Flash Next · Langchat mit Bildern

| Beobachtung | Test59 | Test60 | Test61 |
| --- | ---: | ---: | ---: |
| 126.247 frische Positionen, neun Bilder | 128,389 s | 128,526 s | 130,220 s |
| Durchsatz inkl. Bilder | 983,32 t/s | 982,27 t/s | 969,49 t/s |
| Decode mit Bildhistorie | 32,27 t/s | 28,87 t/s | 29,46 t/s |
| Antworten | 11 | 10 | 10 |

- Gegenüber Test60 +1,694 s (+1,32 %) beim großen Prefill. Die Bildphasen stiegen von 2,932 + 18,877 auf 3,174 + 19,634 s, zusammen 22,808 s für 5.208 Bildzeilen. Das erklärt rechnerisch rund 59 % der Differenz. Der übrige Teil dauerte rund 107,41 s. Er enthält weiterhin die Auswirkungen der Bildpositionen auf den Kontext.
- 1.000 t/s erfordern 126,247 s, folglich rund 3,97 s Einsparung. Für 1.500 t/s wären rund 46,06 s einzusparen. Selbst die gesamten ausgewiesenen Bildphasen reichen dafür nicht. Auch die Verarbeitung des langen Kontexts muss schneller werden.
- Alle neun Folgeanfragen übernahmen den vorherigen Kontextstand vollständig. Drei neue Bilder mit je 510 Bildzeilen und 544 frischen Positionen benötigten 3,736 / 3,416 / 3,362 s. Die Folgeschritte zusammen benötigen 26,697 s Prefill und 88,485 s Decode.
- Beide VRAM-Prüfungen waren erfolgreich. Nach dem Laden 31.348 MiB nutzbar bei 11.365 MiB erforderlich, `host_input_mib=0`. In allen zehn Medienanfragen war DFlash2 geparkt (`parked=1 pure_mtp=1`), die Mediensteuerung aktiv. Kein DFlash2-Vorschlag. Die Wirkung des reservierten Speichers ist offen. Es gab keinen reinen Textlauf zum Vergleich.

| Quelle nach dem ersten Token | Runden | Treffer / angeboten | Ausgaben | Zeit s | t/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| MTP | 1.228 | 885 / 1.414 | 2.113 | 74,193 | 28,48 |
| Kopien | 190 | 384 / 546 | 574 | 15,917 | 36,06 |
| Direkt | 25 | – | 25 | 1,855 | 13,47 |

Die 2.712 Ausgaben stimmen mit 2.722 abzüglich zehn Starttokens überein. Bei 1.418 Prüfungen entfiel der Clone. MTP-Breiten 1 / 2 / 3 erreichten 28,79 / 28,12 / 23,38 t/s in 1.078 / 114 / 36 Runden. Das dritte Token traf bei 5 von 36 Prüfungen. Kopien der Breite 7 erreichten 58,20 t/s in 28 Runden. 127 von 160 Treffern stammen allein aus Antwort 9. Ohne sie bleiben neun Runden und rund 37,35 t/s. Die vorletzte Antwort mit 452 Tokens lief mit 35,47 t/s, die letzte mit 777 Tokens mit 26,91 t/s. Die Auswahl der Route hängt vom Inhalt ab. Weder ein globales Breitenlimit noch eine Ausweitung lässt sich daraus ableiten.

## Muse · Drei kurze Antworten

| Antwort | Frisch | Prefill s | Ausgaben | Decode s | t/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 8.872 | 18,644 | 290 | 20,184 | 14,32 |
| 2 | 11 | 0,238 | 137 | 7,557 | 18,00 |
| 3 | 12 | 0,244 | 337 | 20,466 | 16,42 |

Der erste Prefill erreicht 475,87 t/s gegenüber 466,65 bei 8.884 Positionen in Test60. Die erste Antwort liegt mit 14,32 t/s sehr nahe an 14,40 t/s bei 292 Ausgaben in Test60. Der Mittelwert von 15,79 t/s über alle drei Antworten enthält zwei schnellere Folgerunden. Der kurze Lauf ersetzt keinen längeren Agententest.

| Quelle nach dem ersten Token | Runden | Treffer / angeboten | Ausgaben | Zeit s | t/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| DFlash2 | 409 | 235 / 868 | 644 | 39,713 | 16,22 |
| Kopien | 16 | 9 / 29 | 25 | 1,441 | 17,35 |
| Direkt | 92 | – | 92 | 7,025 | 13,10 |

27,2 % aller Vorschläge akzeptiert. 425 Clone-Vorgänge beibehalten. DFlash2 bei Breite 1 / 2 / 3 erreichte 14,41 / 16,05 / 17,58 t/s in 100 / 159 / 150 Runden. Das dritte Token traf 13-mal in 150 Runden. Bei 23 Pausen wurden 92 Versuche übersprungen. Die fünf beobachteten Kopierchancen bis Tiefe 15 rechtfertigen keine größere Standardbreite. Auch hier gehören die direkten Runden zu einer selektierten Stichprobe.

## Zeitmessung und Nachprüfung

`Q4R_SERVER_WINDOW` misst die Zeit auf der CPU. Bei vollen Durchgängen mit je 2.048 Zeilen, `draft_us=0` und weniger als 50 ms Lücke entfielen bei Nano 670,21 von 678,10 s auf `catchup_us`, bei Flash 91,70 von 106,45 s und bei Muse 16,17 von 16,66 s. Enthalten sind auch Fenster vor einem Abbruch. Diese Stichproben sind keine zusätzlichen Laufzeiten. `server-context.cpp` synchronisiert beim Zielaufruf nur unter `has_output`. Ausstehende GPU-Arbeit kann im nächsten Schritt sichtbar werden. Aus diesen Werten folgt kein entsprechend hoher Aufwand allein für den Drafter. Dasselbe gilt für Muse mit `Q4R_MUSE57 fetch_us=17505017` bei 8.854 Zeilen und `fenced=0`. Kumulative Zähler nicht mehrfach addieren.

| Stichprobe im Decode | Fenster | Zeit s | Hostzeit im Zielaufruf | Hostzeit im Draft |
| --- | ---: | ---: | ---: | ---: |
| Nano | 129 | 391,61 | 68,0 % | 25,1 % |
| Flash | 24 | 72,87 | 87,5 % | 5,0 % |
| Muse | 14 | 42,70 | 84,2 % | 11,7 % |

Filter für diese Tabelle sind 2,95 bis 3,30 s, maximal 512 Zeilen, positiver Draft-Aufwand und weniger als 50 ms Lücke. Direkte Phasen ohne Draft sind unterrepräsentiert. Für die Zuordnung zu Kerneln separate GPU-Ereignisse oder synchronisierte Diagnoseläufe verwenden. Geschwindigkeit anschließend wieder ohne diese Messhilfen bestimmen.

Lokaler Aufruf mit Python 3 und frei gewählten Dateinamen aus dem Repository-Stamm

```sh
python verification/analysis62/field.py nano.log flash.log muse.log
```

**PASS lokal** für die drei vollständigen Logs und den unabhängigen Abgleich der Summen aus `Q4R_REQUEST`. Sechs absichtliche Änderungen wurden jeweils abgewiesen (falscher Build, abweichende Freigabe, fehlendes erstes bzw. letztes reguläres Ende, geänderte Routensumme, anderer Sampler). Die Prüfung ist auf diese Test61-Serie zugeschnitten. Sie liefert aggregierte Zähler ohne Bild-, Text- oder Argumentdaten. Nur die Auswertung und das Prüfprogramm gehören ins Repository.

**NOT_RUN** für gepaarte Leistungsversuche, gezielte HIP-Parität, Wiederholung des ursprünglichen Schreibfehlers und vollständige Bestätigung bis zur gespeicherten Konfiguration. Das Test61-Paket bleibt unverändert.
