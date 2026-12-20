# Test46 bis Test50 reproduzieren

Die [Windows-Rezeptur](../../.github/workflows/test49.yml) baut den endgültigen Test49-Quellstand über die unveränderten Vorstufen auf. Nach `verification/test44/prepare.ps1` werden nacheinander die drei Staging-Skripte aus Test45, Test48 und Test49 mit dem Argument `work` ausgeführt. Test48 prüft intern jeden Schritt ab Test46. Die [synthetischen Windows-Tests](../../.github/workflows/test49-cpu.yml) isolieren Freigaben für winzige Modellgeometrien. Die [Paketprüfung](../../.github/workflows/test50.yml) benutzt nur das reguläre Test49-Paket.

## Hostkontrollen für die Entwicklung

Vorausgesetzt wird ein so vorbereiteter Quellbaum und ein Linux-Host mit Python 3, GCC, G++ und UBSan. Die Befehle gehören zur Entwicklung. Für das Studio-Paket sind keine Zusatzprogramme erforderlich.

```sh
ENGINE=work/rulith/src/llama.cpp
python3 verification/analysis49/host.py "$ENGINE"
python3 verification/analysis49/copies.py "$ENGINE"
python3 verification/analysis49/sampling.py "$ENGINE"
bash verification/test44/mask44_cpu.sh "$ENGINE"
python3 verification/test50/host.py "$ENGINE"
```

- Der Hostlauf prüft das vollständige Inventar, übernimmt die Test45-Fälle gegen die aktuellen Header und führt zusätzliche Prüfungen für Moduswahl, Pausen, Zeitwerte, Tiefen, Präfixe und Gather aus. Er prüft die Flash-Zulassung und den [Dual-Ablauf mit simulierten Zuständen](../../docs/DUAL49.md).
- `copies.py` verwendet den echten Textindex und die Echtzeitsteuerung. Ein 24 Tokens langes Suffix liefert bis zu sechs Vorschläge. Erst die bestätigte Fortsetzung einschließlich eines weiteren passenden Zieltokens öffnet sieben. Geprüft werden auch Teilablehnungen, die einmalige Rücknahmeverbuchung, eine Textgrenze, Lexikon, Phrasen und Schattenbetrieb. Die Bestätigungen sind vorgegeben.
- `sampling.py` extrahiert die tatsächlichen Funktionen für Ziehung, Vorschlagswahrscheinlichkeit und Auswahl. Sieben Fälle mit je 200.000 Ziehungen prüfen die Zielverteilung 62,5 %, 25 %, 12,5 % und die Annahmewahrscheinlichkeit mit maximal 0,6 Prozentpunkten Abweichung. Enthalten sind direkte Ausgabe, Kopien mit und ohne Überlappung sowie identische, abweichende, disjunkte und einpunktige Modellverteilungen. Grammatik und reale Modelllogits brauchen eigene Kontrollen.
- Der CPU-Maskentest prüft die F16-Bitmuster des gemeinsamen Operators. Ein erfolgreicher Hostlauf belegt keinen HIP-Aufruf. Die [Test50-Projektion](../../docs/TEST50.md) verwendet dieselben GGML-Quellen in einer eigenständigen CPU-Kontrolle.

## Unabhängige Paketprüfung

Die heruntergeladenen Archive werden gegen den GitHub-Digest, Bau-Commit, das unabhängig erzeugte Quellinventar, die festgelegten Laufzeitdateien aus Test43 und die vier GGML-Bibliotheken aus Test44 geprüft. Die Programme vergleichen Dateilisten, alle einzelnen Nutzlast-Hashes, Lizenzen, experimentelle Kennungen und die lokalen PE-Importe. Für die Vorgängerstufe den Quellbaum vor dem letzten Staging-Schritt aufbewahren.

```sh
python3 verification/analysis48/archive.py Test48.zip "$SHA48" "$BUILD48" "$ENGINE48" test43.zip native44.zip
python3 verification/analysis49/archive.py Test49.zip "$SHA49" "$BUILD49" "$ENGINE" test43.zip native44.zip
```

[Prüfergebnis Test48](../analysis48/package.json) · [Prüfergebnis Test49](package.json) · [Archivmetadaten](../../docs/PORTABLE.md) · [Bisherige numerische Routenauswertung](../analysis45/README.md)

## Zählung über zwei unabhängige Meldungen prüfen

`reconcile.py` liest abgeschlossene Einzelanfragen mit Echtzeitsteuerung, vollständigem Rundenprotokoll und aktiviertem Anfragelog. Die Eingabe muss die Folge ab `Q4R_CONTROL46` enthalten. Die Prüfung erwartet genau einen Abschluss pro Anfrage und gilt für vollständige, ungekürzte Testfälle. Eine abgebrochene oder unvollständig protokollierte Anfrage ist separat zu untersuchen. Für Dual- und Legacy-Läufe gelten andere Zähler.

```sh
python3 verification/analysis49/test_reconcile.py
python3 verification/analysis49/reconcile.py single-server.log
```

Der Abgleich vergleicht angebotene und angenommene Vorschläge aus den Runden mit `Q4R_REQUEST`. Er verwirft verbotene Quellen, falsche Breiten, Doppelerfassung, unvollständige TLAR-Gruppen und Kopien im Shadow-Modus. Er gibt nur Zahlen aus. Die Zahl der ausgegebenen Tokens in den Runden kann sich durch die erste Zielausgabe von der Zahl der Antworttokens unterscheiden.

[Kontrollsummen pro Anfrage](controls.json) enthält ausschließlich die extrahierten Kennzahlen der acht Greedy-Fälle mit je zwei Anfragen aus den beiden CPU-Jobs. Die Testdatei gibt den Fallnamen vor. Beide Läufe ergaben je 512 Antworttokens, davon je 491 in den Routenzählern und 21 außerhalb der zeitlich erfassten Runden. Die erste Zielausgabe je Anfrage erfolgt vor der Steuerung. Bei einem letzten freien Ausgabeplatz ist keine weitere Vorschlagsrunde möglich. In fünf Anfragen fehlt neben dem Starttoken ein weiteres Token in den Runden. Die Auswertung weist diese Differenz ausdrücklich aus und erfindet keine Messzeit. Bei Test48 wurden 381 Vorschläge angeboten, bei Test49 waren es 378. Alle Anzahlen für Vorschläge, Annahmen und Verifikationsrunden stimmten pro Anfrage mit der unabhängigen Serverstatistik überein. Jeweils 186 wurden angenommen. Diese Größen zur Rundensteuerung sind keine Leistungsrangfolge und kein Beleg für eine bestimmte Annahmequote auf echten Gewichten.
