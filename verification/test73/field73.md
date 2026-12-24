# Test73 · Lokale Feldauswertung

Ein vollständiges UTF-8-Log pro Serverprozess, ein Slot. Die Auswertung ist für die Entwicklung bestimmt. Studio benötigt dafür keine Zusatzinstallation. Private Logs ausschließlich lokal verarbeiten. Die JSON-Berichte enthalten technische Kennzahlen, keine Logzeilen, Dateinamen, Inhalte oder Anfrage-IDs. Auch die Ergebnisse vor Weitergabe prüfen.

```sh
cd verification/test73
python -B field73.py A1.log
python -B gpu73.py A1.log
python -B series73.py A1.log B1.log B2.log A2.log A3.log B3.log
python -B -m unittest test_field73 test_series73
```

[Einzellauf](field73.py) übernimmt den [Test72-Abgleich](../test72/field72.py) einschließlich Einzelrunden, Summen, Phasenzeiten, Tiefenbändern, Aufnahmebedingungen, Ladeoptionen und Abbruchfällen. `config` enthält TEST72, `config73` den zusätzlichen TEST73-Marker. `OBSERVED` bezeichnet einen intern konsistenten Beobachtungssatz. `INCOMPLETE` markiert fehlende Nachweise oder ausgeschlossene Anfragen, `INVALID` widersprüchliche Daten. Bei fehlendem Server-Pin bleibt `build_verified` falsch. Beide letzten Status und ein fehlender Pin sperren die Serienauswertung. Der Feldbericht allein bestätigt weder die vollständige Startkonfiguration noch Geräteparität.

- [Kopierwahl](copy73.md) liefert `COPY73` nur bei aktiver Zulassung. Breiten 2/3/5 je Anfrage mit den Test72-Armen abgleichen. Eine reguläre Umwahl verlangt mindestens elf abgeschlossene Beobachtungen in einem Band. Offene oder ungültige Entscheidungen können nur die älteren Wahlzähler erhöhen.
- [Breitenwahl](width73.md) meldet bei angeforderten Schaltern und aktivem Wörterbuch auch die deaktivierte Wahl, etwa bei fester Breite. `pairs` benötigt zwei Breiten mit je acht gültigen Beobachtungen im selben Band. `proposed`, `overridden`, `selected` und die unmittelbar bestätigte reine Runde `pure` getrennt betrachten. Die Endzähler belegen weder die zeitliche Reihenfolge der Wahl noch ihre Ursache.
- [GPU-Auswertung](gpu73.py) getrennt prüfen. Einreihung, Graphaufnahme, tatsächlicher Replay und numerischer Vergleich sind unterschiedliche Nachweise. Eine Abweichung im Prüfmodus sperrt die Zeitwertung.

## Paarvergleich

[Serien](series73.py) verwenden A = Fast und genau eine Alternative B im gleichen Build. Die umgekehrte Startreihenfolge ist zulässig. Dateien in tatsächlicher Reihenfolge angeben. Mindestens drei wechselnde Paare, gleiche Modell- und Projektordateien, Aufgaben, Einstellungen, Leistungsgrenzen und Ausgangszustände nach [Messprotokoll](../../docs/BENCHMARK_PROTOCOL.md). Kalibrierungen werden ausgeschlossen. Check und Control sind rein diagnostisch. Geerbte Abweichungen sowie manuelle Einzelüberschreibungen mit `requested=0` bleiben außerhalb der Serie. Für die isolierte Wahl den äußeren Ordner vor dem Prozessstart umbenennen.

| Ordner | Änderung gegenüber Fast | Signal in beiden Läufen |
|---|---|---|
| Test73-QKV72 | Nur QKV zurück auf Test72 | GDP73 und GDP72 bei identischer Zeilenzahl |
| Test73-Copy72 | Nur Kopierwahl zurück | Reguläre Umwahl im Fast-Lauf und gültige Kopierbeobachtung im Vergleich |
| Test73-MTP72 | Nur Breitenwahl zurück | Unmittelbar bestätigte reine Paarwahl und gültige MTP-Beobachtung im Vergleich |
| Test73-Base | Alle drei Neuerungen aus, Test72 aktiv | QKV-Vergleich mit GDP72 als Teilsignal |
| Test72-Base | Test72 und Test73 aus | QKV-Vergleich mit GDP70 als Teilsignal |

Grid, NoDict und MTP1–3 mit Präfix `Test73-` behalten ihre Kontrollfunktion. Nur Grid gilt hier zusätzlich als Einzelschalter. `signals_per_pair` zeigt beobachtete Zähler je Paar. Ein GPU-Signal zählt nur zwischen Eingangs- und Abschlussmarker einer gewerteten Anfrage. Die GPU-Meldungen sind ausgedünnt. Fehlende Signale können daher auch bei ausgeführter Arbeit vorkommen. Für die beiden Basisvarianten reicht ein einzelnes Teilsignal keinesfalls zur Zuordnung der Ursache.

Die Differenzen sind Alternative minus Fast. Positive Zeiten bedeuten höhere Kosten der Alternative. Median, Spannweite, Einzelpaare und Antworten getrennt betrachten. `pp_plus_tg_us` umfasst die Serverphasen. Ende-zu-Ende-Zeit einschließlich Werkzeugen, Ausgabequalität, Eingabeidentität und erfolgreicher Folgezustand müssen unabhängig belegt werden. Eine Serie bleibt beschreibend, auch bei lückenloser Paarabdeckung.
