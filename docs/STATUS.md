# Test74 · Nano auf Windows und gfx1151

**[Test74-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51687582258/artifacts/17808504388)** · [Start](START_HERE.md) · [Prüfstand](TEST74.md) · [Paket](PORTABLE.md) · [Roadmap](ROADMAP.md)

**25.12.2026 · [Erster Fast-Lauf ausgewertet](FIELD74.md).** Arbeitszweig test74-strix. 17 vollständige Antworten, 12 erfolgreiche Bildbatches, 16 vom Server freigegebene Werkzeugaufrufe. 32,99 Folgetokens/s im langen Verlauf und 1.031,48 frische Positionen/s im Mischfall. [Test71](FIELD71.md) lag bei 32,36 und 1.020,83. Die erste kurze Antwort fiel bei deutlich geringerer Annahme der Vorschläge auf 29,94/s.

- **OBSERVED.** Mindestens 2.688 HIP-Abfragen, 35 einzeln zugeordnete Zielereignisse. 77,60 % der langen Ausgabezeit im Zielaufruf. [Neue Auswertung](../verification/analysis74/width.py) zeigt erhöhte Kosten nach Wechseln der Prüfbreite. Drei Tests und vier Negativproben bestanden.
- **Offen.** Test74-Base gegen Fast, echte Aufgabenkorrektheit und Geräteparität. Für Test75 die ersten zwei Aufrufe nach einem Wechsel von stabilen Folgen trennen. QKV und W2 einzeln prüfen.

## 25.12.2026 · Test75 in Planung

- [Gesamtroadmap](ROADMAP.md) und [Crucible-Vergleich](CRUCIBLE75.md) aktualisiert. Aktuell ausgeliefert bleibt Test74. Die [49 Aufgaben](COVERAGE73.md) bestehen fort. Der isolierte Unterschied zwischen Base und Fast bleibt zu messen. Die Queue-Kollision in Gufo rechtfertigt keine pauschale Einstellung in Rulith.
- **PASS, offline.** [Ergebnisse und Wiederholung](../verification/analysis75/README.md). Drei bestehende CPU-Suiten, eine W2-Gegenprobe mit absichtlich falscher Trefferwahl und eine statische Kontrolle der gepinnten Test74-DLL. Gleichheit der Eingaben vor der Wave-Reduktion bei späterem Lesen ist belegt. Die Skalen berühren bei ausgerichteten Zeilen weiterhin alle betrachteten Adressbereiche.
- **NOT_RUN.** Kein GPU-Lauf des neuen Kandidaten, keine Messung der tatsächlichen Speichertransaktionen und kein neues Studio-Paket. Den Gewinn der Query und der geänderten Messkosten getrennt prüfen. Erst danach die Zielzeit, W2, 2.048er-Listen und Indexkosten nach Tiefe entscheiden. Engine, Launcher und Paket bleiben unverändert.

## Verlauf Test74

- [HIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51683488373) auf der bisherigen Engine mit zwei bearbeiteten Quelldateien. [Wiederholung der Quellprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51687582023) einschließlich Abgleich beider Digestwerte und Ablehnung doppelter Anwendung. [Statische Prüfung](../verification/test74/hip74_isa.json) der 43 ausgewählten gfx1151-Symbole gegen Test73 mit unverändertem Gerätecode und Ressourcenprofil.
- [Windows-Starter](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51684238589) mit 73 neuen Prüfungen, den 100 Test73-Prüfungen und älteren Kontrollen. Fehlläufe und Ursachen im [Versuchsbericht](TEST74.md). Vier Hauptmodi im selben Paket. Bei expliziten Diagnoseoptionen ist der Versuch gesperrt.
- [Hosttests](../verification/test74/test_hip74.py) mit simulierten HIP-Zuständen, Übergabe der C++-Meldungen an den [Feldprüfer](../verification/test74/field74.py), Ausschluss mehrdeutiger Zeitfenster und gemischter Prozesse. Keine private Nachricht und keine Gewichte für diese Tests benötigt.
- [Vollpaket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51687582258) inklusive synthetischer Modell-, Bild-, Werkzeug- und Fehlerprüfungen, Microsoft Defender und ClamAV. [Download und Neuaufbau](../verification/test74/complete.json) erfolgreich. Kein Nachweis einer Beschleunigung oder vollständiger Geräteparität.
- Erster Lauf und Host-Zuordnung siehe [Feldbericht](FIELD74.md). Base gegen Fast vor weiteren Kerneländerungen prüfen. Keine externen PRs eröffnet.

## Historie Test73

**[Test73-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51653072747/artifacts/17794854184)** · [Start](START_HERE.md) · [Prüfsummen](PORTABLE.md) · [Prüfstand](TEST73.md) · [Roadmap](ROADMAP.md) · [49 Aufgaben](COVERAGE73.md)

**24.12.2026 · Bereit für den ersten Fast-Lauf.** Referenz bleibt [Test71](FIELD71.md), da für Test72 noch kein Gerätelog vorlag. Die Versuche ergänzen die bisherigen Wege. Weder ein neuer Durchsatz noch die numerische Parität auf der Radeon sind belegt.

## Verlauf Test73

- **24.12.2026 · [Windows-HIP-Versuch vorgemerkt](ROADMAP.md#hip-unter-windows--24122026).** Die Nachrechnung zu Test71 trennt mögliche Messkosten und das Absenden des Zielgraphen. Zuerst Fast unverändert messen. Hypothese und Prüfplan dokumentiert, keine Änderung an Engine oder Test73-Paket. Gerätevergleich NOT_RUN.
- [Komplettpaket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51653072747) aus `3a64d299` geprüft und nach dem Download rekonstruiert. 330 von 335 Dateien unverändert. Zuvor den Quellstand von Test72 mit den Windows-Prüfsummen einschließlich Zeilenenden wiederhergestellt.
- [Windows-Server](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51648972930) mit der Kopierwahl und dem Paarvergleich. Beide Einbaureihenfolgen ergeben dieselbe Quelle. Der [Starter](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51649153302) bestand 100 Profilprüfungen. Rückweg über Test73-Base, einzelne Vergleiche über Test73-QKV72, Test73-Copy72 und Test73-MTP72.
- [Drei getrennte CPU-Prüfungen](../verification/test73/probe73.md) umfassen 197 Anfragen. Alle 42 vollständigen Längenentscheidungen der Zusatzaufgabe wurden aus den vorherigen Kosten nachgerechnet. Die Mischserie erreichte 24 Paarvergleiche ohne Umwahl. Die positiven Wechselfälle mit vorgegebenen Kosten sind getrennt ausgewiesen.
- [QKV-Schleife](../verification/test73/gdp73.md) gegen GDP70 simuliert, alle Formen und Fehlerkombinationen im Hosttest geprüft. [Statische Auswertung](../verification/test73/gfx1151.md) am neuen Backend und an der ausgelieferten DLL. Der Registerbedarf der drei Kernel fällt von 37/49/62 auf 26/33/39 VGPR. Geräteausführung und Graphwiedergabe bleiben offen.
- [Feldauswertung](../verification/test73/field73.md) und [GPU-Zuordnung](../verification/test73/gpu73.md) mit 43 automatischen Tests. [Abnahmebedingungen](BENCHMARK_PROTOCOL.md) vor einer Übernahme anwenden.

## Archiv Test72

**[Test72-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51634116714/artifacts/17788845102)** · [Start](START_HERE.md) · [Prüfsumme](PORTABLE.md) · [Versuchsaufbau](TEST72.md) · [Roadmap](ROADMAP.md) · [49 Aufgaben](COVERAGE72.md)

**24.12.2026 · Bereit für den ersten Fast-Lauf.** Native Bauten, CPU- und Windows-Prüfungen, statische gfx1151-Analyse und [Rekonstruktion](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51634116714) bestanden. Kein Test72-Geräte- oder Studio-Lauf. Die letzte Feldmessung gehört zu [Test71](FIELD71.md). Bei Rückfragen zuerst Build, Profil, Ladeoptionen, Abschluss der Anfragen, Kalibrierungen, tatsächliche Umwahl sowie GPU-Aufnahme und Replay prüfen.

## Verlauf Test72

- Paket aus `48c9653d` nach dem Download rekonstruiert. 330 von 335 Dateien bytegleich mit Test71. Servermodul, HIP, Starter, Starttext und Manifest ausgetauscht. Gemeinsame Bibliothek, BF16-Projektor, beide .kpack-Dateien und Lizenzdateien unverändert. Defender und ClamAV ohne Fund. Dynamisches Laden auf Zielhardware bleibt offen.
- Der Starttest mit zwei Ladeoptionen reproduziert die Warnung. Der letzte Wert bleibt wirksam. Die Zahlen vor und nach der Pfadkorrektur werden getrennt erfasst. Kein Eingriff in die Argumente.
- Die [Windows-HTTP-Probe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51630120739) absolvierte 161 Anfragen in 15 Prozessen. [1.493 Einzelrunden](../verification/test72/synthetic.json) stimmen mit den Zeit- und Quellgruppen überein. Alle fünf Routen vertreten. Keine Umwahl durch die neuen Regler in dieser Probe. Deren Eingriffe wurden mit kontrollierten Kosten und Gegenbeispielen im C++-Test erzwungen.
- [Windows-Server](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51630120755) und [Starter](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51630309501) separat bestanden. [Kopierlänge](../verification/test72/copy72.md), [MTP-Breite](../verification/test72/width72.inc) und Zeitfenster ausschließlich im zugelassenen Nano-Pfad. Keine neue Stichprobenziehung durch den Regler.
- [GDP72](../verification/test72/gdp72.md) und [Experten](../verification/test72/experts72.md) ergänzen Test71. Eine erste Listenkontrolle zählte 170 Belegungen bei nur 122 verschiedenen Positionen. Die Gegenprobe für überlappende Intervalle sperrt diese Version. Für das Paket wurde ausschließlich die korrigierte Quelle `d897c115` verwendet.
- Der [historische Abgleich](../verification/test72/baseline72.json) ordnet 163 von 169 GPU-Proben denselben Phasen zu. Zwei Anfragen mit Kalibrierung bleiben markiert. Geerbte Studio-Vorgaben für MMB und Q6 getrennt von einem Start ohne Vorgaben prüfen. Keine privaten Protokolle oder Auftragsinhalte im Repository.

## Archiv Test71

**[Test71-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51607251054/artifacts/17777181926)** · [Start](START_HERE.md) · [Prüfsumme](PORTABLE.md) · [Roadmap](ROADMAP.md) · [Stand aller 49 Aufgaben](COVERAGE71.md). [Test71 im Feld](FIELD71.md) · [Test72 geplant](ROADMAP.md). Fast mit 2.048/2.048 erreichte 1.020,83 neue Positionen/s im Neun-Bilder-Prompt und 32,36 Folgetokens/s im langen Verlauf. Alle elf Antworten abgeschlossen. Numerische Geräteparität und gepaarte Freigabemessungen offen. Test71 bleibt das aktuelle Paket.

## Verlauf

24.12.2026 · [Feldanalyse Test71](FIELD71.md) abgeschlossen. Alle 48 vollen Blöcke des großen Prompts waren gegenüber Test69 schneller. 604 bestätigte Kopiertokens, 34 gespeicherte Fehlstellen ohne erneuten Treffer. Im langen Verlauf 77,17 % Zielzeit. Die [zusätzliche Auswertung](../verification/analysis71/session.py) prüft 2.869 Einzelrunden gegen die Phasenzähler inklusive der zwei separat markierten Kalibrierungsantworten. 45 Tests bestanden. [Test72](ROADMAP.md) priorisiert die gemeinsame QKV-Rechnung, Kosten pro bestätigtem Schritt und Experten im Prefill. Keine Änderung an Engine oder Paket.

24.12.2026 · Test71 abgeschlossen. [Windows-Paket und beide Scanner](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51607251054) PASS. Das erneut bezogene Archiv enthält 335 Dateien. Rekonstruktion aus den nativen Eingaben, 334 Dateihashes, 4.334 lokale Symbolverweise, 329 gegenüber Test70 unveränderte Dateien und erneute gfx1151-Analyse bestanden. Sieben Defender-Prüfungen und 336 von ClamAV geprüfte Objekte ohne Fund. Grenzen und offene Aufgaben im [Prüfprotokoll](TEST71.md) und [Abgleich aller 49 Aufgaben](COVERAGE71.md).

24.12.2026 · Native Eingaben und statische Prüfung PASS. [Server](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51605220205) nach erfolgreicher Wiederholung und [HIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51603428645) an Commit und SHA-256 gebunden. Zehn zusätzliche Wave32-Kernel nachgewiesen. Die Paketprüfung erkennt die beiden verschobenen lokalen Namen nur an der dokumentierten Stelle im alten Manifest an. Kein Verweis in anderen Binärdateien. Der Kontrolltest lehnt den Test70-Starter ab. Windows-Paketprüfung und Scanner gestartet.

24.12.2026 · [Windows-HTTP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51605219993) PASS mit 15 Prozessen und 161 synthetischen Anfragen. Alle 1.493 gemessenen Runden zeitlich zugeordnet. 27 kompakte Strix-Vergleiche einschließlich Zufallszustand. Fünf Einzelkandidaten übersprungen, keine Beobachterabbrüche. Die zwölf vergleichbaren Prozesse liefern 610 bewertete Prognosen und keine Zusatztreffer. Auswertung für Einzellog und alternierende Profilpaare ergänzt.

24.12.2026 · CPU-Regressionen PASS für die bisherige Matrix, die direkte Ausgabe, beide Expertenstufen, Wörterbuch und exakte Auswahl. Die Wiedergabe mit den generierten Quelldateien prüfte auch die Übergaben im MMQ-Wrapper und 3.096 D2-Zeilen. Dokumentation der Nachweise und Grenzen ergänzt. Ein HTTP-503 beim SDK-Header des Serverjobs führte zu einer Wiederholung desselben Jobs mit unveränderten Prüfsummen.

24.12.2026 · Die erste [Windows-Integration](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51603973912) bestätigt 50/60 statt 27/177 im künstlichen Störfall und 52/52 im Kontrollfall. Fünf Beobachtungen mit genau einem Kandidaten stoppten bei der Kalibrierung wie in Test70. Der neue Stand überspringt die bedeutungslose Auswahl davor. Neue Zeitmessung um Kandidatenabruf, Vorauswahl, Sampler und vertagten Hidden-Abruf. Server und isolierte Probe erneut angestoßen.

24.12.2026 · Launcher-Tests bestanden. Für den Server sind Korrekturen aus bestätigten Wörterbuchfehlern, exakte SIMD-Vorauswahl dichter MTP-Zeilen, Zusatzpaare für den Beobachter und Zeitanteile je Prüfbreite eingebaut. Windows-Build und isolierte CPU-Integration mit separaten Modellgrenzen gestartet.

24.12.2026 · Ein Studio-Launcher fordert die sieben Test71-Schalter im Fast- und Check-Profil an. Test71-Base nutzt das Fast-Profil von Test70. Prüfung von expliziten Sperren, Modellgrenzen und Profilwahl läuft.

24.12.2026 · Test71 startet auf Test70 (8884cf36). Neue gfx1151-Pfade im Build für direkte QKV-Ausgabe, begrenzte persistente Expertengitter mit vollständigem Durchlauf sowie paarweise W1/W2-Ausgabe. Vorige Pfade als Referenzen erhalten. HIP-Build und Geräteparität offen.

24.12.2026 · Der [vollständige Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51599502077) ist bestanden. Download mit SHA-256 abgeglichen, unabhängig rekonstruiert und alle 334 Dateihashes im Manifest geprüft. 329 von 335 Dateien sind gegenüber Test69 identisch. 4.334 lokale Symbolverweise überprüft. Die gfx1151-Analyse stimmt mit der HIP-Bibliothek im ZIP überein. Defender sieben Prüfungen und ClamAV 336 Dateien ohne Fund. [Nachweis](../verification/test70/complete.json).

24.12.2026 · Der [erste Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51599344550) stoppte vor dem Export. Der Ubuntu-Compiler lehnte im isolierten C++17-Test die Zuweisung einer leeren Initialisierungsliste ab. Explizit ein frisch initialisiertes Reglerobjekt zugewiesen. Lokale Prüfung erneut bestanden, inklusive Wörterbuch aus dem erzeugten Server. Beide Windows-Binärdateisätze bleiben unverändert.

24.12.2026 · Der [zweite HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51594444596) ist bestanden. Vier Quellen und alle zehn HIP-Exporte geprüft. [gfx1151-Analyse](../verification/test70/GPU70.md) mit 249 Vektorregistern bei der MMB-Fusion und 28/35/43 bei GDP. Die untersuchten Gerätesymbole sind gegenüber dem ersten internen HIP-Bau gleich. Die neue Auswahl- und Speicherplanung für breite Blöcke fließt in den einzigen Paketbau ein.

24.12.2026 · Die [erweiterte HTTP-Probe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51595346399) bestand 161 Anfragen in 15 Prozessen. Sechs Folgefenster mit 30/30 Treffern, im Störfall 0/5 bei korrekter Zielausgabe. Der künstliche Störfall blieb mit 27/177 direkten Treffern teuer. Bei der Analyse nur vollständige Graphen mit genau einem Zeitfenster zuordnen. [Roadmap](ROADMAP.md) und [49 Aufgaben](COVERAGE70.md) nachgeführt.

24.12.2026 · Serverabbild und interne Symboländerungen festgehalten. Test70-Auswertung trennt Diagnose, Vergleich und Graphzeit. [Blockauswertung](../verification/test70/field70.py) reproduzierte am bisherigen großen Prompt 48 volle Blöcke in 85,073911 s. Sieben Auswertungstests, [Kachel- und Ablaufprüfungen](../verification/test70/GPU70.md) sowie Mediengrenzen lokal bestanden. Die CPU-Proben messen keine HIP-Leistung.

24.12.2026 · Die [isolierte Windows-Probe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51593518819) bestand 158 Anfragen. Erfolgreicher Wechsel bei 3.953 Restpositionen von 2.048+1.905 auf 1.905+2.048. Drei Rücknahmeschritte im kleinen Modell begrenzen dort die Kopie auf drei. Ergänzende Probe mit fünf echten Rücknahmeschritten und sechs Ausgabezeilen nur bei der Testinitialisierung, MTP weiter auf drei. Falsche Fortsetzung und fester Seed als Kontrollen.

24.12.2026 · Der ursprüngliche Planer konnte für 4.096 Zeilen 128 Spalten vorsehen, der gepackte Pfad verlangt 64. Dieselbe zusätzliche Prüfung in Graphwahl und Speicherplanung für 2.049–4.096 Zeilen eingesetzt. Der Test bis 8.192 Zeilen mit den ursprünglichen Headern bestand lokal. Neuer HIP-Bau für diesen Stand. Die 2.048er-Einstellung bleibt erster Vergleich.

24.12.2026 · Der [Windows-Server](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51592178060) und die Linux-Referenztests sind gebaut bzw. bestanden. Die erste isolierte Probe bestätigte neun probabilistische Vergleiche, danach wies das synthetische Modell 6.001 Tokens wegen seines 2.048er-Trainingslimits zurück. Nur in der Probe die Metadaten des generierten Modellpaars auf 8.192 setzen und die beiden Aufteilungen derselben Länge ohne Cache prüfen. Keine Änderung an der Auslieferung.

24.12.2026 · Nachbau aus den beiden Serverdateien von Test69 lokal geprüft. D2-Referenz mit 3.096 Zeilen und 1.032 Ziehungen einschließlich Ablehnung bestanden. Preisregler und gestaffelte Kopien mit der erzeugten Wörterbuchimplementierung einschließlich Ringumlauf geprüft. Windows-Server und separate HTTP-Probe gestartet.

24.12.2026 · Windows-Starterprüfung [bestanden](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51591826564). [HIP-Erweiterung](../verification/test70/hip70.py) für QKV, GDP, breitere Expertenlisten und Messung des GPU-Graphen eingespielt. Native Kompilierung angefordert, reale Ausführung und Parität stehen aus.

24.12.2026 · Die Starterprobe erkannte im ersten Versuch noch die bisherigen Ordnernamen für Check und Control. Die Ersetzung im Generator korrigiert und die Windows-Prüfung erneut gestartet.

24.12.2026 · Test70-Zweig von Test69 nach der Feldanalyse erstellt. Neuer [Starter](../verification/test70/launcher70.py) mit Fast, Check und Test69 als Vergleichsprofil. Erste native Starterprobe angefordert. Keine Gerätefreigabe.

24.12.2026 · [Feldbefund](FIELD69.md) und [Paarprüfung](../verification/analysis69/paired.py) ergänzt. 58 Blöcke positionsgleich mit Test65. 48 volle Blöcke benötigen 85,074 statt 85,154 s. Im langen Verlauf sinken sowohl die Prüfzeit als auch der Ertrag pro Prüfung. Die [Gesamtroadmap](ROADMAP.md) priorisiert volle Blöcke, Zielmodell und Kosten je bestätigtem Token. Vier neue und 23 bestehende Auswertungstests bestanden. Stand der 49 Aufgaben unverändert. Kein Eingriff in Engine, Paket oder Pins.

24.12.2026 · [Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51581827107) einschließlich der beiden Scanner bestanden. Nach dem unabhängigen Download sind 329 von 335 Dateien gleich Test68. Alle 334 Dateihashes im Manifest stimmen. Die sieben Kernelpaare im exportierten Archiv stimmen mit dem HIP-Bau überein. Defender sieben Prüfungen ohne Fund. ClamAV 336 Dateien, null Funde. [Nachweis](../verification/test69/complete.json). Kein Geschwindigkeits- oder Gerätebeleg.

24.12.2026 · [Nativer HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51575943060) bestanden. Beide geänderten HIP-Quelldateien und die zwei Serveränderungen gegen lokal nachgespielte Quellen geprüft. [Sieben Kernelpaare](../verification/test69/hip69_isa.json) im gfx1151-Objekt identifiziert. Der Auswerter trennt die Zahl der zur Auswahl stehenden IDs und lässt mehrdeutige Zuordnungen unbewertet. Zwei vom Compiler umbenannte methodenlokale Diagnosevariablen in Common werden exakt auf alte und neue Symbole sowie fehlende Verweise geprüft. Acht Logtestgruppen bestanden. Paketprüfung auf Basis des unveränderten Test68-Archivs gestartet.

24.12.2026 · [Server](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51576772165), [Starter](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51577015685) und [HTTP auf CPU](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51576772224) bestanden. [152 Anfragen](../verification/test69/synthetic.json) mit synthetischen Modellen in zwölf Prozessen. Vier Prozesse mit kompaktem Vergleich, vier mit aktiver Kurzliste. Kein zusätzlicher Treffer bei 436 Beobachtungen unter erzwungener Zielantwort. Lokal wurden 2.049 Listen, E2-Reihenfolge, der anfragegebundene Beobachter, sieben Logtestgruppen und 512 Offline-Pläne geprüft. Breitere Blöcke benötigen ein anderes Indexfeld. P3 bleibt in Studio auf 2.048 begrenzt.

24.12.2026 · [CPU-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51576772165/job/159408604520) einschließlich der kompakten und vollständigen Referenz bestanden. [JIT und Grenzen](../verification/test69/jit/README.md) · [D2](../verification/test69/d2/README.md). Der Starter liest für die Online-Probe nur zusätzlich den GGUF-Tensorkatalog bis zum Einbettungseintrag. Unbekannte Formate lassen den Versuch aus. Ein Einbau mit optionalem Test69-Check und Test69-Base im selben Programm. Windows-Profiltest auf dem unveränderten Test67-Backend gestartet.

24.12.2026 · [Just-in-Time Speculative Decoding](https://arxiv.org/abs/2612.35758) als Referenz und als kompakter Messversuch mit echter NextN-Zeile, Token-Embedding und festem Logit-Ausschnitt. Der Messversuch ändert die Vorschläge und Ziehungen nicht. Beim MTP-Kopf bleibt der bestehende Sampler für unklare Rangfolgen zuständig. Nach lokalem Quellabgleich Windows-Bau und getrennte, nicht exportierte Miniaturprobe gestartet.

24.12.2026 · Nach [Gufo #2350](https://github.com/gufo-org/gufo/pull/2350) und [#2455](https://github.com/gufo-org/gufo/pull/2455) zwei eigenständige Versuche. Der Listenaufbau liefert Start und Länge direkt an beide Expertenprodukte. Die zweite Projektion für zwei bis vier Decode-Zeilen liest je zwei Gewichtsabschnitte vor der Berechnung. Exakte Reihenfolge der Summen und vorherige Kontrollwege bleiben im Quellcode erhalten. Test68-Quellstände vor dem Einbau lokal per SHA-256 abgeglichen. GPU-Ausführung und Parität NOT_RUN.


24.12.2026 · [Test68 für Studio](TEST68.md) fertig. [Alle vier Jobs](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51573181105) bestanden. 33 Starterproben, synthetische Bildfolge mit 7.017 und 91 Bildpositionen, 148 Werkzeugfälle, Vergleich mit Test67 bei Entwurfstiefen 0–3 und 17 weitere HTTP-Fälle bestanden. Beide Scanner ohne Fund. Nach erneutem Download 335 Dateien, davon 329 bytegleich, 334 Manifestwerte und 4.329 statische Importsymbole geprüft. [Acht gfx1151-Symbole](../verification/test68/hip68_isa.json) im Paket und im internen HIP-Archiv identisch. Bei der Listeneinteilung 14 statt 61 Vektorregister und 64 statt 4.224 Byte fester gemeinsamer Speicher. Für die isolierte Probe zeigen die [Auswertungszähler](../verification/test68/fixture.json) acht Seed-Sperren, sechs Schattenläufe und 138 Anfragen mit mindestens einer bestätigten Kopie. Nur synthetische Eingaben. [Archivnachweis](../verification/test68/complete.json). Reale Studio- und Geräteabnahme NOT_RUN.

24.12.2026 · [Server](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51570812505), [HIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51568784223) und [isolierte CPU-Probe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51570812501) bestanden. Beide internen ZIPs nach Download über SHA-256 und Quelldaten geprüft. 152 synthetische Anfragen in zwölf Prozessen. Neun vollständige Cachetreffer verloren in der ersten Auswertung ihre Generierungsdaten. Eigene Kategorie und Regressionstest ergänzt. Beide vorbereiteten Dreiersuchen mit insgesamt vier von vier übernommenen Tokens werden erfasst. 15 lokale Logtests bestanden. Der zusätzliche Index kostet im synthetischen Test Zeit. [Messwerte](../verification/test68/seed_observations.json). Ein einziges vollständiges Studio-Paket zum Prüflauf eingereicht.

24.12.2026 · [Startertest](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51570330896) und [erste isolierte Probe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51569234085) bestanden. Der erweiterte Serverbau und die zweite Probe stoppten am Smart-Pointer im neuen Diagnosefeld dual. Explizite Umwandlung zu bool vor dem numerischen Logwert. Beide nativen Jobs neu gestartet. Keine Auslieferung des Zwischenstands.

24.12.2026 · Ein Launcher für das gesamte Experiment. Fast ist in diesem Testpaket vorgewählt. Die exakten Ordnernamen Test68-Check und Test68-Control erlauben separate Prüfungen mit derselben Datei. Der unabhängige Startertest benutzt das alte Test67-Backend ohne Export. Der Auswerter ordnet Zeitstichproben nur eindeutigen Serverfenstern zu. Elf lokale Logtests bestanden.

24.12.2026 · Zusätzliche Rundenstatistik für MTP, drei Arten direkter Treffer und gemischte Ketten. Modellzulassung in Q4R_GATE68. Beim Grenztest des P3-Stabilitätsvergleichs die Multiplikation für extrem lange Kalibrierungszeiten auf 64 Bit verbreitert. UBSan-Prüfung mit 199.999.998 µs bestanden. Neuer Serverbau und erneute isolierte HTTP-Prüfung.

24.12.2026 · Sechs Test67-Hostdateien lokal anhand der Prüfsummen reproduziert. P3 prüft gleiche Restlängen mit zwei Aufteilungen. Die zusätzliche Wörterbuchsuche verlangt zwei bestätigte Vorkommen und bewahrt die bisherige Zielverifikation. Q4R_END68 und der lokale Auswerter trennen frischen Text, Cache, Bilder, Kontrollmessung und Abbruch. Lokale Wörterbuchprüfung und acht Logtestgruppen bestanden. Isolierter Windows-CPU-Versuch hat keinen Export.

24.12.2026 · P1 gruppiert vier Aufrufe derselben Gewichtskachel. P2 baut die beiden Arbeitslisten per Wave32-Präfixsumme auf. Q4R_TILE68 unterscheidet den gewählten Aufrufpfad von bekannten Sperrgründen. Vergleichsweg und Rücknahme bleiben erhalten. Noch kein Gerätebeleg.

24.12.2026 · [Radeon-Profile für Studio](RADEON67.md) fertig. [Vier Windows-Bauten und acht Scannerläufe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343) bestanden. Je 23 Profilproben und 17 synthetische HTTP-Fälle, sieben Defender-Prüfungen ohne Fund und ClamAV mit 336 Dateien ohne Fund. Nach dem unabhängigen Download sind je 332 Dateien gegenüber Nano Complete identisch. Nur Starter, Anleitung und Manifest abweichend. [Acht Logtests und CPU-Suite](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559851321) einschließlich der Sanitizer auf GitHub bestanden. Lokal war für die Wiederholung die Lecksuche deaktiviert. Reales Studio, GPU und Leistungsziele NOT_RUN. [Artefaktbelege](../verification/test67/radeon/artifacts.json).

24.12.2026 · [Vier Windows-Bauten](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343) einschließlich Startkontrollen, Profilwechsel und synthetischer Rücknahme bestanden. Acht lokale Tests der Logauswertung bestanden. CPU-Wiederholung mit vollständigen Sanitizern für GitHub eingerichtet, da LeakSanitizer in der lokalen Umgebung unter ptrace abbricht. Die 49 Backlog-IDs sind einzeln zugeordnet.

24.12.2026 · Test67 Radeon. Vier separate Studio-Profile für Nano mit identischem Test67-Backend. Check fordert Referenzvergleiche an, Control und Prefill halten PAIR54 und W1_60 gleich, Fast kombiniert die kompatiblen Versuche. Build, Paketprüfung, Scanner und Hardwaremessung noch offen.

Die [erweiterte Windows-HTTP-Probe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51555744317) ist bestanden. Bei beiden Kettenformen wurden die 16 gezielt passenden Fälle vollständig angenommen, alle Folgeausgaben geprüft. Mit dem konkurrierenden binären Kopf blieben die Resultate bei 20 bzw. 0 vollständigen ersten Ketten je 32 Aufgaben. Die Fälle sind getrennt dokumentiert. Das geprüfte Archiv und seine SHA-256 blieben unverändert.

Das [vollständige Test67-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51554473956/artifacts/17754397980) ist verifiziert. Alle 335 Dateien stimmen mit dem unabhängigen Zusammenbau überein. Alle 57 Lizenzeinträge, beide Kpack-Dateien und der Bildprojektor blieben erhalten. Defender und ClamAV ohne Fund. Die zusätzliche Positivkontrolle verwendet ausschließlich eine synthetische Kopfdatei außerhalb des Pakets.

Die [erweiterte Probe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51554054202) ergab nach einem MTP-Token 20 vollständig angenommene Ketten in 32 Aufgaben. Bei Tiefe zwei ergab dieselbe Serie keinen passenden Schlüssel. Die ursprüngliche Serie bleibt als Beobachtung erhalten. Eine zusätzliche synthetische Positivkontrolle erzeugt gezielt zwei passende Entwürfe. Für beide Tiefen sind jeweils 16 vollständig akzeptierte erste Ketten Pflicht. Beide Paketprüfungen durch Defender und ClamAV sind bestanden.

Der [erste Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51553915481) bestätigte die Tokenvergleiche bei Breiten 0–3, das Prüfprofil und dessen Sperre. Testfehler beim absichtlichen Profilkonflikt. Der Server meldete korrekt „check configuration conflict at Q4R_NANO_CHECK67“. Die Erwartung enthält jetzt die vollständige Meldung einschließlich Schaltername. Unveränderte Binärdateien. Der zusätzliche R3-Test prüft ausschließlich markierte Listen offline.

Die ersten vier aktiven Mischketten endeten nach einem akzeptierten Token. Eine zusätzliche isolierte Probe verlangt deshalb auch vollständig bestätigte Ketten für beide Präfixlängen, die anschließenden Ausgabetokens sowie die fehlerfreie Wiederaufnahme. Die ausgelieferten Quellen bleiben unverändert.

Der [korrigierte Server](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51552263404) und die [isolierte Probe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51552263395) bestanden. Bei raw=62 und effective=3 wurden nach einem und zwei MTP-Tokens je zwei aktive Ketten sowie nur beobachtete Treffer bestätigt. Keine verlorenen benannten Exporte. Die lokale Vorprüfung des vollständigen Pakets prüfte 4.329 lokale Importe. Archivexport und Scanner ausstehend.

Der [HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51550081545) ist erfolgreich. Alle vier Quellprüfsummen und der Archivhash wurden unabhängig abgeglichen. Der [Befund](../verification/test67/DEVICE67.md) weist 213 VGPR bei P1 und verbleibende Spills bei I2 aus. Lokale CPU-Prüfungen samt 30 Grenzpaarungen, 16 DFlash-Tests und 56 G2-Sperrfällen bestanden. Windows-Abnahme der Mischsuche und des vollständigen Pakets ausstehend.

Die [erste HTTP-Probe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51550950449) bestand die drei Test66-Kontrollen und zeigte anschließend trotz MTP-Breite drei keine Mischsuche. Die neue Zulassung verglich das verbleibende Antwortbudget direkt mit drei. Server und MTP verwenden jetzt konsistent das Minimum aus Anfragegrenze und initialisierter Breite. Die ursprüngliche Obergrenze des Aufrufers bleibt unverändert. Erneute Probe ausstehend.

Die Messoption Q4R_PP_TIME67 schließt Ziel und Nachführung ein. Drei Beobachtungen je Größe und Endlage sind das Minimum für die Medianbildung. Die zusätzliche Kostensteuerung bleibt explizit. Lokale Prüfungen bestanden für 180 Auswahlen bis 262.144 Spalten und für die GDP-Hoststeuerung samt erzwungener Abweichung. Keine GPU-Messung.

Server und isolierte CPU-Probe auf Test66 mit zusätzlicher gemeinsamer Bibliothek. Der echte Sampler bestand lokal 16.384 gemischte Zufallsfolgen. Für 1 bis 134.073 Zeilen blieb die Zahl der Promptblöcke im P3-Test konstant. Ohne Messprofil keine Verschiebung. Windows-Integration und GPU stehen aus.

Die unveränderten Test66-Serverquellen und das Test65-BF16-Backend ließen sich lokal anhand ihrer Prüfsummen rekonstruieren. Der erste HIP-Bau ergänzt getrennt schaltbare Versuche für Vorschlagskopf, Experten, Prefill, GDP und lange Suche. Kein Leistungsnachweis auf Zielhardware.

# Test66 · Nano auf gfx1151 · 24.12.2026

[Aktiver Zweig test66-strix](https://github.com/Griggelor/Qwen4-Rulith/tree/test66-strix) · [Testplan](TEST66.md)

**[Test66-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51464474260/artifacts/17716839893)** · [Einrichtung](START_HERE.md) · [Prüfsumme](PORTABLE.md) · [Roadmap](ROADMAP.md)

PASS für Windows-Bau, synthetische CPU-Tests, Archivabgleich und beide Scanner. NOT_RUN für Studio mit echtem Modell auf der Radeon 8060S. [Test65](FIELD65.md) bleibt der Gerätevergleich. Test63 R2 bleibt gesperrt.

## Verlauf

[Paketprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51464474260) abgeschlossen. Alle 335 Dateien sind einzeln abgeglichen. Der Zusatzversuch mit kleinem CPU-Modell ist vom auslieferbaren Paket getrennt.

[Isolierter Windows-HTTP-Test](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51463663711) PASS. Bei absichtlich unpassender Fortsetzung blieben 37 von 40 angebotenen Tokens erhalten. Beim exakten Wiederholungsfall waren es 47 von 47 in 16 Kopierrunden. Beide Ergebnisse wiederholten sich mit abgeschalteter Adaption. Im Schattenbetrieb gab es keine Kopierrunde und pro Testanfrage je acht MTP-Runden der Breiten 1, 2 und 3. Der explizite Seed sperrte die automatische Suche. Alle neun Antworten enthielten die erwarteten 64 Tokens. Die Testform verwendet synthetische F32-Gewichte, erzwungene Ausgabe und maximal drei Entwurfstokens. Die Messung belegt die Funktionsweise, keine reale Trefferquote.

[Serverbau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51462874506) und Sanitizer bestanden. Nur zwei Serverquelldateien unterscheiden sich von den Test64-Pins. Beide entsprechen den lokal erzeugten Hashes. Die lokale Montage aus zwei geprüften Archiven erhält alle 1.001 benannten Exporte. Die unveränderten Test65-Bildmodule und der ursprüngliche Test64-Vergleich bleiben getrennt. Sechs Auswertetests einschließlich Zeitabgleich bestanden.

[Linux-Prüfungen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51462874506) bestanden. Lokal stimmten 8.192 Ziehungsfolgen mit dem festgeschriebenen Ziel-Sampler einschließlich RNG-Zustand überein. Fünf Auswertertests und der Test65-Abgleich bestehen. Für einen getrennten Windows-HTTP-Versuch ersetzt ausschließlich der Testbau die Modell- und Geräteerkennung durch die kleine CPU-Form. Keine Ausgabe dieses Versuchs gelangt ins Paket.

Test65 hat im Feld neun Bilder ohne CPU-Rettung verarbeitet. Bei 1.663 MTP-Runden gab es keine aktive Wörterbuchrunde. Test66 trennt die Vorschläge und die Breitenwahl im geteilten Nano-Pfad. Bisherige Server- und Gerätebibliotheken bleiben als Vergleich erhalten.

# Test65 · Nano auf gfx1151 · 23.12.2026

[Aktiver Zweig test65-strix](https://github.com/Griggelor/Qwen4-Rulith/tree/test65-strix) · [Einrichtung](START_HERE.md) · [Prüfsumme](PORTABLE.md) · [Roadmap](ROADMAP.md)

**[Test65-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51455446385/artifacts/17713264213)** · [Paketprüfung und Scans](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51455446385) · [Numerik und Grenzen](TEST65.md)

PASS für Windows-Bau, synthetische Bildtests auf der CPU, MTP-Vergleich, unabhängigen Dateiabgleich und beide Scanner. NOT_RUN für die 8060S, echte Bildantworten und Geschwindigkeit. Die frühere Test63-Revision R2 bleibt gesperrt.

## Entwicklungsverlauf

[Erster Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51447735939) vor der Kompilierung abgebrochen. Der Importpfad zum bestehenden Bauwerkzeug ist an die neue Verzeichnistiefe angepasst.

[Zweiter Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51448276512) beim Kompilieren wegen einer Kollision mit dem Windows-Makro `small` gestoppt. Bezeichner umbenannt. Die lokale C++-Prüfung mit simulierter BLAS-Übergabe und die drei Auswertertests bestehen.

[Neubau der Bildmodule](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51448845395) bestanden. Vier Tests des Feldprotokolls bestehen lokal, einschließlich Abgleich mit den Serverzählern.

# Test64 · Nano auf gfx1151 · 23.12.2026

[Aktiver Zweig test64-strix](https://github.com/Griggelor/Qwen4-Rulith/tree/test64-strix) · [Start](START_HERE.md) · [Prüfsumme](PORTABLE.md) · [Roadmap](ROADMAP.md)

**Test64 für den Feldlauf.** [Test64-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51424375304/artifacts/17702200519) · [Prüfprotokoll](TEST64.md) · [Paket und Scans](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51424375304). PASS für 121 CPU-Tests, zusätzliche C++-Prüfungen, Windows-Bau, zehn synthetische Bildübergaben, 148 kontrollierte Werkzeugaufrufe und Vergleich der maximalen MTP-Tiefen 0 bis 3. Das erneut heruntergeladene Archiv stimmt in allen 335 Dateien mit dem lokalen Zusammenbau überein. Defender und ClamAV ohne Fund. NOT_RUN für den echten separaten Q8_0-Kopf, gfx1151-Parität, reale Bildantworten und Geschwindigkeit. Die frühere Test63-Revision R2 bleibt gesperrt.

## Entwicklungsverlauf Test64

1. R6-Quellstand lokal rekonstruiert und anhand der fixierten Hashes abgeglichen. Der [erste Windows-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51422393041) scheiterte am nicht unterstützten JSON-Zugriff. Korrektur mit dem vorhandenen Stringzugriff. [Windows-Server](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51423121146) PASS.
2. [Erster CPU-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51423121321) FAIL bei der noch leeren Python-Suite nach bestandenen C++-Prüfungen. Mit Auswerter [117 Tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51423436475) PASS, nach Erweiterung der Prüfungen [121 Tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51424014226) PASS.
3. [Paketdaten](../verification/test64/complete.json) und Prüfungen gegen den vorherigen Server abgeschlossen. Nur Server-DLL, Manifest und Starttext unterscheiden sich vom vollständigen R6-Paket. Die HIP- und MTMD-Bibliotheken bleiben exakt erhalten.

## Archiv Test63

# Test63 · Nano auf gfx1151 · 23.12.2026

[Vorgänger test63-strix](https://github.com/Griggelor/Qwen4-Rulith/tree/test63-strix) · [Einstieg](START_HERE.md) · [Alle Pakete und Prüfsummen](PORTABLE.md) · [Prüfprotokoll](../verification/test63/README.md) · [Roadmap](ROADMAP.md)

**R6 · Vorgänger.** [Nano Complete R6](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51410885721/artifacts/17695656875) · [Einrichtung](START_HERE.md) · [Prüfprotokoll](TEST63R6.md) · [49 Aufgaben](COVERAGE63R6.md). Ein Windows-Paket mit gezieltem F32-SGEMM im letzten Pixtral-FFN, integrierter Diagnose und erhaltenem Rückfall. [109 CPU-Tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51410885784) und [Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51410885721) bestanden. Zehn synthetische Bilder, 7.108 Positionen und gesunder Folgeaufruf. ZIP zurückgeladen, 335 Dateien identisch, Defender und ClamAV ohne Fund. Firefox, echte R6-GPU-Ausführung, Qualität und Leistung bleiben offen.

**R5 · [Erster erfolgreicher Bildchat auf gfx1151](FIELD63R5.md).** Sieben Antworten und zehn Bildübergaben vollständig. Der Nutzer bestätigt die richtige Erkennung des Zusatzbilds. Bei Bild 3 fing R5 eine ungültige GPU-Projektion ab. Der CPU-Pfad für Bild 3 bis 9 benötigte 134,58 der 243,70 s. 465,01 neue Positionen/s im langen Prefill und 31,09 Tokens/s über sechs lange Antworten. [Unverändertes Paket](PORTABLE.md) · [Bereichsschutz](TEST63R5.md) · [Nächster Versuch](ROADMAP.md)

**R4 · Gerätetest.** [Nano Complete R4](FIELD63R4.md) gebaut und [geprüft](TEST63R4.md). Der integrierte Bildtest erfasst gültige und ungültige Projektionen vor dem Ziel, der separate Nano-Kopf erhält wieder die PP62-Vorwahl. [Host](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51382343391) · [Paket und Scans](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51384851551) · [CPU-Prüfungen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51384851605). Erste zwei Bilder erfolgreich, beim dritten kontrollierter Abbruch.

**R3 · Gerätetest.** [R3 auf der Radeon 8060S](FIELD63R3.md) stoppt beim ersten Bild, Projektorzeile 3 an Position 41.548. Bis 41.544 sind alle 20 neuen Textblöcke und Übergaben gesund. Der Schutz verhindert Ausgabe und Speicherung. Ohne Projektor fünf erfolgreiche Antworten, 724,87 Tokens/s kalter Prefill bei 108.132 Tokens und 33,27 Tokens/s gewichtete Generation mit MTP. [Paketnachweis](PORTABLE.md).

**R2-Feldtest pausiert.** Firefox blockiert den Download mit einer Malwarewarnung. Bitte weder freigeben noch starten. Die lokal geprüfte Archivkopie entspricht dem [GitHub-Digest](PORTABLE.md). [Defender und ClamAV](FIREFOX63R2.md) meldeten keine Funde. Die Firefox-Einstufung bleibt ungeklärt. [R1-Gerätebefund](FIELD63R1.md).

**[R2 auf dem Gerät](FIELD63R2.md).** Kurzchat mit MTP 31,64 Tokens/s. Nach neun Bildern waren 3.072 von 3.072 Werten im Übergabezustand ungültig. Der Schutz pausierte MTP, die Antwort musste abgebrochen werden. Ein weiterer Prompt mit 751.174 Einträgen wurde vor der Generierung abgelehnt. Numerische Integrität und Eingabegröße zuerst klären.

[OmegaLoop](OMEGALOOP63.md) konkretisiert die Versuche L2/R2/R5 zur Entscheidung über den nächsten Vorschlag. Stand ist eine Rechnung mit R1-Daten, die Geräteprüfung steht aus.

| Status | Nachweis |
| --- | --- |
| PASS | R5 · [Archiv und Prüfsumme](../verification/analysis63/complete-r5.json), 59 CPU-Tests, isolierte Überlauf- und Trennertests, neun Bilder, vorhandene Regressionen und beide Scans. |
| PASS | R5 · Studio auf gfx1151 mit neun Bildern im Verlauf und einem Zusatzbild. Inhalt des Zusatzbilds laut Nutzer richtig erkannt. |
| FAIL | R5 · Reiner GPU-Pfad bei Bild 3. Die CPU hat alle sieben betroffenen Blöcke übernommen. |
| NOT_RUN | R5 · Gepaarter Durchsatz, vollständige gfx1151-Parität, kalte 131.072 Positionen und Firefox. |
| PASS | R4 · [Artefaktdaten](../verification/analysis63/complete-r4.json), Archivabgleich, 56 CPU-Tests, vier HTTP-Bildfälle, zehn isolierte Wiederholungsfälle, acht Startprofile, bisherige Regressionen und beide Scans. |
| PASS | R4 · PP62-Dispatch und erster ROCm-zu-CPU-Wechsel. Zwei vollständig verarbeitete Bilder. |
| FAIL | R4 · Zeile 449 im dritten Bild auf CPU vollständig NaN. Keine Antwort. |
| PASS | R3 · [CPU-Referenzen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51363914969) und [Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51363914699) einschließlich der beiden Scans des ausgelieferten SHA-256. |
| PASS | R3 · [Artefaktdaten](../verification/analysis63/complete-r3.json) und [Prüfprotokoll](../verification/test63/README.md). Ungültige Zielwerte abgefangen und Folgeanfragen auf synthetischem Nano geprüft. |
| FAIL | R3 · Erste Bildübergabe abgebrochen, keine gültige Bildantwort. |
| PASS | R3 · Schutz vor Ausgabe, Slotbereinigung und Speicherverweigerung im Fehlerfall. Fünf Textanfragen mit MTP und gesunder Slot gespeichert. |
| NOT_RUN | R3 · CPU/ROCm-Vergleich desselben Bildes, Kaltlauf mit 131.072 Positionen, Qualitätsvergleich. Firefox-Einstufung offen. |
| FAIL | R2-Bildantwort bei 115.132 Positionen. Separater Folgeversuch überschritt 262.144 Plätze. |
| PASS | R2 pausierte den fehlerhaften Draft ohne erneuten Sampler-Assert. In R2 fehlte noch die Prüfung der Zielausgabe. |
| BLOCKED | Weitere Verteilung von R2 wegen ungeklärter Firefox-Warnung. |
| PASS | R2, [Windows-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51346861973) mit defektem synthetischem Draft-Kopf, drei Antworten mit identischen Zieltokens, anschließend gesunder Server. Werkzeug-, Vorlagen- und Rollback-Prüfungen sowie erneute Archivkontrolle bestanden. |
| FAIL | R1, erster MTP-Vorschlag nach 115.132 frischen Positionen inklusive neun Bildern. Drei kürzere Antworten ohne und mit MTP erfolgreich. |
| FAIL | Erste Complete-Ausgabe im Feld, drei Abbrüche vor der ersten Anfrage. Keine Leistungsmessung. |
| PASS | R1, [Windows-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51342436724) mit öffentlicher GGUF-Vorlage auf synthetischem Modell, unveränderten Promptbytes gegenüber Kontrollfall, 148 Werkzeugfällen, Rücknahme sowie Archivprüfung nach Download. |
| PASS | [Erster Complete-Bau auf Windows](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51333832629) mit Übersteuerung und Rücknahme, identischen synthetischen Tokenfolgen gegenüber Studio, Präfixnutzung und 148 kontrollierten Werkzeugaufrufen. GitHub-ZIP nach Download vollständig geprüft. |
| PASS | [53 Python-Tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51334054622) einschließlich 16 Auswertetests. [Windows-HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51318714682), synthetischer 130k-Texttest, PNG und getrennte Zulassungsprüfung aus der Basis. |
| FAIL | [D1 mit 1.536 Vorzeichenspalten](../verification/test63/head/README.md) verlor im synthetischen Einzelversuch den besten Kandidaten. Der volle Zielkopf bleibt aktiv. |
| NOT_RUN | 92 Gerätefälle im IndexCheck, HIP-Parität, TTFT und Durchsatz bei 131.072 frischen Textpositionen, bestätigte reale Aufgabe und gepaarter Gufo-Vergleich. |
| BLOCKED | Aktive Mischvorschläge, neue Samplerzweige, TensorFold-Gewichte und automatische Übernahme der Versuchspfade bis zu den [jeweiligen Nachweisen](NANO_BACKLOG63.md). |

## Chronik Test63

23.12.2026 · [Nano Complete R6](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51410885721/artifacts/17695656875) · [Einrichtung](START_HERE.md) · [Prüfprotokoll](TEST63R6.md) · [49 Aufgaben](COVERAGE63R6.md). Ein Windows-Paket mit gezieltem F32-SGEMM im letzten Pixtral-FFN, integrierter Diagnose und erhaltenem Rückfall. [109 CPU-Tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51410885784) und [Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51410885721) bestanden. Zehn synthetische Bilder, 7.108 Positionen und gesunder Folgeaufruf. ZIP zurückgeladen, 335 Dateien identisch, Defender und ClamAV ohne Fund. Firefox, echte R6-GPU-Ausführung, Qualität und Leistung bleiben offen.

23.12.2026 · Beide nativen Windows-Bauten und [108 CPU-Tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51409173731) bestanden. R6 wird aus drei DLLs und dem R5-Bestand zusammengesetzt. Modellfreie Projektion in Originalgröße, neun Bilder und Zusatzbild, Rücknahme, Werkzeug- und Paketkontrollen sowie beide Scans angestoßen. Expertenproben nach Rolle, Breite, Zeilen und Ordinal ergänzt. Radeon-Abnahme offen.

23.12.2026 · [Windows-Server](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51406496135) und [CPU-Referenzen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51407491254) bestanden. 1.001 bisherige Serverexporte erhalten. [Alle 49 Aufgaben](COVERAGE63R6.md) einzeln eingeordnet. Neue Prüfungen für I3, C++-Zulassung und zehn Bildübergaben lokal bestanden. HIP-Gerätetest ausstehend.

23.12.2026 · Getrennte Auswertung für [Prefill](PREFILL63R6.md) und [MTP](DECODE63R6.md). CPU-Prüfungen für den HIP-Guard, F16-Grenzen, [Kopfauswahl](FILTER63R6.md), [Routen](LAYOUT63R6.md), [Kandidaten](CANDIDATES63R6.md) und DFlash2-Positionsgrenzen. Zwei synthetische Ausreißer erzeugen im Split-Modell 4.096 ungültige Ausgänge. Die F32-Kontrolle bleibt endlich. Noch kein Gerätebeleg.

23.12.2026 · Der erste Serverbau stoppte vor dem Kompilieren wegen eines fehlenden Python-Imports. Import korrigiert und Einstieg lokal geprüft. HIP-Bau läuft unabhängig weiter. R5 bleibt der Vergleichsstand.

23.12.2026 · HIP- und Serverbau getrennt gestartet. Gemeinsame Zeitbasis für GPU-Proben sowie Draft, Ziel, Nachführung und Sampler. Begrenzte adaptive Breite für den separaten Q8_0-Kopf nur mit ausdrücklicher Vorwahl im Labor. R5 bleibt der Vergleichsstand. Geräteprüfung offen.

23.12.2026 · Nativer Windows-Bau für den letzten Pixtral-FFN-Schritt vorbereitet. Direkter F32-SGEMM-Pfad für die markierte Matrix, erste ungültige Patchposition, getrennte GPU-Stichproben nach Zeilenzahl und Produktform. R5 bleibt der geprüfte Rückfallstand. GPU-Abgleich offen.

23.12.2026 · [R5-Feldmessung](FIELD63R5.md) mit 7.108 Bildpositionen und bis zu 129.441 belegten Positionen. [Reproduzierbare Auswertung](../verification/analysis63/field63r5.py) und [Zahlen](../verification/analysis63/field63r5.json). [61 Tests in acht Gruppen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51397227405) bestanden. Die CPU-Wiederholung funktioniert. Die letzte FFN-Abwärtsprojektion auf der GPU liefert bei Bild 3 trotz endlichem Eingang 4.096 ungültige Werte. Den ausgeführten Kernel ermitteln und gegen F32 prüfen.

23.12.2026 · Der [Auswerter](../verification/test63/metrics/analyze.py) akzeptiert die automatische PP-Vorwahl ab R3 und das frühere feste Profil getrennt. 24 lokale Metriktests bestanden. R5-Gerätelog mit zehn Startoptionen und 1.948 Runden abgeglichen. Der Messlauf bleibt diagnostisch.

23.12.2026 · [Nano Complete R5](START_HERE.md) gebaut und [verifiziert](TEST63R5.md). Künstliche F16-Ausreißer in R4 reproduziert, in R5 exakte Übereinstimmung mit der F32-Kontrolle. Alle neun Bilder und 7.017 Bildzeilen im synthetischen HTTP-Lauf erfolgreich. [Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51389879153) · [R4-Reproduktion](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51390260396) · [CPU-Prüfungen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51391290001) · [Windows und Scans](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51391739180). Der reale GPU-Lauf steht aus.

23.12.2026 · [Erster R5-Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51391201826) bestätigt je 109.696 korrekte Werte in beiden Überlauffällen und beim kleinen Kontrollsignal, maximale Differenz 0. Der historische Vorlagentest erwartete fälschlich das alte Parserproblem vom bereits reparierten R4. Jetzt dient wieder das ursprüngliche Complete als Negativkontrolle. Zusätzlich neun Bilder mit 7.017 Medienplätzen in einer Anfrage prüfen.

23.12.2026 · [Gerätetest R4](FIELD63R4.md) ausgewertet. Die CPU-Projektionen dauerten zusammen 66,229 s. [R5-Auswertung](../verification/test63/metrics/vision_r4.py) trennt Beträge über 65.504, Überlauf bei Rundung ab 65.520 und tatsächliche nicht endliche Werte. 22 lokale Auswertetests erfolgreich. [Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51391201826) gestartet.

23.12.2026 · Im [unveränderten R4](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51390260396) mit ausschließlich endlichen Eingaben exakt die vorgegebenen Zeilen 3 und 449 als jeweils vollständig ungültig reproduziert. F32-Gegenproben erfolgreich. [R5-MTMD](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51389879153) gebaut, Quellen und Imports geprüft. Integrierter A/B-Paketlauf gestartet.

23.12.2026 · [Windows-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51389879153) läuft. Zwei künstliche Bilder mit jeweils einer gezielt aktivierten Patchgruppe und endlichen Gewichten als [Reproduktion](../verification/test63/r5/overflow_http.py) für den ursprünglichen R4-Server vorbereitet. Die beiden Positionen sind im Versuch vorgegeben.

23.12.2026 · R4 · Die GPU lieferte 3.072 NaN in Bild 1, Zeile 3. Die CPU mit deaktivierter Vision-FA rettete Bild 1 und verarbeitete Bild 2. Beim dritten Bild enthielt Zeile 449 auf der CPU ebenfalls 3.072 NaN. PP62-Dispatch bestätigt. R5 prüft den F16-Wertebereich in Pixtral und den Bildtrenner. Die exakte erste defekte Operation im Feld ist offen.

23.12.2026 · [Nano Complete R4](START_HERE.md) gebaut und [geprüft](TEST63R4.md). Der integrierte Bildtest erfasst gültige und ungültige Projektionen vor dem Ziel, der separate Nano-Kopf erhält wieder die PP62-Vorwahl. [Host](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51382343391) · [Paket und Scans](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51384851551) · [CPU-Prüfungen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51384851605). Gerätetest mit Bildern ausstehend.

23.12.2026 · [Erster R4-Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51384461911) erreichte HTTP 200 mit 857 Bildzeilen. Die erwartete optionale CLIP-Infozeile fehlte. Das Prüfskript kontrolliert nun die Geräteliste des Servers, den Konfigurationsmarker und vorhandene CLIP-Meldungen. Alle vier Fälle liefern eigene Diagnosen. Keine Änderung der Laufzeitdateien.

23.12.2026 · Windows-Server gebaut. [Pakettest](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51384461911) gestartet. [Auswertung für Bildblöcke](../verification/test63/metrics/vision_r4.py) trennt Vorwahl, geprüfte Zeilen, Decode, Wiederholung und Abbruch vor Ausgabe. Alle 19 lokalen Auswertetests bestanden.

23.12.2026 · [R4-Host](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51382343391) auf Windows gebaut. Quellstände und Importsymbole abgeglichen. Der lokale Test der Wiederholung bestand zehn Szenarien einschließlich zweier Bilder, ungültiger CPU-Ausgabe und ausgeschalteter Wiederholung. Paketlauf mit synthetischen Pixtral-Gewichten und PNG sowie vollständigen R3-Gegenproben angefordert.

23.12.2026 · Vorprüfung aller Bildblöcke, automatischer CPU-Zweitversuch mit unveränderten Eingabeblöcken und erneute PP62-Vorwahl für getrennten Kopf implementiert. Windows-Bau gestartet. Noch keine Gerätefreigabe.

23.12.2026 · [R3 auf der Radeon 8060S](FIELD63R3.md) stoppt beim ersten Bild, Projektorzeile 3 an Position 41.548. Bis 41.544 sind alle 20 neuen Textblöcke und Übergaben gesund. Der Schutz verhindert Ausgabe und Speicherung. Ohne Projektor fünf erfolgreiche Antworten, 724,87 Tokens/s kalter Prefill bei 108.132 Tokens und 33,27 Tokens/s gewichtete Generation mit MTP. Als Nächstes Projektorausgang vor dem Zielgraphen messen und CPU gegen ROCm am selben Bild vergleichen.

23.12.2026 · Ein Paket [Test63-Nano-Complete-R3.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51363914699/artifacts/17674024881) für den [R3-Bildtest](START_HERE.md). [Windows, CPU und Scans](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51363914699) bestanden. [Zielschutz, Folgezustand, Prefill-Vorwahl und Kontextdiagnose](TEST63R3.md) umgesetzt. Erste ungültige Rechenoperation auf gfx1151, Geräteparität und Durchsatz bleiben offen.

23.12.2026 · [Erste Wiederanlaufprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51363589898) mit und ohne MTP nach Pufferlöschung erfolgreich. Nach dem zweiten Abbruch wurden 141 gesunde Einträge aus dem vorigen Erfolg wiederverwendet. Für diese Gegenprobe Cache deaktivieren und 141 neu verarbeitete Zeilen verlangen. Tests gegen ungültige rohe Logits bestanden.

23.12.2026 · [Gegenprobe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51361659925) reproduziert den Folgefehler sowohl mit als auch ohne MTP. Sechs Startprofile, Slots vor Fehler und 148 Werkzeugfälle bestanden. [Neuer Host](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51361524900) mit vollständiger Pufferlöschung gebaut und Quellstand abgeglichen. Zusätzlicher Test mit getrennter Modell- und Kopfdatei, Endzeile 520 von 521 und beiden Samplingprofilen gestartet.

23.12.2026 · Gesunden Referenzwert vor der Fehlerprovokation ergänzen, nach jedem Abbruch identische Antwort und leeren Cache prüfen. Gegenprobe mit bisherigem Host parallel zum Neubau. Ohne bestätigte Pufferlöschung keine Auslieferung.

23.12.2026 · [Pakettest](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51361182148) fand einen reproduzierbaren Folgefehler. NaN ab Zeile 32 abgefangen, null Ausgabetokens, Speicherung abgewiesen. Trotz entfernter Sequenz zeigte der gesunde Folgeprompt ab Zeile 0 wieder NaN. Nach Abbruch im Einzelbetrieb auch die zugrunde liegenden Speicher von Ziel und Draft synchronisieren und löschen. Neubau für denselben Gegenversuch.

23.12.2026 · [Windows-Host](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51359926124) und [CPU-Kontrollen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51359926110) bestanden. Lokaler Abgleich aller vier Serverquellen, 23 Windows-Binärdateien und 4.321 lokaler Importe bestanden. Synthetische Prüfung der 857-, 509- und 521-Zeilen-Blöcke bestanden. Pakettest mit gezielten Fehlern, gesunden Folgeanfragen und Scans gestartet. Noch kein Feldpaket freigegeben.

23.12.2026 · [Erster R3-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51359005745) im JSON-Zähler fehlgeschlagen. Auf die vorhandene Text-API korrigiert, Slotformat mit Versions- und Längenprüfung, Vergleich der übertragenen MTP-Zeile und Prüfung der Projektorwerte ergänzt. [CPU-Prüfungen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51359005499) bestanden. Neuer Hostlauf angefordert.

23.12.2026 · R3 prüft Nano-Zielzeilen und Logits vor der Ausgabe und trennt den gruppierten Prefill nach Modellvariante. [Windows-Bau der Hostbibliotheken](../.github/workflows/test63-host-r3.yml) angefordert. Lokale Quellprüfung bestanden. Laufzeitergebnis offen.

23.12.2026 · [Zwei R2-Prozesse](FIELD63R2.md) mit drei Anfragen ausgewertet. Das zusätzliche R1-Duplikat wurde ausgeschlossen. [Messwerte](../verification/analysis63/field63r2.json) und [lokale Prüfung](../verification/analysis63/field63r2.py) ergänzt. Ursache der ungültigen Zielübergabe und Größe des Folgeprompts getrennt untersuchen.

23.12.2026 · [R2-Analyse](FIREFOX63R2.md) mit Prüfung der SHA-256-Werte und des DLL-Unterschieds. [ClamAV](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51350290219/job/158643902687) meldet 0 von 336 Dateien infiziert. [Defender](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51351126861/job/158646752425) meldet ausdrücklich keinen Fund an allen vier Prüfstellen. Feldlauf bleibt pausiert.

23.12.2026 · [Erster Scan](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51350290219) meldete bei Defender trotz übersprungenem ZIP einen erfolgreichen Job. Die neue Prüfung fordert einen ausdrücklichen Befund für ZIP, Verzeichnis, Hostbibliothek und Starter. Firefox-Sperre bleibt bestehen.

23.12.2026 · [OmegaLoop](OMEGALOOP63.md) anhand von 503 R1-Runden bewertet und im [Arbeitsvorrat](NANO_BACKLOG63.md) eingeordnet. Keine Änderung der Engine oder der 49 Abnahmestände.

23.12.2026 · Firefox blockierte den R2-Download. Feldlauf pausiert, aktive Downloadempfehlung entfernt. [Zusätzliche Scanprüfung](../.github/workflows/test63-r2-scan.yml) des unveränderten Archivs und der entpackten Dateien ohne Start der enthaltenen Programme eingerichtet. Bewertung offen.

23.12.2026 · [Test63-Nano-Complete-R2](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51346861973/artifacts/17667713112) als ein ZIP hochgeladen, heruntergeladen und erneut geprüft. Bei ungültiger Zeile pausieren weitere Vorschläge bis zum nächsten Antwortbeginn. Keine automatische Breitenänderung bei gültigen Verteilungen. [Prüfsumme](PORTABLE.md).

23.12.2026 · [R1-Gerätebefund](FIELD63R1.md) und [R2-Hostbau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51345895978). Lokale Prüfung des Schutzes mit leeren, maskierten und nicht endlichen Werten sowie neun Präfixfällen bestanden. Windows-Prüfung mit künstlich defektem MTP-Kopf vorbereitet.

23.12.2026 · Jinja-Start gelungen. Erster langer Bildlauf endet im Draft-Sampler bei fehlendem endlichem Anfang der Kandidatenliste. Zwei kurze MTP-Antworten mit 24,02 und 24,04 Tokens/s, eine separate Zielantwort mit 30,22. R2 schützt den Einzelslot von Nano und lässt bereits gültige Vorschläge verifizieren. Ursache der ungültigen Zeile und Gerätekontrolle offen.

23.12.2026 · [Lemonade und Gufo 0.44](GUFO63.md) als externe warme Vergleichsmessung dokumentiert. Lange Antwort mit 49,1 Tokens/s bei 1.665 Ausgabetokens und 826 Runden. Sechs Kontextablehnungen im Ausschnitt. Kein Messwert für kalten 130k-Prefill. Keine Änderung an R1.

23.12.2026 · [Test63-Nano-Complete-R1](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51342436724/artifacts/17667695504) nach vollständigem Wiederholungslauf exportiert und unabhängig geprüft. Nur die Hostbibliothek, Startdatei und das Manifest ändern sich. [Prüfsumme](PORTABLE.md). Die adaptive Breite bleibt beim separaten Draft deaktiviert.

23.12.2026 · [Erster R1-Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51342147653). Eingebettete Vorlage mit drei Betriebsarten und 148 Werkzeugfällen bestanden. Anschließend scheiterte die Ausgabe des Referenzlogs der alten Version in Python mit CP1252. Kein Export. UTF-8 wie im bisherigen Windows-Ablauf gesetzt, vollständige Wiederholung mit unveränderten Binärdateien.

23.12.2026 · [Kontrolllauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51340905590) reproduzierte den Fehler mit dem unveränderten ersten ZIP. Eine Klammerung des Vorzeichens nur im Kontrollmodell genügte für eine erfolgreiche Generierung. R1 ändert den Parser in der Hostbibliothek. Erneute Paketprüfung läuft.

**23.12.2026 · [Startkontrolle](../verification/test63/template/regression.py) ergänzt.** Das alte Paket erhält ein kleines synthetisches GGUF mit der unveränderten öffentlichen Vorlage. Kontrollfall mit geklammertem Vorzeichen ausschließlich im Test. Sollwerte sind Start, gerenderte Chats einschließlich Werkzeugdefinition und eine kurze HTTP-Generierung. Ergebnis ausstehend.

**23.12.2026 · [Öffentliche Nano-Vorlage](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51340312563) geprüft.** 10.060 Byte, Zeile 114 enthält `else -1`. Der Lexer behandelt Schlüsselwörter als Bezeichner. Im Parser sind Vorzeichen an einer Operandenposition erlaubt. [Separater Bau der Hostbibliothek](../verification/test63/template/common63.py) vorbereitet. Reproduktion und Gegenprobe ausstehend.

**23.12.2026 · Nano-Complete, Start mit UD-Q4_K_XL FAIL.** Drei Abbrüche beim Parsen der Chatvorlage (`Unexpected token: - of type 21`), mit und ohne Projektor, mit Lookup oder separatem Q8_0-MTP. Keine Anfrage, kein Durchsatz. Feldtest bis zur Korrektur pausiert. [Metadatenprüfung](../verification/test63/template/public.py) für die öffentliche GGUF-Vorlage vorbereitet. Keine privaten Daten im Repository.


23.12.2026 · [Test63-Nano-Complete](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51333832629/artifacts/17663690541) als einziges Feldpaket gebaut und [geprüft](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51333832629). Einmal entpacken, bisherigen Nano-Chat ausführen, Serverlog privat sichern. Alle zehn Vorwahlen und ihre Überschreibungen geprüft. 53 CPU-Tests im [erweiterten Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51334054622) bestanden. Das Diagnoseprofil kann die Geschwindigkeit beeinflussen. Die bisherigen getrennten Pakete bleiben intern verfügbar.


23.12.2026 · Erste Auflage auf [550d20d](https://github.com/Griggelor/Qwen4-Rulith/commit/550d20da5e8209a9d74e073925e1342800d3148a). [Engine-Diff](../research/test63/engine.patch), [Messwerkzeuge](../verification/test63/metrics/README.md), [Samplerprüfung](../research/test63/mix/README.md), [Indexer](../research/test63/index/README.md). Diagnose, gemischter Schattenvergleich, gepackter Indexer und kurzer K/V-Gather separat schaltbar. Der Standard verändert die Vorschläge und das Sampling nicht. Keine Freigabe über CPU-Ergebnisse.


23.12.2026 · [Zustands- und Werkzeugreferenz](../verification/test63/replay/README.md), [PP-Planer](../verification/test63/prefill/README.md), [Runden- und Expertenbilanz](../verification/test63/metrics/README.md). Die erste HIP-Kompilierung wurde separat gestartet. Keine Messung am Benutzergerät.

23.12.2026 · [43 CPU-Tests in CI](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51320640348) bestanden. Lokal sechs zusätzliche Fälle für die [Paarbildung](../verification/test63/metrics/README.md) und den [Vierkopfvergleich](../verification/test63/tiles/README.md). [Vier unveränderte Quellfunktionen](../verification/test63/sampling/README.md) separat kompiliert und mit synthetischen Ziehungen geprüft. Doppelte IDs innerhalb einer Vorschlagsverteilung liefern nur den ersten Eintrag und sind für einen neuen Pfad ausgeschlossen.

23.12.2026 · [49 Python-Tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51321260237) auf dem erweiterten Stand bestanden. Windows-CPU-Tests für Werkzeugrouten, unabhängiges Rücklesen, 130k-Text und PNG sowie ein eigener [Einlass- und Rundentest](../verification/test63/windows/trace.py) vorbereitet. Der kleine Zulassungsversuch verwendet eine getrennte Testkopie.

23.12.2026 · [Windows-HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51318714682) bestanden. Acht DLLs und beide GitHub-Archive für die [unabhängige Kontrolle](../verification/analysis63/artifacts.json) festgeschrieben. [Zulassung und Rundenbilanz](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51321733372) sowie [Werkzeuge, langer Text und PNG](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51321733201) bestanden. 148 kontrollierte Aufrufe mit 20 isolierten Speicherungen und 108 gezielten Unterbrechungen. 130.000 frische synthetische Textpositionen auf CPU.

23.12.2026 · [IndexCheck](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737294) gebaut, zwei CPU-Kontrollen aus dem fertigen Archiv bestanden. [Statische Auswertung](../verification/analysis63/INDEX_ISA.md) der hashgeprüften HIP-DLL bestätigt kleinere LDS-Belegung und höhere F16-Registerzahl. Keine GPU-Messung.

23.12.2026 · [Paketprüfung und Varianten](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737134) bestanden. Vollständige Windows-Pakete und [Prüfsummen](PORTABLE.md) dokumentiert. [Anwendung, Rückweg und Einschränkungen](BUILD63.md). Nano-Duo nach dem Upload separat heruntergeladen, alle Dateihashes, drei Unterschiede zur Basis und beide Vorwahlen erneut bestätigt. Dieser frühere Plan für die Einzelvergleiche ist durch Complete als einzigen Feldversuch abgelöst.

## Archiv bis Test62

### Stand Test62 · test62-strix · 23.12.2026

[Test62-Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033583134/artifacts/17539355867) · [Test62-Nano-PP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040670955/artifacts/17538064183) · [Test62-Nano-MTP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040670955/artifacts/17539318519)

[Einstieg](START_HERE.md) · [Prüfsummen](PORTABLE.md) · [Schalter und Grenzen](BUILD62.md) · [Messwerte](../verification/test62/engine/README.md) · [Roadmap](ROADMAP.md)

| Status | Gegenstand |
| --- | --- |
| PASS | Übergabeprüfung für [Test63](ROADMAP.md). Alle drei Test62-Artefakte mit den dokumentierten GitHub-Metadaten abgeglichen, Feldraten nachgerechnet und beide synthetischen CPU-Prüfblöcke reproduziert. Alle 49 Arbeitspakete bleiben offen. |
| PASS | [Mehrschrittanalyse](NANO_MULTISTEP63.md) und [synthetische CPU-Gegenproben](NANO_LAB63.md). Vier Eingaben am synthetischen Ausgabekopf, 4.374 Fälle im kleinen Baummodell. [49 Arbeitspakete](NANO_BACKLOG63.md) einschließlich 15 neuer Versuche. |
| NOT_RUN | Echte Kandidatenauswahl, TensorFold-Gewichte, Verteilungsparität im Server und neue Leistungsmessungen auf gfx1151. Pakete unverändert. |
| PASS | [Test62-Quellvergleich](NANO_TRACE63.md) mit 152/152 Sollwerten und [CPU-Modellen](NANO_PROOFS63.md) für Vorschlag, WMMA-Belegung und Auswahl. [34 ursprüngliche Arbeitspakete](NANO_BACKLOG63.md) vorbereitet. |
| NOT_RUN | [Nano-Analyse](NANO_HW63.md) mit Gufo #2350 und [Flash Next mit #2366](FLASH_PP63.md) dokumentiert. Neue GPU-Zeiten, Parität und Test63 stehen aus. |
| PASS | [Gufo-Integration in OwnGufo](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/STATUS.md) übergeben. Die Rulith-Bauprogramme und Test62-Pakete bleiben unverändert. |
| PASS | [Windows-HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033583134) von [d66da40](https://github.com/Griggelor/Qwen4-Rulith/tree/d66da40f357372ab1dc7035424cfee2b59e15047), Startkontrollen des entpackten Servers und [unabhängiger Abgleich mit den beiden Varianten](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040670955). |
| PASS | [Gruppen und Masken](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51035731149), [Breiten unter Tabellenlimits](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51034946477), [Werkzeuge und Logits](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033890191) und [130k mit Bildern](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033890361) auf synthetischen CPU-Daten. |
| PASS | [Erste Studio-Feldserie](FIELD62.md) mit realen Gewichten auf der 8060S. Drei Varianten, 22 regulär beendete Antworten, PP-Dispatch und adaptive MTP-Vorschläge in den jeweiligen Varianten bestätigt. |
| UNQUALIFIED | 134.073 frische Positionen mit neun Bildern. Bester Aufbau 991,39 PP und höchste mittlere Ausgabe 33,54 TG in verschiedenen Läufen. Das Leistungsziel wurde in keinem Feldlauf erreicht. |
| NOT_RUN | Exakter 131.072-Zieltest mit Wiederholungen, numerische Geräteparität, kombinierte Varianten und unabhängige Prüfung der dauerhaften Wirkung bei Home Assistant. |

## Chronik Test62

23.12.2026 · **Übergabeprüfung vor Test63** am [Dokumentationsstand cb1e6b2](https://github.com/Griggelor/Qwen4-Rulith/commit/cb1e6b23fd2820a5a1bad9eaf0772fa3ca97c120). Für die drei [Test62-Pakete](PORTABLE.md) stimmen Artefakt-ID, Größe und SHA-256 des äußeren Archivs mit den GitHub-Actions-Metadaten überein. Kein erneuter Download. Aus den [Aggregaten](../verification/analysis62/field62.json) für alle drei Varianten PP, TG, Ertrag und Rundenzeit reproduziert. Nano-PP ergibt 2.826 Folgetokens in 1.321 Runden und 91.021,545 ms, also 31,05 TG. [Rechenprüfungen](NANO_PROOFS63.md) und [Labor](NANO_LAB63.md) mit aktiven Assertions bestanden, alle 42 Ausgabezeilen des Labors identisch. [Roadmap](ROADMAP.md) um die Voraussetzungen für R2 ergänzt. **NOT_RUN** für neue Geräteversuche, Serverparität und Test63-Bau. Engine und Profile unverändert.

23.12.2026 · **Nano und gemeinsame Verifikation.** [Auswertung](NANO_MULTISTEP63.md) von Basalt #4079/#3741, Gufo #1810, TensorFold und vier Forschungsarbeiten. [CPU-Prüfung](NANO_LAB63.md) mit reproduziertem Ergebnis. Die untersuchte sichere 1/2-Bit-Schranke schloss im synthetischen Test keine IDs aus. Der kleine Baum reproduzierte die serielle Verteilung, ein bewusst fehlerhaftes Auswahlverfahren lieferte 75 statt 50 %. 15 [Arbeitspakete](NANO_BACKLOG63.md) ergänzt. Als Erstes Messung und kurze MTP-Kette mit Textfortsetzung. Die Ziele 100–130 TG und 2.500–3.000 PP gelten für getrennt ausgewiesene Lastklassen. Keine Änderungen an Engine, Profilen, Paketen oder Studio.

23.12.2026 · **Vertiefung Nano.** [Quellbefunde](NANO_TRACE63.md) und [Backlog](NANO_BACKLOG63.md). Test44 mit 96/96 und Test62 mit 152/152 übereinstimmenden Sollwerten rekonstruiert. [CPU-Prüfungen](NANO_PROOFS63.md) mit 27.225 Verteilungspaaren, 19.920 Zuordnungen und 35 Auswahlfällen bestanden. Gufo #2350 bei `a24cc279` und [#2366](FLASH_PP63.md) bei `d8c50494` nachgeprüft. Vorrang für Vorschlagskopf und gemeinsame Zielprüfung. Schwelle bei 131.072 KV-Zellen isolieren. Keine Änderung an Engine, Profilen, CI oder Paketen. Native und GPU-Prüfung der Entwürfe NOT_RUN.

23.12.2026 · **Priorität auf Nano korrigiert.** [Nachrechnung, Kernelpfade und Messplan](NANO_HW63.md) sowie [Roadmap](ROADMAP.md). Bei etwa 90k unterscheiden sich zwei lange Antworten um 24,66 ms je Runde bei fast gleicher Ausbeute. Test62-Nano-PP braucht bei 134.073 Positionen noch 68,20 s weniger bis zum Ziel. GDP- und Attention-Wechsel bei kleinen Zielgraphen sowie die MMQ-Grenze 3.276/3.277 prüfen. Gufo #2350 für Nano-PP und #2366 für Flash-Decode separat bewertet. Keine Änderung der Software oder Profile.

23.12.2026 · [Frühere Muse-Analyse, Priorisierung korrigiert](MUSE_HW63.md). Die breite Rulith-Route ist bereits Bestandteil der Test44-Basis. Ihr Anteil in Test61 bleibt offen. Verifikation und Gewichtslayout getrennt vom Ertrag der Vorschläge bewerten. Der zusätzliche Flash-Plan führt Text und den kalten Bildverlauf separat. Ausschließlich Quellenprüfung, Nachrechnung und Dokumentation.

23.12.2026 · [Prüfung der Nano-Verfahren für Test63](ROADMAP.md#nano-in-rulith-beschleunigen). Bei ähnlicher Ausbeute pro Verifikationsrunde liegt im beobachteten Agentenvergleich die Zeit je Runde auseinander. Priorität haben der direkte Zugriff auf K/V bei kleinen Zielgraphen, die Messung der Experten- und GDP-Kosten und die getrennte Prüfung des Samplers. Die [neue Flash-Messung](https://github.com/Griggelor/OwnGufo/blob/3534ca684dbe9b28393442b54c65ea1919638699/integrations/stock-studio/FIELD64.md#lemonade-mit-mtp) ergibt keinen belastbaren Vorteil im Text-Decode gegenüber Test60. Flash Next mit EXL3 bleibt geschützt. **NOT_RUN** für neue Geräteversuche. Keine Änderung an Engine oder Test62-Paketen.

22.12.2026 · Gufo ist nach **[OwnGufo](https://github.com/Griggelor/OwnGufo/tree/studio/integrations/stock-studio)** umgezogen. [Windows-Pakete](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/PORTABLE.md) · [Roadmap](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/ROADMAP.md) · [Prüfstand](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/STATUS.md). [Eigenständige Windows-Pipeline](https://github.com/Griggelor/OwnGufo/actions/runs/51073481578) geprüft. Die [früheren Gufo-Rezepte](https://github.com/Griggelor/OwnGufo/tree/studio/integrations/history/g63) bleiben im Archiv verfügbar. [Chronik bis G63c](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/G63.md) und [Lemonade-Messungen](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/FIELD62.md) werden im Fork weitergeführt. Die historischen Test62-Daten bleiben hier erhalten.

22.12.2026 · [Nano-Sampling](FIELD62.md#nano-sampling-im-studio-vergleich) mit Mistrals Modellkarte und dem Eingabefeld von Studio abgeglichen. In allen drei Feldläufen Präsenzstrafe 1,5 über 64 Tokens. Qualitätsvergleich mit neutralen Strafen und Mistral-Profil **NOT_RUN**. Keine Änderung der Pakete oder Nutzereinstellungen.

22.12.2026 · [Feldvergleich](FIELD62.md) und [Prioritäten für Test63](ROADMAP.md). Nano-PP spart 73,17 s im kalten Aufbau. Adaptive Breite und ausgelassene Sampler-Kopien verkürzen zusammen die Runden bei geringerer Ausbeute, +4,13 % TG beobachtet. 34 kleine Zielgraphen zeigen kompakte K/V-Auswahl ohne Fusion. [Analyse](../verification/analysis62/README.md) lokal **PASS** für Reihenfolge, acht Negativkontrollen und fünf bestehende Tests. Nur aggregierte Zähler. Build, Standardwerte und Pakete bleiben unverändert.

22.12.2026 · Nach dem Upload alle drei Pakete erneut über GitHub heruntergeladen. **PASS** für äußere und innere Hashes, die vollständigen Dateiverzeichnisse, 152 Quellnachweise, alle acht neu gebauten DLLs, die Importtabellen und beide Startvarianten. Der einzige Binärunterschied zum Standard ist der jeweilige Profilstarter. [Erster Variantenlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040042563) und [zweiter Variantenlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040449400) jeweils **FAIL** nach erfolgreicher Prüfung des Standardpakets wegen der nachfolgend beschriebenen Annahmen zum Starter. Beide wurden vor der Veröffentlichung der Vergleichsvarianten korrigiert.

22.12.2026 · [Abschließende Paketprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040670955) **PASS**. Drei vollständige Varianten mit getrennten IDs und Prüfsummen. [Ausgangsdaten und Kontrollen](../verification/analysis62/variants.json). Das reguläre Paket behält die bisherigen Grenzen für unbekannte Tabellen. Beide Versuche sind einzeln anwählbar. Kein automatischer Wechsel zu einer experimentellen HIP-Selektion.

22.12.2026 · Vorprüfung der Starter-Datei korrigiert. [Test42](../research/test42/portable.py) baute die festgelegten Test26-Quellen neu. Die aktuelle Binärdatei wird daher gegen Test42 und Test43 geprüft, der ältere Binärhash gegen das historische Test26-Manifest. Die SHA-256 der beiden Quelldateien stimmen mit dem Herkunftsnachweis überein. Kein Eingriff in die regulären Engine-Dateien.

22.12.2026 · Lokaler, unabhängiger Abruf des vollständigen Standardpakets **PASS** für äußere SHA-256, 335 Archivmitglieder, 152 Quelldateien, acht DLLs und 4.318 aufgelöste lokale Importe. Den ersten Entwurf zur Variantenbildung verworfen. Er nahm einen direkten DLL-Import im Einstiegspunkt an. Das tatsächliche Archiv verwendet die Test26-Profilsteuerung und einen eigenen Pfadhelfer. Deren Quellen sind im Herkunftsnachweis verankert. Die überarbeitete Variante ruft den geprüften Starter samt Pfadhelfer auf. Unverändertes Standardpaket.

22.12.2026 · [Nativer HIP-Export](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033583134) und Starttests **PASS**. Separaten Build-Nachweis aus dem abgeschlossenen Lauf heruntergeladen und vor Übernahme der acht DLL-Prüfsummen anhand des GitHub-Digests geprüft. [Metadaten](../verification/analysis62/artifacts.json) aus dem abgeschlossenen Lauf fixiert. Der unabhängige Abruf und die beiden einzeln angewählten Varianten folgen.

22.12.2026 · [Langkontextprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033890361) **PASS** für 130.008 frische Positionen mit PNG, Wiederaufnahme und neues Bild sowie 130.000 frische Textpositionen mit anschließendem Kurzauftrag. [Zähler und numerische Messwerte](../verification/test62/engine/results.json) sind synthetische CPU-Nachweise.

22.12.2026 · [GGML-CPU-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51035731149) **PASS** für 1.191.936 geordnete IDs und 21.110.784 Maskenzellen über zwei Größen. [Slot-Tabellen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51034946477) **PASS** mit tatsächlich ausgeführten Vorschlägen bis zum vorgegebenen Limit zwei bzw. drei. [Referenzvergleich](STRIX62.md), [Prüfgrenzen](../verification/test62/engine/README.md) und [Roadmap](ROADMAP.md) aktualisiert. Der HIP-Dispatch auf dem Zielgerät bleibt **NOT_RUN**.

22.12.2026 · [Werkzeug- und CPU-Prüfungen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033890191) **PASS** mit 48 nativen Varianten, 148 kontrollierten Aufrufen inklusive 20 isolierter Speicherungen, fünf MCP-Szenarien und 13 Logit-Vergleichen. Die 108 gezielt unterbrochenen Aufrufe sind Negativkontrollen. [Text und PNG](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033890217) **PASS** im gesonderten kleinen CPU-Modell. Zusätzliche Prüfung der tatsächlichen GGML-Sichten und Masken angelegt. Das lokale Auswerteprogramm trennt Messläufe, Diagnose und fehlende Ausführungssignale.

22.12.2026 · [Quellabgleich und Host-Prüfungen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033890398) **PASS**. Das Prüfsystem bekommt einen eigenen Lauf mit vorgegebenen Slot-Tabellen, zwei verschiedenen Limits, QScale-Veto und Rückfall. Hierfür identifiziert ein separater CPU-Testbau das kleine Prüfmodell explizit als Nano. Seine Binärdateien gelangen nicht ins Studio-Paket.

22.12.2026 · [Build d66da40](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033583134) gestartet. Lokale C++17-Tests mit UBSan **PASS** für Gruppen, Tabellen, Klonen und 60 geordnete Top-k-Vergleiche auf der CPU. Getrennte Windows-Prüfungen für den unveränderten Server, vorbereitete Testmodelle und isolierte Testeingriffe angelegt. Der Prozessorvergleich beweist keine HIP-Ausführung.

22.12.2026 · Overlay für Windows HIP aus dem geprüften Test61-Stand abgeleitet. Lokaler Abgleich der 152 Quelldateien bestanden. Native Erstellung und CPU-Prüfungen folgen. **NOT_RUN** für GPU-Parität, reale Werkzeuge und Durchsatz. Die Referenz bleibt bis zur Prüfung verfügbar.

# Test61 · Studio-Testpaket auf test61-strix · 22.12.2026

**[Test61 für Windows x64 und gfx1151](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392427/artifacts/17502908145)** · [Einstieg](START_HERE.md) · [Schalter und Grenzen](BUILD61.md) · [Prüfsummen](PORTABLE.md) · [Roadmap](ROADMAP.md) · [Prüfprogramme](../verification/test61/README.md)

| Status | Gegenstand |
| --- | --- |
| PASS | [Nativer HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392427) am [Quellstand fc32449](https://github.com/Griggelor/Qwen4-Rulith/tree/fc32449e89b571897d2ba8a929ae02c1f3b5efa9), Start des exportierten Pakets mit CPU-Tests, [unabhängiger Archivabgleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50953210281) und [13 heruntergeladene Versionen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50953210279). |
| PASS | [Abschlussprüfung, HTTP, MCP-Testdienst, CPU-Logits](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50951516536), [native Aufrufe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50950261330), [Quellabgleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50950261342), [langer Kontext mit Bildern](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392313). [Messdaten](../verification/test61/results.json) |
| PLANUNG | [Nano bei 130k](PLAN62.md) · [Feldvergleich](FIELD61B.md) · [Lokale Prüfungen](../verification/analysis62/README.md). Neue Nano-Serie mit 22 Antworten bis 102.805 Positionen und 37,92 t/s. Damals war Test62 in Vorbereitung. Flash nur begleitend, Muse zurückgestellt. |
| BEOBACHTET | [Drei Test61-Feldläufe](FIELD61.md) mit Modellgewichten auf der 8060S. 17 reguläre Antworten. Nano 33,27 t/s, Flash Next mit Bildern 29,46 t/s, Muse im Kurzchat 15,79 t/s. Ein abgebrochener Nano-Prefill und eine gesonderte HTTP-400-Ablehnung. [Externe Vergleichswerte](STRIX62.md) und [Plan für Test62](ROADMAP.md). |
| BEKANNT | Ein künstlicher Token mit vollständiger Aktion und Stoppsuffix kann im Grammatikschritt vor der Ausgabeprüfung scheitern. Die unterstützte Schemateilmenge ist begrenzt. Die automatische Nano-Breitenwahl war in [zwei Test60-Starts](FIELD60.md) inaktiv. Die damalige Ursache bleibt offen. In Test61 sperrten beide vorhandenen Slot-Tabellen den Regler. |
| NOT_RUN | Kontrollierte numerische Parität auf der 8060S, ursprünglicher Schreibfehler im isolierten Nachbau, vollständige Studio- und Home-Assistant-Kette, reproduzierbarer Geschwindigkeitsgewinn. |

## Test62-Vorstudie · Mehrzeilige Sensortemplates

**[Feldreihenfolge und Best Practices](../verification/test62/README.md)** · [148 kontrollierte Anfragen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51020390697) bestanden. Je acht vollständige Teiländerungen mit explizitem `false` und ausgelassenem Antwortfeld kamen unverändert an. In vier weiteren Proben mit erzwungener Tokenfolge führten zwei Reihenfolgen zu HTTP 422 mit `interrupted`. Der C++-Validator akzeptierte alle vier vollständigen Objekte. Freie Generierung und ursprüngliche Ursache offen.

**Feldbefund korrigiert** · Die manuelle Kontrolle nach dem ursprünglichen Nano-Versuch hat bestätigt, dass die beabsichtigte Änderung nicht gespeichert war. Eine bloß fehlende Rückmeldung erklärt den Befund nicht. Die Best Practices wurden laut Rückmeldung auch im ursprünglichen Lauf gelesen. Die überarbeiteten Beispiele sind Textsimulationen. Ob der damalige Schreibaufruf den Dienst erreichte und welche Argumente dort ankamen, bleibt offen.

Der [Vorlagentest](../verification/test62/README.md) trennt Vorschau und gespeicherte Konfiguration. Die synthetischen Jinja-Varianten liefern in 3.125 Kombinationen übereinstimmende Rechenergebnisse und bestehen elf separate Ausfallprüfungen. [52 kontrollierte HTTP-Fälle](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51012805778) und sechs lokale C++-Schemafälle bestanden. Für den Schwellenwert-Helfer ist der Flash-Aufruf zur Aktualisierung mit positiver Bestätigung belegt. Ein unabhängiger Abruf der gespeicherten Konfiguration ist im Ausschnitt nicht enthalten. Die früheren Nano-Aufrufe sind nach dem Zurückspulen nicht mehr verfügbar. [Test61](BUILD61.md) bleibt unverändert das aktive Studio-Paket.

**[Namensprüfung zu oMLX #6647](../verification/test62/README.md)** · [84 kontrollierte Anfragen bestanden](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51017080187), einschließlich der bisherigen 52. Die acht neuen vollständigen Updates behielten den exakten Namen bei, auch bei einer ebenfalls gültigen Kurzform. 24 weitere Abbrüche wurden gesperrt. Der tatsächlich an Nano übergebene Katalog und der damalige Verlauf in Studio bleiben unbekannt.

**[Subtraktion in Vorlagen](../verification/test62/README.md)** · [116 kontrollierte Anfragen bestanden](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51018390721), einschließlich der bisherigen 84. Bei zwei synthetischen Teiländerungen mit sechs äußeren Feldern und nur `config.state` blieben alle acht vollständigen Aufrufe unverändert. 24 Abbrüche wurden gesperrt.

## Chronik Test61

22.12.2026 · [Zweite Feldanalyse](FIELD61B.md). 54 freigegebene Nano-Aufrufe. Die Anzahl der 18 Rollenfehler im Agentenlauf und des einen in der ersten Simulation passt durchgehend zur Platzberechnung vor [Studio #24800](https://github.com/unslothai/unsloth/pull/24800). Der ursprüngliche Speicherfehler bleibt ungeklärt. Flash-Original mit n-Gramm ohne MTP bei gleicher Bildgeometrie, Muse-Original mit DFlash2. [Test62-Plan mit Auswirkungsanalyse](PLAN62.md) und [lokale CPU-Versuche](../verification/analysis62/README.md) ergänzt. Acht negative Logkontrollen, Prüfung der vorgeschlagenen Obergrenze, Streifenpläne und Auswahlreferenz bestanden. Keine Änderung der Engine oder der bestehenden Archive. Test62 auf HIP und in Studio noch nicht ausgeführt.

22.12.2026 · [Feldanalyse](FIELD61.md) und [Strix-Recherche](STRIX62.md) für die [Test62-Planung](ROADMAP.md) ergänzt. [Lokale Auswertung](../verification/analysis62/field.py) mit drei vollständigen Logs, unabhängigem Summenabgleich und sechs negativen Kontrollen bestanden. Nano gab in der Simulation zwei Gruppen mit insgesamt vier Aufrufen frei. Eine weitere Anfrage scheiterte an zwei abschließenden Assistant-Nachrichten. Kein Nachweis der früheren Fehlerursache. Für den Langkontext jetzt Zeitanteile getrennt messen. Laufzeit, Standardwerte und Artefakte unverändert.

22.12.2026 · [Vergleich abgeschlossen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51020390697). Im reduzierten Katalog nach öffentlicher Helper-Signatur konnte die künstlich vorgegebene Reihenfolge aus der Textsimulation mit frühem `action` nicht abgeschlossen werden. Die Kontrollreihenfolge erreichte die Freigabe. Neun lokale Fälle zur simulierten Bestätigungsprüfung und zehn C++-Schemafälle bestanden. Test61 und die produktive Konfiguration sind unverändert.

22.12.2026 · [Erster Feldvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51019930955) FAIL. Bereits der Fall mit explizitem `false` endete vor dem Vergleich mit der ausgelassenen Option mit HTTP 422 und `interrupted`. Der künstliche Katalog setzte die Lesebestätigung als Pflichtfeld hinter ein optionales Feld. Beide Optionen im Vergleichsschema nun syntaktisch optional. Vier zusätzliche Prüfungen zur Reihenfolge der Felder vorbereitet. Kein Rückschluss auf die damalige Modellantwort.

22.12.2026 · Manuelle Kontrolle als ausgebliebene Speicherung erfasst. [Teiländerungen](../verification/test62/template_http.py) um den direkten Vergleich mit und ohne das optionale Feld `MandatoryBPS` im selben synthetischen Schema ergänzt. Gesonderte Simulation für drei Feldvarianten und drei Bestätigungszustände. Windows-Prüfung ausstehend.

22.12.2026 · [Zweiter Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51018390721) PASS. Nur die Steuerung des künstlichen Testvokabulars geändert. Die Ergebnisse für die Teiländerungen belegen die Übertragung bis zum HTTP-Empfänger. Die Warnung zum fehlenden Rücklesen nach Abschluss des Flows ist ein eigenständiger Prüfpunkt.

22.12.2026 · [Erster Versuch](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51018074969) FAIL. Die erste geplante vollständige Ausgabe mit Schnitt im offenen JSON-String endete mit HTTP 422 und `interrupted`. Bereits bevorzugte Token wie der Werkzeugname sind innerhalb einer Zeichenkette erneut zulässig. Keine Rohfolge im Protokoll. Nur für diese synthetischen Sechs-Token-Fälle die Wiederholung der stark bevorzugten Teststücke abgewertet. Keine Änderung der Engine oder ihres Profils.

22.12.2026 · [Prüfung der Argumente](../verification/test62/template_http.py) um beide synthetischen Teiländerungen ergänzt. Der Test trennt Zeichen im JSON-String von der Namensprüfung vor `[ARGS]`. Bei den neuen Fällen wird ausschließlich der Transport bewertet. Die tatsächliche Übernahme ausgelassener Felder hängt vom Dienst und seinem Formular ab.

22.12.2026 · [Windows-CPU-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51017080187) mit unverändertem Test61-Archiv abgeschlossen. Standardfall nach Studio-Vorbild und künstlicher Bindestrich-Fall bestanden jeweils mit und ohne Streaming, direkt und mit MTP-Konfiguration. Namensabgleich beim nächsten Feldversuch als Diagnose beibehalten. Kein Anlass für eine Änderung am Parser aus diesem Befund.

22.12.2026 · Zusatzprüfung für qualifizierte MCP-Namen angelegt. Der künstliche Name wird unmittelbar hinter dem Bindestrich auf zwei Token verteilt. Die alternative Kurzform ist im Katalog vorhanden, damit ein falscher Werkzeugname auch bei erfolgreicher JSON-Validierung auffällt. Kein Eingriff in Engine oder Studio.

22.12.2026 · [Erweiterter Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51012805778) bestanden. Im zusätzlichen Update-Fall vier vollständige Aufrufe mit allen Feldern einschließlich des booleschen Werts und der Testbestätigung, zwölf gesperrte Grenzfälle. [Separater lokaler Validatorvergleich](../verification/test62/schema_probe.py) bestätigt die Abhängigkeit von der angebotenen Schemaversion. Kein Eingriff in die produktive Konfiguration oder das Test61-Paket.

22.12.2026 · [Vorstudie erweitert](../verification/test62/README.md). Der erfolgreiche Vergleichsaufruf enthält sechs äußere Felder und fünf Felder in `config`. Der vorherige Test verwendete eine verkürzte Form. Synthetischen Fall für vollständigen Update-Auftrag, Gerätedaten und Lesebestätigung ergänzt. Lokale Simulation für veralteten Werkzeugkatalog, bedingte Bestätigung und getrennte Rücklesung bestanden. Die Namens- und Gerätedaten sowie der tatsächliche Bestätigungswert bleiben außerhalb des Repositorys.

22.12.2026 · [Vorlagentest auf Windows](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51011626646) mit dem heruntergeladenen Test61-Paket und künstlichen Tokenstücken bestanden. Vier Auswertungen ohne Änderung, acht gezielte Änderungen mit lokalem Rücklesen, 24 gesperrte Grenzfälle. Keine Änderung der Engine oder am Studio-Archiv. [Abgrenzung zur echten Werkzeugkette](../verification/test62/README.md).

22.12.2026 · Vorstudie mit neuen synthetischen Namen und Testwerten auf dem Stand a8fdd18. Zwei getrennte Vorlagen, fünf und sechs explizite Rückfallwerte, Auswerten ohne Schreiben, gezielte Änderungen und Rücklesen aus separaten lokalen Testdatenbanken geprüft. Die zusätzliche [Windows-Prüfung](../.github/workflows/test62-templates.yml) verwendet den exportierten Test61-Server auf CPU. Die tatsächliche Home-Assistant-Installation bleibt unberührt.

22.12.2026 · [Paketprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50953210281) und [Versionsvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50953210279) bestanden. Die neu heruntergeladene Distribution wurde nochmals direkt mit der synthetischen Werkzeughistorie geprüft. Kein Release-Tag. Die aktiven Hinweise verweisen auf den geprüften Export. Der abschließende [CPU-Nachtest](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50951516536) ergab dieselben numerischen Messdaten wie die vorherige Serie.


22.12.2026 · [Windows-Export](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392427) abgeschlossen. GitHub-Archiv und unabhängige DLL-Liste heruntergeladen, Hashes, innere Datei, Manifest, acht native Bilder, importierte Bibliotheken und Versionsmerkmale lokal geprüft. [Paketbericht](../verification/analysis61/package.json). Zwei unabhängige Windows-Prüfungen zum Abgleich mit den Quellen und zwölf früheren Auslieferungen hinzugefügt.

22.12.2026 · [Messdaten](../verification/test61/results.json) und [Anleitung](BUILD61.md) ergänzt. [48 native Aufrufvarianten](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50950261330), [13 CPU-Logit-Paare und MCP-Testdienst](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50950261356), [Host-Abgleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50950261342), [130.008 Positionen mit PNG-Historie](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392313) und [Nano-Breitenversuch](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392514) bestanden. Messprogramm um gesonderte Zählung von HTTP 422, Prüfung des Endstatus und Versuche ohne festen Seed erweitert. Die [Roadmap](ROADMAP.md) trennt abgeschlossene Prüfungen von offenen Aufgaben für Test62.

22.12.2026 · [Schleifenschutz](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392409) mit Zielmodell, MTP, abgeschalteter Kopiersuche, Beobachtung und Rückkehr bestanden. [Zweiter Grammatikversuch](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50949268726) mit kompletter Aktion und zusätzlichem Stoppsuffix in einem künstlichen Token scheiterte beim Grammatikübergang vor der Abschlussprüfung. Der neue Test trennt Marker, Name, Argumentmarker, JSON und EOS wie bei regulärer Generierung. Dieser Sonderfall bleibt vom Parserfehler getrennt. Testdienst um MCP-Initialisierung, Werkzeugliste, echte Verbindungsabbrüche vor und nach Commit und erneutes Lesen erweitert. 25.374.720 zusätzliche lokale Prüfungen des kombinierten HC-Misch- und Normierungspfads mit simulierter Reduktion bestanden. CPU-Logit-Prüfung um verschiedene logische Batchgrößen bei Microbatch 64 erweitert.

22.12.2026 · [Abschluss- und Leitungsprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947916486) mit 568 gültigen Varianten, 810 fehlerhaften Varianten und 1.378 Längenstopps bestanden. Vier gültige und zwölf negative HTTP-Fälle verhielten sich im synthetischen Schreibtest wie erwartet. Die gesonderte [Kontrolle am unveränderten Server](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50948496658) stoppte vor der Ausgabe. Im generierten Miniaturmodell waren 512 Tokens hinterlegt, die Historie benötigte 1.511. Nur in diesem Test die Modellmetadaten an den angeforderten Kontext von 4.096 angepasst. Lokale Auswertung der Test61-Zähler ergänzt.

22.12.2026 · [Linux-Wiederholung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947916131), [CPU-Kontrollen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392380), [Werkzeughistorie](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392363) und [Paarwechsel](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392459) bestanden. [Weitere Kontrolle](../verification/test61/native_calls.py) mit künstlichen Tokenstücken, zehn vorherigen Werkzeugrunden und Logit-Bias am unveränderten Server ergänzt. Der Test untersucht die Verarbeitung vorgegebener Inhalte, keine Modellqualität.

22.12.2026 · [Kandidat fc32449](https://github.com/Griggelor/Qwen4-Rulith/commit/fc32449e89b571897d2ba8a929ae02c1f3b5efa9) in der Windows-Pipeline. Die erste Linux-Prüfung stoppte nach dem HC-Vergleich wegen eines lokalen Include-Pfads im Schematest. Auf das Include-Verzeichnis des verifizierten Baums umgestellt. [Zusatzprüfung](../.github/workflows/test61-final.yml) für Parser, Endformate, HTTP, synthetische Persistenz und CPU-Logits ergänzt. Die temporäre Ersetzung der Modellantwort erfolgt erst nach dem unveränderten Parserlauf und ausschließlich im separaten Testszenario.

22.12.2026 · Erste Umsetzung auf dem eingefrorenen [Test60-Stand](https://github.com/Griggelor/Qwen4-Rulith/commit/c7bf17bae754fc4c7a408a36653a8f6609c93eb9). 13 geänderte oder ergänzte Engine-Dateien mit 149 Einträgen im Inventar. Lokale C++-Syntaxprüfung der geänderten Host-Einheiten, Schema- und Nano-Prüfungen sowie synthetischer JSON-RPC-Speichertest bestanden. GPU- und Studio-Abnahme offen. Die früheren Nachweise folgen unverändert.

# Test60 · Erste Feldserie und Test61-Planung · 22.12.2026

**[Test60 für Windows x64 und gfx1151](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069462/artifacts/17495895894)** · [Start](START_HERE.md) · [Anleitung und Schalter](BUILD60.md) · [Prüfsummen](PORTABLE.md) · [Roadmap](ROADMAP.md) · [Reproduktion](../verification/analysis60/README.md)

Arbeitszweig [test60-strix](https://github.com/Griggelor/Qwen4-Rulith/tree/test60-strix). Das Paket stammt aus [`50b2b7cdaf1c`](https://github.com/Griggelor/Qwen4-Rulith/tree/50b2b7cdaf1ca51e83328af2f5f8dbbb7cb31d1e). Alle nachfolgenden Änderungen auf diesem Zweig betreffen Prüfungen und Dokumentation. Der vorherige [Test59-Stand](BUILD59.md) bleibt separat verfügbar.

[Vier Feldläufe](FIELD60.md) · [Werkzeugbefund und Quellen](TOOLS61.md) · [Test61-Plan](ROADMAP.md) · [Reproduktion](../verification/analysis61/README.md). Der nächste Schritt ist die verlässliche Finalisierung von Tool Calls. Die Ursache des konkreten Speicherfehlers bleibt offen. Test60 ist weiterhin das aktuelle Paket.

| Kontrolle | Ergebnis |
| --- | --- |
| [Windows-HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069462) | **PASS** für acht neue DLLs, vollständiges Archiv und CPU-Tests im entpackten Studio-Paket. |
| [Unabhängiger Download](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50935722719) | **PASS** für beide ZIP-Ebenen, Bauprotokoll, 335 Einträge, 142 Quelldateien, Lizenzen und statische Importe von 23 x64-PE-Dateien. Dynamisch geladene Abhängigkeiten wurden nicht vollständig geprüft. |
| [Vergleich der zwölf Originalpakete](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50935722696) | **PASS** für die festgelegten CPU-Kontrollen mit synthetischen Modellen, darunter Muse, Nano F16 und Q8 sowie MTP. |
| [Quellstand und Linux-Regression](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929652450) | **PASS** für alle 142 Einträge, Regler, Overlay und historische CPU-Kontrollen. |
| [CPU-Referenz](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069459) und [Schleifenschutz](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069438) | **PASS** für synthetische Modellpfade, Wiederholungsfälle, Streaming, Wiederverwendung und Abschaltung. |
| [Paar und Bildwechsel](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069582) | **PASS** bei Temperatur 0 und 0,6. Fünf Greedy-Bildverläufe mit 80 gleichen Ausgabe-IDs, Wechsel zurück zu Text sowie Tokenizer-Stress. |
| [Nano mit echtem Bildencoder](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069483) | **PASS** für die synthetischen langen Eingaben, beide PNGs, Wiederverwendung und kurze Folgeanfrage nach reinem 130k-Prefill. |
| [Nano mit isolierter Zulassung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50931385879) | **PASS** für automatisches Lernen bei Sampling, vorgegebene Breite zwei und Abschaltung. Greedy-Text und PNG-Ausgaben stimmen mit der direkten Referenz überein. |
| [Werkzeughistorie](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929652628) | **PASS** für drei HTTP-Konfigurationen. Ursprung der neun früheren Ablehnungen mangels vollständiger originaler Rollenfolge weiterhin **offen**. |
| Radeon 8060S im Feld | Vier Test60-Starts, darunter eine begrenzte Nano-Wiederholung. MTP aktiv, Nano-Breitenregler bei beiden Starts inaktiv. MCP-Persistenz offen. Kontrollierte GPU-Parität, Energie und NPU **NOT_RUN**. |
| [Nano-Parser auf Windows-CPU](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50943881813) | **PASS** für 475 gültige Varianten. **FAIL** für den sicheren Abschluss der künstlich defekten Eingaben. 60 abgeschnittene und 16 falsch maskierte Varianten mit ungültigem JSON wurden bei simuliertem Limit als abgeschlossene Funktionsaufrufe in Responses ausgegeben. |
| Studio bis zur persistenten Änderung | **NOT_RUN** als kontrollierte Reproduktion. Der berichtete Fehler und der erfolgreiche Modellwechsel sind nicht mit einem einzelnen Serverauftrag korreliert. |

## Chronik Test60

22.12.2026 · [Zweiter Parserlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50943881813) mit [904 Verarbeitungsvarianten](../verification/analysis61/parser.csv) abgeschlossen. Der Abschluss hängt bei ungültigem Escape von der Stream-Aufteilung ab. Diagnose und Abnahme für Test61 in der [Roadmap](ROADMAP.md) festgelegt. [Test60-Feldwerte](FIELD60.md) mit 26 Zeitmessungen, einer begrenzten Wiederholung und einem zusätzlichen Abbruch nachgerechnet. Kein Eingriff in Installation, Engine oder Paket.

22.12.2026 · [Erster Parserlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50943063308) mit Test60-Quellen. 60 von 60 künstlich abgeschnittenen Aufrufen verbleiben als Aufruf ohne vollständiges JSON-Objekt. Bei einem falschen Escape hängt der Endzustand von der Stückelung ab. Der Nachtest prüft zusätzlich die JSON-Endausgabe für Chat Completions und Responses bei zwei Stoppgründen. Die [lokale Feldrechnung](../verification/analysis61/field.py) gleicht Endzähler und Zeiten ab.

22.12.2026 · Erste Feldserie mit vier Starts ausgewertet. Für die Test61-Planung prüft eine [isolierte CPU-Messung](../verification/analysis61/parser.cpp) mit [eigenem Lauf](../.github/workflows/test61-parser.yml) die Verarbeitung synthetischer Nano-Werkzeugaufrufe und die Ausgabe der Chat-Completions-Deltas. Der Test sendet keine Schreibbefehle und verändert weder Paket noch Bauanleitung.

22.12.2026 · [Paketabnahme](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50935722719) und [Versionsvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50935722696) abgeschlossen. [Prüfsummen](PORTABLE.md), [Baunachweis](../verification/analysis60/native.json) und [Paketnachweis](../verification/analysis60/package.json) sind für den heruntergeladenen Stand festgeschrieben. Die eingebetteten NOT_RUN-Felder beschreiben die Lage beim Erstellen des ZIP vor dem nachfolgenden Smoke-Test.

22.12.2026 · [Nano-Nachtest](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50931385879) bestanden. Bei offener Stichprobe und geladenem Projektor durchlief der Server 18 Entscheidungsblöcke mit voller Kapazität. Die letzten internen Stichprobenzähler waren 24, 24 und 7. Mit fest eingestellter Breite zwei kamen 19 volle Blöcke ausschließlich mit dieser Breite zustande. Das belegt den Regelweg im isolierten CPU-Test, keine optimale Breite auf gfx1151.

22.12.2026 · [Langtest](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069483) bestand mit 130.008 neuen Positionen einschließlich Bild, danach sechs neuen und 130.008 wiederverwendeten sowie sieben neuen und 130.014 wiederverwendeten Positionen beim zweiten Bild. Der separate Textlauf verarbeitete 130.000 und anschließend 141 neue Positionen. Die kurze Bildkontrolle verglich 36 Ausgabe-IDs.

22.12.2026 · [Isolierte Nano-Probe, erster Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50930444342) **FAIL** im Auswerter. Der Server meldete bereits gemessene Breiten eins, zwei und drei. Am Antwortende verringerte die verbleibende Kapazität das Limit auf zwei. Die Probe wertete nur dieses letzte Segment aus. Der Nachtest beginnt beim ersten Reset mit Sampling und prüft weiter sämtliche Blöcke mit voller Kapazität sowie die Greedy-Gleichheit. Die [Test58-Wiederholungskontrolle](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069438) bestand.

22.12.2026 · [Zweiter Replay](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929652450) **PASS** einschließlich der neun neuen C++-Tests und der historischen Referenzkontrollen. Die [synthetische Kostenprobe](../verification/analysis60/README.md) dokumentiert den Nachteil einer langsamen Umstellung bei sehr kurzen DFlash2- oder Zielmodellvorteilen. [Betriebsanleitung](BUILD60.md) und [Roadmap](ROADMAP.md) enthalten den getrennten Versuch mit Einzel-MTP. Die reale Serienmessung bleibt offen.

22.12.2026 · [Synthetische Werkzeugfolgen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929652628) bestanden mit Standard, expliziter Fortsetzung und abgeschaltetem Test60. [Text und Bildwechsel](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069582) sowie [CPU-Kontrollen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069459) bestanden. Die neue [isolierte Nano-Probe](../verification/analysis60/admission.py) ersetzt in einem Wegwerfbaum nur Modellidentifikation und GPU-Zulassung für die kleine CPU-Fixture. Die [W1-Nachbildung](../verification/analysis60/queues.py) des extrahierten Produktionscodes bestand lokal 26.577 Verteilungen mit ASan und UBSan. Die separate Leckprüfung war im lokalen Prozessmonitor nicht verfügbar. Kein Gerätebeleg.

22.12.2026 · [Erster Replay](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069518) mit erfolgreichem Windows-Aufbau. Die Linux-Probe aus Test49 extrahierte den Kopiercode ohne den neuen Muse-Header. Der [Test60-Ableger](../verification/analysis60/copies.py) ergänzt den Include bei unveränderten Assertions. Der lokale Nachtest bestand ebenso wie die elf Distanzgrenzen und 26.577 W1-Verteilungen. Die HTTP-Probe prüft drei Prozesskonfigurationen mit synthetischen Werkzeugaufrufen. Keine Änderung der Paketquellen.

22.12.2026 · Test60 integriert die [Strix-Erkenntnisse](STRIX60.md) in die Vorschlagsauswahl, die Prüfung von Werkzeugfolgen, die Nano-Attention und die W1-Aufteilung. Neuer GPU-Code und die Reparatur von Anfragen erfordern ausdrückliche Aktivierung. Die [Planung](ROADMAP.md) trennt Softwarekontrollen und Messungen auf der 8060S.

# Test59 · Agentenlauf und Test60-Planung · 22.12.2026

**[Test59 für Windows x64 und gfx1151](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874264991/artifacts/17473211172)** · [Anwendung](BUILD59.md) · [Prüfsummen](PORTABLE.md) · [Roadmap](ROADMAP.md) · [Speicherentscheidung](VRAM59.md) · [Reproduktion](../verification/analysis59/README.md)

| Bereich | Ergebnis |
| --- | --- |
| [Natives Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874264991) | **PASS** für den [Baustand](https://github.com/Griggelor/Qwen4-Rulith/tree/87ce97c88191b11e1ff9f9b36cdf7aab7af29d23), alle acht DLLs und Windows-CPU-Tests in der entpackten Distribution. |
| [Unabhängiger Download](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50881135493) | **PASS** für beide ZIP-Ebenen, separates Bauprotokoll, 335 Einträge, 132 Quelldateien und lokale PE-Importe. |
| [Vergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50881448888) | **PASS** für elf Originaldistributionen mit synthetischen Muse- und Nano-Kontrollen und zusätzliche Tests des Test59-Downloads. |
| Speicher und Routing | **PASS** für Grenzwerte, gemischte Geräte und Puffer mit simulierten Zählern, CPU-Vergleich und getrennte synthetische Medienabläufe. |
| [Studio auf der 8060S](FIELD59.md) | **PASS** für 22 abgeschlossene Anfragen, HIP- und LOCAL-Messung, Platzierung beider Flash-Drafter, echte Vorschläge im Text und Wechsel auf MTP bei Bildern. |
| [Langer Nano-Lauf](AGENT59.md) | **PASS** für 13 vollständige Ausgaben und die Zählerprüfung bis 187.086 Positionen. **FAIL** für neun abgewiesene Nachrichtenfolgen mit Code 400. Kein beobachteter Eingriff des Schleifenschutzes. |
| [Strix-Vergleich](STRIX60.md) | **PASS** für den CPU-Grenztest des bisherigen KV-Planers. **NOT_RUN** für Änderungen auf der GPU und für einen langen Werkzeuglauf mit Muse. Test60 ist geplant. |
| Leistung und Qualität | Erste Beobachtung mit Originalmodellen. Flash Next bei Text 31,22 t/s, mit Bildhistorie 32,27 t/s. Großer Prefill 128,389 s. **NOT_RUN** für kontrollierten Paarvergleich, Rückwechsel zu reinem Text, Drucktest, Spitzenmessung, Qualitätsabnahme und NPU. |

Nach dem [Test60-Arbeitsplan](ROADMAP.md) zuerst die Assistentenrollen reproduzieren, die Nano-Blockgrößen bei tiefem Kontext prüfen und bei Flash die Automatik mit Einzel-MTP (`Q4R_DUAL56=0`) im gleichen Test59-Bau vergleichen. Beide Speicherregeln hätten hier das Paar zugelassen. Bei Nano den Einfluss des geladenen Projektors von der Bildverarbeitung trennen. Die [Test58-Kontrollen](BUILD58.md) für Nano und Muse bleiben relevant. Die drei Gufo-Optimierungen sind zurückgestellt. Der [frühere Download](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218745/artifacts/17461365759) bleibt getrennt.

## Chronik von Bau und Gerätetest

1. Windows-HIP-Baurezept für alle acht DLLs, Paket und separaten Build-Nachweis hinzugefügt. Die früheren Quellen und Rezepte bleiben unverändert. Gufo #2273, #2274 und #2277 sind zurückgestellt.
2. Der direkte Draft-Lader gibt negative Schichtzahlen an das Modell weiter. Dort bedeuten sie alle Schichten plus Ausgabe. Für die eigene Zulassung die zwei bestätigten Geometrien vorausgesetzt und die bewusste CPU-Eingabetabelle vor dem Laden zur Host-Reserve addiert. Beide Drafter müssen anschließend alle Schichten, die Ausgabe, die übrigen eigenen Tensoren und den gesamten Kontext auf der ausgewählten GPU nachweisen. Gemischte Platzierung führt zurück zu MTP.
3. **PASS** für Patch-Anwendung und lokalen C++17-Test mit UBSan einschließlich Teil-Offload, genauem Host-Grenzwert, Überlauf und Nachprüfung ohne erneuten Abzug. Der Bau und die Windows-Kontrollen stehen noch aus.
4. [Paketbau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874264991) und [Windows-Referenz](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874265113) aus [87ce97c](https://github.com/Griggelor/Qwen4-Rulith/commit/87ce97c88191b11e1ff9f9b36cdf7aab7af29d23) gestartet. Zusätzliche Windows-Prüfungen für den Text- und Bildverlauf, Nano-Wiederholungen, Flash-Paarbetrieb und die bisherige CPU-Matrix eingerichtet. Für den langen Prefill mit und ohne Bilder wird dieselbe unveränderte CPU-Referenz gebaut. Die Tests mit angepasster Zulassung bleiben in separaten Arbeitskopien.
5. **PASS** für den [isolierten Test der Originalmethoden](../verification/analysis59/placement.py) mit synthetischen Gerätewerten und UBSan. Ablehnung von zweiter GPU, Host-KV, falschem Ausgabegerät, ausgelagerten und nur fixierten Host-Tensoren, Verlust der aktiven LOCAL-Messung sowie vollständiges Zurücksetzen geprüft. Die [lokale Auswertung](../verification/analysis59/report.py) trennt die wirksame Vorentscheidung, die beiden Platzierungsbefunde und den endgültigen Modus. Selbsttest der Begrenzung auf erlaubte Felder bestanden. Windows-Quellabgleich mit anschließender Linux-Wiederholung eingerichtet.
6. **PASS** für die [Windows-Referenz](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874265113). Inventar mit 132 Dateien, bisherige und neue Budgetfälle, beide zugelassenen DFlash2-Dateien mit synthetischen Ziel- und MTP-Headern sowie 36 identische Token-IDs für die kurze Nano-Bildfolge. Der Testrechner meldete keinen passenden DXGI-Adapter. Die [Quellwiederholung unter Linux](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874781255) hat die Originalmethoden mit simulierten Geräten sowie Scheduler, Cache, Tokenizer und die ältere Testmatrix geprüft.
7. **PASS** für die [isolierte Flash-Paarprobe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874500041) mit kleinen synthetischen Dimensionen und dafür angepasster Zulassung. HTTP bei Temperaturen 0 und 0,6, Text zu Bild, Wiederverwendung, zweites Bild, reiner Text und explizites Veto geprüft. Fünf Greedy-Referenzen mit zusammen 80 übereinstimmenden Ausgabe-IDs. Lange Tokenisierung mit bis zu 130.014 IDs und folgende Anfragen bestanden. Diese Probe misst keinen GPU-Prefill.
8. Das [Messprotokoll](BENCHMARK_PROTOCOL.md) trennt wirksame GPU-Entscheidung, Speicherspitzen, tatsächliche Vorschläge und Bildroute. Die [optionale lokale Messung](../verification/analysis59/EXPERIMENTS.md) prüft in der VRAM-Serie zusätzlich, ob beide Drafter Vorschläge lieferten und die Schalter wirksam waren. Unterschiedliche Lade- und Anfragemodi werden separat ausgewertet. **PASS** für die lokalen Positiv- und Negativfälle mit simulierten Daten.
9. **PASS** für die [Windows-CPU-Matrix](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874500060) mit Muse, Nano, Speichern und Wiederherstellen von Kontext, Q8-Kontrollen, Paarprüfungen im isolierten Aufbau und dem Laden der gepinnten Flash-Drafter ohne Zielmodell. Die [Studio-Anleitung](BUILD59.md) beschreibt die Abnahme und den Rückweg. Der Parser erkennt jetzt auch die 27 EXL3-Typnamen des festgelegten GGML-Standes. Selbsttests mit gültigen und unbekannten Formaten bestanden.
10. **PASS** für den [isolierten Nano-Wiederholungstest](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874500088). Bei einer erzwungenen Periode von 157 Tokens wurde die dritte Wiederholung erkannt. Die Begrenzung griff beim Zielmodell allein, mit MTP und mit abgeschalteter Kopiersuche jeweils bei 786. Die Folgeanfrage lieferte die angeforderten zwölf Einheiten. Normale Ausgabe, Beobachtungsmodus und Rücknahme erreichten 960. Ob die frühere Aufgabe damit inhaltlich gelöst wird, bleibt offen.
11. **PASS** für den [erneuten Quellabgleich und die Linux-Matrix](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50876323334) einschließlich der erweiterten Formaterkennung. Engine und Rezept sind gegenüber dem Baustand unverändert.
12. **PASS** für den [langen Nano-Test](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874499856) mit generiertem Modell, Projektor und PNGs auf der unveränderten CPU-Referenz. Kalt 130.008 Positionen, anschließend 130.008 bzw. 130.014 wiederverwendet und sechs bzw. sieben frische Positionen. Zwei erfolgreiche Bild-Decodes. Beim kurzen Bildvergleich waren 36 Ausgabe-IDs identisch. Bei 7.225 und 7.359 Texttokens identische IDs mit und ohne MTP. Kalter Text-Prefill mit 130.000 Tokens und anschließender kurzer Lauf mit 141 Tokens jeweils mit zwölf Ausgabetokens bestanden. Die lange Bildprobe prüft Verarbeitung und Wiederverwendung, keine Gleichheit mit einem kalten Langkontext-Zielmodell.
13. **PASS** für den [Windows-HIP-Vollbau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874264991) mit acht DLLs und die Prüfungen im entpackten Studio-Paket auf dem Windows-Runner. Das [GitHub-Artefakt](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874264991/artifacts/17473211172) und der separate Build-Nachweis sind mit Lauf, Commit, Größe und SHA-256 [festgehalten](../verification/analysis59/artifacts.json). SHA-256 des Bauprotokolls und alle acht Einträge geprüft. Der unabhängige Download-Abgleich steht noch aus.
14. **PASS** für den [unabhängigen Archivabgleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50881135493). Bestätigt wurden 335 Einträge, alle acht neu gebauten DLLs, 132 Quelldateien, Lizenznachweise, 23 x64-Dateien und 4316 lokale Importsymbole. Der [Paketbericht](../verification/analysis59/package.json) hält beide ZIP-Prüfsummen fest. Dynamisch geladene Komponenten und die GPU-Ausführung bleiben gesonderte Prüfpunkte. Der Test mit elf Originalpaketen ist eingerichtet.
15. **PASS** für den [Vergleich der elf Originalpakete](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50881448888) Test45, 48, 49 und 52 bis 59. Identische Greedy-IDs für die generierten Muse-Direktläufe und Nano mit F16 und Q8_0, direkt sowie mit MTP. Asymmetrische F32-Probe über Test54 bis 59 je Flash-Attention-Modus bestanden. Das erneut entpackte Test59-Paket bestand außerdem Tokenisierung, kurze kalte Prefills, Endtoken, Grammatik, Cache-Neustart, Q8-Kontrolle, beide DFlash2-Startprüfungen, Bildfolge und Unterbrechung. Die CPU-Probe bestätigte bei gleichem Seed für Automatik und beide Test59-Rückschalter die jeweiligen Startmarker und identische Ausgaben. Sie prüft keine GPU-Allokation.
16. **PASS** für die Funktionsnachweise der [ersten Studio-Serie](FIELD59.md) mit 13 Flash-, sieben Nano- und zwei Muse-Antworten. Die Nachrechnung bestätigt alle Endzähler und 7.635 Ausgabetokens. 45 DFlash2-Runden im reinen Text mit 27 von 86 angenommenen Vorschlägen. Bei elf Anfragen mit Bildhistorie blieb DFlash2 geparkt. Kein erfasster Speicherdruck. Gegenüber Test57 sank der Textdurchsatz um 13,9 %. Der große Flash-Prefill lag bei gleicher Positionszahl rund 1,25 s unter Test57. Nano verarbeitete diesmal echte Bilder, der Wiederholungsschutz griff nicht ein. Der Muse-Prefill blieb nahezu gleich. **NOT_RUN** für eine kontrollierte Leistungsabnahme. [Messplan](BENCHMARK_PROTOCOL.md) und [Roadmap](ROADMAP.md) aktualisiert. Der gebaute Quellstand bleibt unverändert.
17. **22.12.2026** · [Agentenlauf](AGENT59.md) anhand von Modellkopf, Architektur und Drafter als Nano identifiziert. 21.936 Ausgabetokens, 9.290 MTP-Runden, 33,97 t/s. Zwölf Folgeeingaben mit zusammen 39.517 frischen Positionen in 108,799 s. Neun HTTP-400-Meldungen vor der Generierung und zwei Rücksprünge in Folgeanfragen getrennt erfasst. Der spätere Prozessstopp erfolgte im Leerlauf. Die zwei früheren Muse-Antworten bleiben eine eigene Serie.
18. **22.12.2026** · [Recherche und Planertest](STRIX60.md) mit hipEngine, faf, Muse-Erweiterung, Gufo und weiteren HIP-Quellen. Originalheader aus Test54 mit dem Test59-Inventar abgeglichen. Der isolierte C++17-Test mit UBSan prüfte 1.032.196 Kombinationen. Bei der beobachteten Geometrie endet die Zulassung des direkten Pfades für 2.048 Zeilen bei 122.880 Zellen. [Roadmap](ROADMAP.md) und [Messverfahren](BENCHMARK_PROTOCOL.md) erweitert. Keine Änderung an Engine oder Download.

---

# Test59 · Vorstudie vor dem Paketbau am 21.12.2026

[Technischer Bericht](VRAM59.md) · [Roadmap](ROADMAP.md) · [Ausgangspunkt Test58](https://github.com/Griggelor/Qwen4-Rulith/commit/1957e71c2b759057fef05541ff8b91cebc02002e) · [Entwicklungszweig](https://github.com/Griggelor/Qwen4-Rulith/tree/test59-vram). Zum Zeitpunkt der Vorstudie war Test58 das letzte vollständige Studio-Paket.

1. Test57 wählte im Feld den kleineren freien Speicherwert. Test58 vergleicht den vollen Paarbedarf mit beiden Budgets. Bei vollständiger GPU-Auslagerung wird dadurch auch der RAM mit GPU-Kosten belastet. Für die Flash-Next-Automatik auf einem ROCm-Gerät verwendet der neue Quellstand das Gerätebudget mit zusätzlicher Windows-LOCAL-Grenze. Eine getrennte Host-Notbremse bleibt erhalten. Bei Teil-Offload und Sonderkonfigurationen bleibt die vorherige Strategie aktiv.
2. **PASS** für den lokalen C++17-Test mit UBSan. Die vorherige Rechnung wird mit denselben Parametern reproduziert. Synthetische Fälle decken wenig Host-RAM, Grenzen beider GPU-Werte, die Nachprüfung, verlorene Messwerte, Wiedereinstieg und explizite Einstellungen ab.
3. **PASS** für den [ersten Windows-Rechentest](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50869877033) und den Abgleich aller 132 Quelldateien. **FAIL** beim anschließenden Kompilieren des Servers. Der DXGI-Header bringt das Windows-RPC-Makro `small` in Konflikt mit dem bisherigen KV-Typtest. Den Makrozustand um die Einbindung gekapselt. Das verändert die Rechenregeln nicht.
4. **PASS** für den [korrigierten Windows-CPU-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50870718625) aus [1d6f462](https://github.com/Griggelor/Qwen4-Rulith/commit/1d6f462bf70b4a23805bdb024216691e25626c95). Alle 132 Quelldateien geprüft. Test58-Vergleich, neue GPU-Rechenfälle, Startprüfung mit beiden freigegebenen DFlash2-Dateien und synthetischen Ziel- und MTP-Headern sowie Bildprobe mit 36 identischen Greedy-Tokens bestanden. Die DXGI-Prüfung meldete auf dem Windows-Testrechner keinen passenden 8060S-Adapter.
5. **PASS** für den [Abgleich beider DFlash2-Tensorverzeichnisse](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50870909608). Beide SHA-256-Werte bestätigt. Je 81 Tensoren, keine vollständigen Eingabe- oder Ausgabetabellen. Die von Gufo gemeldete Ersparnis für BF16 und Q6_K wird nicht als Einsparung in unserer Konfiguration verbucht. Die drei Gufo-Vorschläge sind bewertet. Die Änderungen an den Gufo-Kerneln und der DFlash2-Breitenwahl sind nicht Bestandteil des Patches.

**NOT_RUN** für GPU-Ausführung auf der 8060S, tatsächliche Windows-LOCAL-Werte, Dualbetrieb in Studio und Geschwindigkeitsvergleiche. Der damalige Zwischenstand hatte noch keinen HIP-Paketexport. Die anschließende Paketprüfung ist oben dokumentiert.

---

# Test58 · Nano, Flash Next und Muse

**21.12.2026** · [Arbeitszweig](https://github.com/Griggelor/Qwen4-Rulith/tree/test58-nano-guard) · [Engine c36e211](https://github.com/Griggelor/Qwen4-Rulith/commit/c36e211082dcaf8df2368d62f2ec30fbced13fe8) · [Ausgangsstand Test57](https://github.com/Griggelor/Qwen4-Rulith/commit/3845f3235a16dbbe0a00592103fca41eb797d7eb) · [Änderungen](BUILD58.md) · [Roadmap](ROADMAP.md) · [Reproduktion](../verification/analysis58/README.md)

**[Test58 für Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218745/artifacts/17461365759)** · [Prüfsummen und Ablaufdatum](PORTABLE.md) · [Einstieg](START_HERE.md). Der native HIP-Bau, die unabhängige Archivprüfung und die Windows-CPU-Vergleiche sind bestanden. Experimenteller Stand für den Gerätetest.

## Entwicklung und Prüfnachweise vom 21.12.2026

1. Auf Grundlage der [Test57-Feldserie](FIELD57.md) drei Änderungen umgesetzt. Nano prüft bestätigte Ausgabetokens auf exakte Wiederholungen und kann bei aktiver Denkphase begrenzen. Flash Next bewertet Zeit pro Ausgabetoken und prüft bei automatischer Paarwahl die beiden freien Speicherwerte getrennt. Muse vergleicht DFlash2-Breiten in Blöcken und prüft nach schwachen Vorschlägen früher erneut. Die Phasenmessung meldet Zwischenstände. Elf Dateien im Overlay, 131 Einträge im Quellinventar.
2. **PASS** für die lokalen C++17-Kontrollen mit UBSan, den [Host-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218764), die [Windows-CPU-Matrix](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218828) und die [ONNX-Kontrolle](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218720). Geprüft sind auch die bisherigen Kopier-, Sampler- und Zustandskontrollen. Die NPU-Prüfung umfasst den CPU-Vergleich und den sicheren Rückfall.
3. **PASS** für die [Start- und Abbruchtests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218832) mit generierten Modellen und den beiden freigegebenen DFlash2-Dateien. Die Header bestätigen fünf lokale Schichten mit Fenster 2.048. Die Paarrechnung im Feldbeispiel ergibt 11.365 statt 24.677 MiB geschätzte Zusatzlast. Es gibt noch keinen Nachweis beider aktiven Drafter auf dem Gerät.
4. **PASS** für den [isolierten Flash-Bildvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218972). Fünf Antworten mit insgesamt 80 Greedy-Tokens entsprechen der kalten Referenz. Zwei Dekodierungen mit Präfix gegenüber vier ohne Wiederverwendung. Die synthetische Probe deckt auch die automatische Medienroute bei Temperatur 0,6, Abschaltung und Rückkehr zum Text ab.
5. **PASS** für den [Nano-Textlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218804). 7.225 und 7.359 Tokens mit und ohne MTP verglichen. Separater kalter Prefill über 130.000 Texttokens mit MTP, danach kurze Anfrage über 141 Tokens. Beide lieferten zwölf Ausgabetokens.
6. **PASS** für den [isolierten Nano-HTTP-Versuch](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849761534). Eine Grammatik erzwang einen Starttoken und einen Block von 157 Tokens. Der Schutz meldete drei Kopien und stoppte bei Token 786 im Zielbetrieb und bei gestreamtem MTP, ebenso mit deaktiviertem älterem Lookup. Der nächste Aufruf im selben Slot lieferte zwölf Tokens. Sichtbarer Text, Beobachtungsmodus und Rückfall auf die bisherigen Vorgaben erreichten jeweils die angeforderten 960 Tokens. Nur die Zulassung der winzigen Modellgröße wurde in der separaten CPU-Kopie geändert. Das ausgeschaltete automatische Profil erlaubt keine Aussage zur Ursache der Feldschleife.
7. **PASS** für den [Nano-Bildlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50850035641) aus unverändertem Engine-Quellstand auf Windows-CPU. 36 Greedy-IDs im kurzen Fall entsprechen der kalten Zielreferenz. Lang mit MTP zunächst 130.008 neue Positionen, dann 130.008 erhalten und sechs neu, schließlich 130.014 erhalten und sieben neu. Drei vollständige Antworten zu je zwölf Tokens, zwei erfolgreiche PNG-Decodes. Die langen Antworten haben keine separate Vergleichsreferenz. Synthetische Gewichte und kleiner LLaVA-Projektor.
8. **PASS** für lokale Diagnosekontrollen. Die Auswertung trennt reguläre Antworten, Schutzstopps, Abbrüche und unvollständige Läufe. In den sieben privaten Test55- und Test57-Protokollen sind 48 reguläre Abschlüsse und ein Abbruch zugeordnet. Mit einem lokalen Testserver acht Anfragen in vier frischen Prozessen geprüft. [Ablauf und Grenzen](../verification/analysis58/EXPERIMENTS.md). Keine privaten Daten im Repository.
9. **PASS** für den [nativen Windows-HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218745) mit ROCm und gfx1151. Acht Engine-DLLs gebaut, Launcher und CPU-Kontrollen aus dem extrahierten Paket ausgeführt. Die Prüfsummen von ZIP und Bauprotokoll wurden nach dem Export erfasst.
10. **PASS** für die [unabhängige Archivprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50854558910). Erneuter Download von Archiv und separatem Bauprotokoll. Beide ZIP-Prüfsummen, 335 Einträge, 131 Quelldateien, alle acht DLLs und Lizenzen abgeglichen. Die lokale Importprüfung umfasst 23 x64-Dateien und 4305 Symbole. Dynamisches Laden ist nur teilweise geprüft.
11. **PASS** für den [Vergleich der zehn Originalpakete](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50854889675). Test45, 48, 49 und 52 bis 58 stimmen für die geprüften Greedy-Ausgaben von Muse im Zielbetrieb und Nano mit F16- und Q8-Cache mit und ohne MTP überein. Die asymmetrische F32-Probe stimmt von Test54 bis Test58 bei jeweils gleicher Flash-Attention-Einstellung überein. Das heruntergeladene Test58-Paket bestand außerdem die beiden kürzeren kalten Nano-Prefills, die Profil- und Speicherstandskontrollen, Streaming, Verbindungsabbruch und Folgeanfrage sowie den kurzen Vergleich mit zwei PNGs. Die langen 130k-Proben liefen im separaten CPU-Bau.
12. [Einstieg auf main aktualisiert](https://github.com/Griggelor/Qwen4-Rulith/commit/5995e6cfbbb26a7c2a140dd5890709e996ccf306). Auf main wurde nur die README geändert. Der Paketbau bleibt auf dem oben genannten Engine-Stand.

## Offene Abnahme

**NOT_RUN** für Test58 mit Unsloth Studio auf der Radeon 8060S, die privaten Originalmodelle und den zurückgespulten Verlauf, reale Spitzenlast, NPU-Ausführung sowie gepaarte Zeit- und Qualitätsmessungen. Die freiwillige Anforderung eines vorzeitigen Endes der Denkphase ist separat zu prüfen. Aus den Kontrollen folgt keine Geschwindigkeitszusage. [Messprotokoll](BENCHMARK_PROTOCOL.md)

---

# Test57 · Nano, Bildhistorie und Drafterwahl

**21.12.2026 · [Bau 41730bf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826604971) und Export erfolgreich.** Aktiver Zweig [test57-nano-vision](https://github.com/Griggelor/Qwen4-Rulith/tree/test57-nano-vision), Stand vor dem Overlay [42b1dda](https://github.com/Griggelor/Qwen4-Rulith/commit/42b1dda10fd0edaf6f32792e2df28240659b92c9). [Änderungen und Prüfkriterien](BUILD57.md) · [Roadmap](ROADMAP.md) · [Test55 mit Nachtrag](FIELD55.md).

## 21.12.2026 · [Erste Studio-Feldserie mit echten Modellen auf der Radeon 8060S](FIELD57.md)

Vier Starts, 21 reguläre Abschlüsse und eine abgebrochene Nano-Folgeantwort. Der Paketstand bleibt unverändert. **Keine allgemeine Freigabe.**

- **PASS** für Nano mit 138.150 Texteingabetokens und erster Antwort. Keine erneute Regex-Meldung. **FAIL** für die lange Folgeantwort mit wiederholtem Absatz und Abbruch nach 4.926 Tokens. Die Ursache ist offen. **PASS** für einen separaten kurzen Bildtest mit 659 Bildzeilen.
- **PASS** für 16 Flash-Next-Antworten im MTP-Betrieb einschließlich zwölf Bild-Decodes. Mit Bildhistorie 30,18 statt 33,67 t/s. **BLOCKED** für den Versuch mit zwei Draftern durch die Speicherprüfung.
- **PASS** für eine Muse-Antwort mit DFlash2. Kalter Prefill 476,32 t/s, Decode 21,52 t/s. Kein nachgewiesener Geschwindigkeitsgewinn.
- **NOT_RUN** für den langen Nano-Verlauf mit bestätigter Bildverarbeitung, gepaarte Leistungsmessungen, vollständige Qualitätsprüfung und NPU auf dem Gerät. [Nächste Schritte](ROADMAP.md).

## Aktueller Prüfstand

- PASS für den nativen HIP-Bau einschließlich Launcher und Paketexport. PASS für die [unabhängige Archivprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50831610005). [Studio-ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826604971/artifacts/17450841573) mit [Prüfsummen](PORTABLE.md), 335 Einträgen und allen acht DLLs. PASS für den [Vergleich der neun Originalpakete](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50832008729) einschließlich der Kontrollen für Start, automatische Auswahl, Streaming und Abbruch. [Nur der Dokumentationsverweis auf main](https://github.com/Griggelor/Qwen4-Rulith/commit/ca4c655b37ae34e0730e094069c37963990a526a) wurde aktualisiert. Der gebaute Engine-Stand ist unverändert.

- PASS [vollständiger Bildvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50828891190). Alle 80 Greedy-Ausgabetokens der fünf Anfragen sind identisch zur kalten Zielreferenz. Die Bildfolge verwendet 61 und dann 93 Positionen wieder. Zwei statt vier Bild-Decodes im synthetischen Test.
- PASS [Windows-Prefilltest](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50829315495) für 7.225 und 7.359 mit und ohne MTP auf synthetischen Nano-Gewichten. Auch 130.000 Texttokens mit MTP ohne Cache oder Kürzung sowie danach 141 Tokens bestehen. Alle sechs Anfragen erzeugen jeweils zwölf Ausgabetokens.
- REPRODUZIERT mit dem [Originalpaket Test55](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50828642674). 130.014 gemischte IDs gelingen. 390.000 zusammenhängende Ziffern verursachen HTTP 500 und `regex_error(error_stack)`. Test57 liefert dafür exakt 130.000 erwartete IDs. Damit ist eine Fehlerklasse reproduziert. Welcher Abschnitt im privaten Chat auslöste, ist weiter unbekannt.
- PASS für den [isolierten HTTP-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50827799426). Beide Köpfe schlagen Tokens vor. Ziel und Paar stimmen bei 0 und 0,6 überein. Das Einzel-MTP für Logprobs stimmt mit eigenständigem MTP überein. PNG, Bildhistorie, zweites Bild, Veto und Rückkehr zum Paar bestehen.
- PASS für den [Windows-Tokenizertest](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50827534013/job/156865963393) mit 130.014, 130.000 und 130.000 erwarteten IDs sowie je einer normalen und gestreamten Folgeantwort. Im ersten Durchlauf scheiterten andere Schritte am alten Medienmarker und am Sammelvergleich. Der [abschließende HTTP-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50828891190) und der ausgelieferte Launcher bestehen.
- PASS für die [CPU-Matrix unter Windows](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826605076) und die [Feldregression](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826604891) mit beiden zugelassenen Flash-Drafterdateien. Der [neue Auswerter](../verification/analysis57/report.py) bestätigt lokal alle 27 Test55-Abschlüsse samt Zählervergleich und 16 Regex-Meldungen.
- PASS für die [vollständige Host-Matrix](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50827035570) einschließlich der 130 Quellprüfsummen, Tekken, Muse, GDN und Routing. PASS für das [unabhängig heruntergeladene Test56-Archiv](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826929884) mit [Prüfsummen](../verification/analysis56/package.json), 335 Einträgen, 23 x64-PE-Dateien und 4.300 geprüften lokalen Importsymbolen.
- PASS für den [isolierten ONNX-Test](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826604914). Die unabhängige Archivprüfung verwendet das getrennte DLL-Protokoll.

## Chronik der ersten Prüfläufe

- PASS lokal für den extrahierten GDN-Kern mit zwei Köpfen, Schreibschutz, Replay und Speichergrenzen unter UBSan. Im [ersten Host-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826604889) bestand Tekken. Danach fehlte ein temporäres Verzeichnis im Muse-Test. Dieser nutzt nun das Systemverzeichnis.
- PASS lokal für den iterativen Splitter, die Kopierschleife von Muse, die Kostensteuerung und die Reproduktion der zehn geänderten Dateien. 130 Einträge im neuen Quellinventar.
- FAIL der [Windows-Diagnose auf Test56](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50825156771). Mit korrigierter Ladeoption liegt der Fehler in der CPU-Funktion für verzögerte GDN-Zustandsupdates. Index und Schreibschutz sind in Test57 korrigiert. [Erster Test57-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826604708) ohne Zugriffsverletzung und mit identischen Greedy-Tokens. FAIL des globalen Vergleichs bei 0,6. Der Test trennt jetzt die vier Paaranfragen vom temporären Einzel-MTP für Logprobs und prüft zusätzlich alle fünf mit identischem Ziel-Sampler. Der erste PNG-Versuch traf mit einem statischen statt des laufzeitabhängigen Medienmarkers auf HTTP 400. Die Korrektur liest den Marker aus `/props`.

## Chronik bis Test56

Der folgende historische Zwischenstand beschreibt den früheren Zweig. Die dort offenen HTTP- und Archivprüfungen sind oben mit ihren abschließenden Test57-Nachweisen verlinkt.

### Test56 · Automatischer Drafterwechsel

**21.12.2026 · Zwischenstand** · Der Zweig baut auf [Test55](https://github.com/Griggelor/Qwen4-Rulith/tree/test55-auto-media-replay) auf. Der native Windows-Bau ist erfolgreich. Der isolierte HTTP-Vergleich und der PNG-Ablauf sind fehlgeschlagen. Es gibt noch keine Freigabe auf dem Zielgerät.

Flash Next erhält eine automatische Paarwahl, einen zeitbasierten Wechsel für Text und eine MTP-Übergabe für Medien. Temperatur 0,6 wird über den Ziel-Sampler geprüft. Der lokale Test mit festen Logits, der Speicher- und Richtlinientest sowie der Test der Umschaltmethoden mit echten MTMD-Blöcken und simulierten Treibern sind bestanden.

- PASS mit [128 geprüften Quelldateien und Host-Matrix](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50815889341), [Windows-CPU](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50814992666), [Feldregression und Startprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50814399950) sowie [ONNX-Kontrolle](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50814992695).
- FAIL im [ersten isolierten HTTP-Vergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50815543545). Die schmale CPU-Testgeometrie brach auch im Zielmodell allein ab. Der isolierte Teststart übernahm zudem einen Dateialias. Der [spätere Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50816852894) endet bei Temperatur 0 und 0,6 sowohl direkt als auch im Paar mit Windows-Code `0xC0000005`. Der [Diagnoseversuch](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50817701888) scheitert bereits beim Start an `--no-mmap`. In beiden isolierten Skripten die [gültige Ladeoption](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/common/arg.cpp#L2700-L2717) einsetzen und die ursprüngliche Ursache getrennt prüfen.
- PASS für den [nativen Windows-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50815204342) bei `92ab1d00` einschließlich des Paketexports. Unabhängige Archivprüfung, Acht-Pakete-Vergleich und Nachweis des automatischen Wechsels auf der Radeon bleiben offen. Test56 mit echten Zielgewichten in Studio, HIP-Durchsatz und NPU sind NOT_RUN.
- [Test55 als Gerätevergleich](FIELD55.md) liefert 27 Antworten bei Temperatur 0,6. Flash mit Einzel-MTP erkennt vier Text- und 16 Medienanfragen. Bei der Übernahme in Test56 die Bildhistorie, die Rückkehr zu Text und die Kosten des Moduswechsels gesondert prüfen. Der Nano-Fehler im Tokenizer ist auch auf diesem Zweig zu testen. Die Test55-Feldwerte gelten ausschließlich für `5041f44c`.

[Bedienung](BUILD56.md) · [Prüfaufbau](../verification/analysis56/README.md)

# Test55 · Flash Next, Muse und Nano

**21.12.2026 · [Bedienung und Grenzen](BUILD55.md)** · [Prüfsummen](PORTABLE.md) · [Roadmap](ROADMAP.md) · [Reproduktion](../verification/analysis55/README.md)

**Experimentelles [Studio-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50805586325/artifacts/17441606312) für Windows x64, HIP, gfx1151.** Alle sieben Entwicklungsbereiche sind im Testzweig vertreten. [Fallprotokoll und Messwerkzeuge](../verification/analysis55/README.md) unterscheiden die umgesetzten Regeln von der noch ausstehenden Gerätequalifikation. Im [ersten Studio-Feldtest auf der Radeon 8060S](FIELD55.md) schlossen alle drei Modelle insgesamt 27 Antworten ab. Die Freigabe bleibt wegen der Nano-Tokenisierung und ausstehender Kontrollen offen. Die letzte Host- und Windows-Prüfung ist dem unten verlinkten Bau zugeordnet.

| Auftrag | Stand im Paket | Nachweis und Grenze |
| --- | --- | --- |
| 55a | Endtoken, Replay, Abbruchschutz | PASS für begrenzte HTTP-Regression und Kontrollantworten. Abbruch exakt innerhalb einer realen GPU-Rücknahme NOT_RUN. |
| 55b | Nano-HC-Eingaben und F32-Vertrag | PASS mit isolierter F16- und BF16-Mischmatrix, weiteren F16-HC-Gewichten und F32-Kontrolle. Gerät mit MXFP4 MoE und MTP lädt und liefert vier Antworten. Danach FAIL im Tekken-Tokenizer. HC-Matrixtyp und isolierte Parität offen. |
| 55c | EXL3-Früherkennung, Konflikte, Einzelvorgaben | PASS in der Windows-Argumentverarbeitung. Studio erkennt Flash EXL3 mit Projektor und wählt MTP automatisch. Kein Retry in dieser Serie. |
| 55d | Lokale Kopfsuche, Medienentscheidung pro Anfrage | PASS mit zwei echten DFlash2-Dateien und synthetischen Zielheadern sowie echten MTMD-Datenstrukturen auf dem Host. Gerät mit Projektor und Einzel-MTP zeigt vier Text- und 16 Medienanfragen. Rückkehr zu reinem Text, Audio und Dualleistung offen. |
| 55e | Muse-Grenze, Microbatch bei Speicherdruck, Test53-Split | PASS für Planer, CPU-Abgleich, Speicherzähler und Rückfall. Echte Speicherwirkung, HIP-Beschleunigung und NPU-Ausführung NOT_RUN. |
| 55f | Kostenauswahl, Tiefe, Pausen, Zahlen und Quellen | PASS für bekannte Zähler-, Kopier- und Verwerfungsfälle. Feldwerte bis 141.497 Kontexttokens und sieben bestätigte Kopierpositionen bei Muse. Gepaarte Vergleiche je Aufgabenklasse offen. |
| 55g | Bestandsschutz und portables Archiv | PASS für [Neubau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50805586325), [unabhängige Archivprüfung](../verification/analysis55/package.json) und [sieben Pakete](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50810280763). Dynamisches Nachladen unter allen Gerätetreibern nicht vollständig geprüft. |

## Chronik Test55 · 21.12.2026

- [Feldserie 1](FIELD55.md) zum Bau `5041f44c` mit drei privaten Protokollen. Alle 27 Anfragebilanzen konsistent, keine Rücknahme ausgelöst. Nano erreicht 1.277,80 t/s bei 7.225 frischen Tokens. Anschließend 16 Regex-Fehler in zwei Gruppen nach der vierten Antwort, 14 protokollierte Serverfehler mit Code 500. Alle gemeldeten Ausdrücke stimmen mit dem verifizierten Test55-Quellstand überein. Flash nutzt die Bildhistorie bei 15 Folgeanfragen. Muse bestätigt neun siebte Kopierpositionen.

- [Technischer Stand b3154412](https://github.com/Griggelor/Qwen4-Rulith/commit/b3154412795b878333c182545b2d87d52e76315d) auf [Test54 mit Feldanalyse](https://github.com/Griggelor/Qwen4-Rulith/tree/a5d123167f1289fa7a2f2848facda2e8ee5a71a0). 13 geänderte oder neue Engine-Dateien, 126 kontrollierte Quellstände. Das historische Inventar, Lizenzen und alte Pakete sind unverändert.
- [Windows-CPU](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50801446257) PASS. Künstliche Zielmodelle, Nano bis 7.359 Eingabetokens, Vergleich F16/Q8_0, MTP, Muse und isolierte DFlash2-Positivfälle, persistente Zustände, Zweig- und Profilkontrollen. Zwei echte, hashgeprüfte Flash-DFlash2-Köpfe wurden ohne Flash-Ziel auf CPU geladen. [Isolierte Laufzeitprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50801446245) PASS. CPU-Orakel und Ablehnung eines ungeeigneten Providers, reale NPU NOT_RUN.
- [Erster Hostlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50801446174) FAIL wegen eines fehlenden Zählers in der Test45-Attrappe. [Nur Testadapter ergänzt](https://github.com/Griggelor/Qwen4-Rulith/commit/b6a3cf15022df6c93dd8407c95e0612d1656a610). [Wiederholung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50801724386) und [erweiterter Hostlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50803088218) PASS. Echte MTMD-Platzhalter und Präfixgrenzen, neun numerische HC-Vergleiche, 7 × 200.000 Samplerbeobachtungen, 7.560 Prefill-Pläne, 693 Maskenfälle, 1.339 Expertenszenarien. Keine reale Ausführung der HIP-Kernel in diesen Tests.
- [Test54-Baseline](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50804508052) PASS für die Reproduktion zweier Fehler. Die F32-Kontrolle läuft. Allein der Wechsel der 3×3-Mischmatrizen auf F16 reproduziert `comb->type == GGML_TYPE_F32`. Der Grammatikfall bei Temperatur 0,6 reproduziert den Stillstand mit 64 Durchläufen, 192 Zeilen und null neuer Draftzeit je Fenster. Das belegt beide Fehlermechanismen an kontrollierten Beispielen. Das konkrete Endtoken und der genaue HC-Gewichtstyp des ursprünglichen Feldfalls bleiben unbekannt.
- [Erster Windows-Feldvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50803088230) PASS für die automatische Profilauswahl, 20 n-Gramm-Fälle gegen 20 Direktkontrollen und gemischte HC-Gewichte einschließlich unfusioniertem Pfad, GEMM und MTP. Zehn terminale Replays mit ein bis drei Zeilen ohne Bonus.
- [Erweiterung mit echten Sidecars](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50803719928) PASS für Dateiauswahl, Konflikte, Greedy, Projektor, Sampling und Mehrdeutigkeit. Gesamtjob FAIL im neuen Messprogramm, das eine separate Streammeldung je Token voraussetzte. UTF-8-Teilfolgen können die Ausgabe verzögern. Der korrigierte Test vergleicht Streampositionen und vollständige Kontrollantworten separat.

- [Kontrolllauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50804508269) PASS für Streaming mit vollständiger Gegenprobe, Verbindungsabbruch und Folgeauftrag. FAIL beim Vergleich von F16 ohne Flash Attention mit F32 bei aktivierter Flash Attention. Der überarbeitete Test hält die Attention-Einstellung für den Speichervergleich konstant und meldet das Ergebnis zwischen den F32-Varianten separat. Der abgelehnte Doppelpfad hatte den korrekten Fehlercode, die Diagnose wurde beim Prozessende in einem Lauf verschluckt. Der Server wartet jetzt auf den Logger und beendet seinen Hintergrunddienst. Dazu kommen die Herkunft der Nano-Einstellungen und getrennte Zähler für Stream-Ereignisse und Generierung. Der [erste Vollbau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50801446230) lief erfolgreich durch. Für den Download gilt ausschließlich der nachfolgende Bau.
- [Erste Zusatzprobe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50807255402) FAIL beim Schreiben von Unicode in eine CP1252-Konsole mit blockierter temporärer Datei. [Wiederholung mit UTF-8 und üblicher Windows-Bereinigung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50807479642) PASS. Schon Test54 liefert beim asymmetrischen F32-Modell bei Flash Attention an und aus unterschiedliche Tokens. Innerhalb einer Einstellung stimmen Direktrechnung und MTP überein. Der Paketvergleich hält diese Einstellung je Test konstant. Eine Token-Identität zwischen verschiedenen Attention-Implementierungen wird nicht behauptet.
- [Maßgeblicher Quellstand 5041f44c](https://github.com/Griggelor/Qwen4-Rulith/tree/5041f44c5adf268b127f7393306cf286d54f67c8) · [Host](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50805586352), [Windows-CPU](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50805586401) und [ONNX-Kontrolle](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50805586335) PASS. Alle fünf Wiederholungen der Konfliktprüfung lieferten die erwartete Diagnose.
- [Erweiterte Windows-Wiederholung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50805586290) PASS für F16/BF16-Mix, MTP und Flash Attention jeweils an und aus, Drafterauswahl, Windows-Prozessspeicher, Streaming, Verbindungsabbruch und Folgeauftrag. Die echten DFlash2-Dateien wurden bei der Auswahl mit generierten Ziel- und MTP-Headern kombiniert.
- [Vollbau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50805586325) und anschließende [Archivkontrollen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50810280763) PASS. Aus dem heruntergeladenen Paket wurden dieselben Fälle wiederholt. Getrennte Kontrollen für F16 und Q8_0, Greedy-Tokenvergleich mit sechs früheren Builds, persistente Zustände und Einzelabschaltungen. Für die asymmetrische F32-Kontrolle sind die Tokenfolgen zwischen Test54 und Test55 bei ausgeschalteter Flash Attention identisch und bei eingeschalteter Flash Attention ebenfalls identisch. [Test54](TEST54.md) bleibt Rückfall. Keine Aussage über die Geschwindigkeit auf dem Zielgerät.

## Archiv · Test54a und Test54b

**21.12.2026 · [Echtsystembefunde](FIELD54.md) und [Plan Test55](TEST55.md).** Erste Studio-Läufe liegen vor. Nano-Start FAIL an der HC-F32-Prüfung auch mit angefordertem Test54-Profil. Flash Next mit MTP sowie Muse mit DFlash2 erzeugen Text. Flash-Doppelkonfiguration wie vorgesehen abgewiesen, anschließender n-Gramm-Retry mit ausbleibendem Fortschritt FAIL. Der echte Flash-DFlash2-Einzel- und Dualvergleich bleibt NOT_RUN. Kein neuer Bau, keine geänderten Vorgaben. Die ältere Momentaufnahme unten dokumentiert den Stand vor den Studio-Läufen.

## Paketprüfung vor den ersten Feldmessungen

21.12.2026 · [Test54a und 54b](TEST54.md) · [Studio-ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766448048/artifacts/17425510678) · [Prüfsummen](PORTABLE.md) · [Prefill](PREFILL54.md) · [Roadmap](ROADMAP.md). Bau e003f1f49c1c08744fdeb6dd11789a8c6714c52a, Paketprüfung, Host- und CPU-Regression einschließlich sechs Originalpaketen PASS. Test53 bleibt Referenz. Tatsächlicher HIP-Dispatch, Geräteparität, Studio, NPU und reale Modelle NOT_RUN. Keine Aussage zu Durchsatz oder Speichergewinn.

## Verlauf Test54

- 21.12.2026 · [Vollständiger Wiederholungslauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50772652598) PASS. Sechs archivierte Pakete verifiziert, synthetische Muse- und Nano-Tokens identisch, beide Nano-Cacheformate mit und ohne MTP. Expliziter CPU-Rückfall mit allen vier Test54b-Schaltern bei F16 und Q8_0 PASS, neun neue Profilfälle, Q8-Prefill und Neustartprüfungen PASS. Die Anpassungen am Test erfolgten gemeinsam. Welche Einzelbedingung den ersten Start verhindert hatte, ist nicht isoliert. Das geprüfte Archiv blieb unverändert.
- 21.12.2026 · [Erster Paketvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50772218905) bestätigt alle sechs Archive, übereinstimmende synthetische Muse- und Nano-Tokens, Q8-Prefill, Checkpoints und die neun Test54-Profilfälle. Der zusätzliche CPU-Vergleich endete beim Serverstart. Der Test übernimmt jetzt die Geräteauswahl und das temporäre Verzeichnis des bestehenden Nano-Tests, trennt reine GPU-Diagnose und meldet kategorisierte Startfehler. Keine Änderung der Engine.
- 21.12.2026 · [Export der acht Bau-Hashes](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50772109272) und [unabhängige Archivprüfung](../verification/analysis54/package.json) PASS. Alle 335 Archiveinträge, 120 Quellpins, acht DLL-Abgleiche, 23 x64-PE-Dateien, 4.296 lokale Importverweise, Lizenz und Test43-Laufzeitbasis geprüft. Vergleich der sechs Originalpakete gestartet.
- 21.12.2026 · [Windows-Vollbau und Paketkontrollen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766448048) PASS. Archiv erneut heruntergeladen, äußere SHA-256 bestätigt, 335 Einträge und 120 Quellpins vorhanden. Der [erste separate Digest-Export](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50767556924) scheiterte am Terminalfilter der GitHub-CLI. Der korrigierte Export liest den Byte-Stream ausschließlich in einen Parser und veröffentlicht nur acht geprüfte Dateinamen mit Größe und Hash.
- 21.12.2026 · [Direkte Prüfung der Quellabschnitte](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50769058726) PASS. 20 Schreibüberschneidungen abgewehrt, gemeinsames Lesen zugelassen, Ereignisreihenfolge simuliert. 125 Maskenfälle mit Padding und Broadcast, 150 Routerzeilen, 100 synthetische Screening-Matrizen sowie die Analyse vollständiger und unvollständiger Zeitlisten bestanden. Der Prüfstand in den Detailseiten unterscheidet den Windows-Objektbau vom Geräteaufruf.
- 21.12.2026 · [Erweiterter Replay](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50767347608) mit sechs echten GGML-Referenzfällen und [Windows-Objektbau der drei Sonden](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50767347866) PASS. Lokale Simulation direkt extrahierter Quellabschnitte prüft Schreibüberschneidungen, Stream-Reihenfolge, Maskierung, endliche Schlüssel und Screening. Neue Auswertung für vollständige Prefill-Traces und getrennte Laufzeitvergleiche.
- 21.12.2026 · [Linux mit Windows-Quellstand](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766447933), [ONNX-Kontrolle](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766448343) und [Windows-CPU](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766447946) PASS. [16 Läufe, 512 Tokens](../verification/analysis54/controls.json). Die skalare Muse-Kontrolle mit 81 × 32 Werten wich wie in Test53 ab. Der Server verwendete das native Ergebnis, alle Greedy-Tokens blieben gleich. [Neue Prefill-Proben](../verification/analysis54/prefill_graph.cpp) im Folgecommit 57de13b3, sechs Zeilen- und Indexvergleiche auf CPU lokal PASS. Separate Prüfung der DLL-Hashes vorbereitet.
- 21.12.2026 · [Quellkette bis Test53](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50764574709) PASS. Lokaler Replay der Overlay-Hashes, 7.560 Planungsfälle, 693 Maskenfälle sowie GDP-Hostprüfung PASS. Kontrollierte [Projektionen](OVERLAP54.md), [MTP](DECODE54.md), [GDP](GDP54.md), [Router](ROUTER54.md), [MXFP4](SPARSE54.md), [Experten](EXPERT54.md) und [Ausgabekopf](SCREEN54_SHADOW.md) integriert. HIP-Läufe ausstehend.
- 21.12.2026 · Aufbau des geprüften Ausgangsstands für Nano-Decode und Prefill auf gfx1151. Test53 bleibt Referenz. Keine Freigabe und kein Geräteversuch.

# Test53 · Windows-Kandidat vor der Geräteabnahme

[Studio-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50695712819/artifacts/17394985285) · [Prüfsummen](PORTABLE.md) · [Schalter](TEST53.md) · [Roadmap](ROADMAP.md) · [NPU](NPU53.md)

**Bau `972451c3210324c97c670224f96e1f2aedffd75a`** auf Test52. Echte Zielmodelle, gemeinsame Flash-EXL3-Inferenz, HIP-Gerät, Vitis-AI-Gerät und Studio sind NOT_RUN. Die Prüfergebnisse begründen keine Geschwindigkeitsangabe.

| Prüfung | Ergebnis | Umfang |
| --- | --- | --- |
| Windows x64 HIP und Archiv | [PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50695712819) | [Prüfbericht](../verification/analysis53/package.json) mit 335 Einträgen und 113 Quelldateien. Neun neue Header- und Schalterfälle, historische Start-, Nano-, Checkpoint- und Zweigprüfungen. |
| Server und CPU | [PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50695712817) | [16 Kontrollanfragen](../verification/analysis53/controls.json) mit 512 ausgegebenen Tokens, vier Zweigprüfungen mit einer Wahl der Alternative und zwei Neustarts mit jeweils 2.048 wiederverwendeten Tokens. Beide tatsächlichen Flash-Drafter separat geladen. |
| ONNX Runtime | [PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50695712807) | Der Produktionspfad verweigert die reine CPU-DLL. Separate CPU-Kontrolle bestätigt Sitzungstreffer, Änderungen an Form und Gewicht und korrekte Werte. |
| Linux und GGML | [PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50696196936) | Unveränderte 113 Hashes, historische Suite, Profil, Zweigbudget, geteilte Graphen mit 64 und 128 Spalten, bitgleiche Ausgabe bei ganzzahligen Testwerten, Fehlerfall, kodierte Wiederherstellung und erneute Freigabeprüfung. |
| Fünf Originalarchive | [PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50696824391) | Identische Greedy-Tokens für synthetisches Muse direkt und Nano mit F16- und Q8_0-KV jeweils direkt und mit MTP in Test45, Test48, Test49, Test52 und Test53. Das heruntergeladene Test53 wiederholte zusätzlich Q8-Prefill, Checkpoint-, Neustart- und neun Profilprüfungen. |

**Numerische Grenze** Beim kleinen synthetischen Muse-Server ergab der Vergleich der skalaren CPU-Kontrolle mit dem nativen Ergebnis bei 81 Zeilen und 32 Spalten `exact=0 next=disabled`. Der Server behielt die vollständige Referenz und die ausgegebenen Tokens stimmten überein. Das ist ein belegter Rückfall. Eine erfolgreiche Freigabe der Teilung für Muse ist damit offen.

## Chronik

Am 21.12.2026 entstand Test53 direkt aus Test52. Die vier neuen Header und fünf Änderungen an bestehenden Dateien betreffen die [Profile](PROFILE53.md), das [Zweigbudget](BRANCH53.md) und die [Aufteilung](NPU53.md). Die erste [unmittelbare Linux-Vorbereitung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50696059402) scheiterte am historischen Test40-Inventar. Die korrigierte Prüfung übernimmt den verifizierten Windows-Quellunterschied und prüft das vollständige Inventar erneut unter Linux. Die früheren Hashes und alle Test52-Rezepte blieben unverändert.

Der unabhängige [Paketvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50696824391) wurde am 21.12.2026 nach der Archivprüfung abgeschlossen. Gegenüber Test52 blieben 328 von 334 Manifestdateien bytegleich. Geändert wurden vier Engine-DLLs, der Einstiegszettel und die versionierte Quellübersicht. Die Test52-Rezepte und deren Paket blieben auf dem ursprünglichen Zweig erhalten.

# Test52 · Windows-Kandidat vor der Geräteabnahme

[Roadmap](ROADMAP.md) · [Schalter und Grenzen](TEST52.md) · [Paket und Prüfsummen](PORTABLE.md) · [Eingaben](CASES52.md) · [Reproduktion](../verification/analysis52/README.md)

**Bau `1af8cb6e1db169e7ea60b1270f37dfd4051c50fd`** auf dem Test49-Inventar. Alle vier Erweiterungen sind standardmäßig ausgeschaltet. Kein Test am Echtsystem, keine Änderung an installierten Engines oder Modellen, keine Leistungsfreigabe.

| Prüfung | Ergebnis | Beleg |
| --- | --- | --- |
| Windows x64 HIP und Archiv | [PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50692224725) | [Unabhängige Prüfung](../verification/analysis52/package.json) mit 335 Einträgen und 109 Quelldateien. Start, bisheriger residenter Checkpoint, unabhängiger Neustart, Nano und beide logischen Sequenzen geprüft. |
| Server und CPU | [PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50692224768) | [Auswertung](../verification/analysis52/controls.json) enthält vier gemeinsame Prüfungen, davon eine mit Auswahl der Alternative. Zwei Neustarts mit genau 2.048 wiederverwendeten Tokens, darunter einer nach unterbrochener Ausgabe. |
| Windows ONNX Runtime | [PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50692224794) | Unabhängige Rechnung der generierten Matrix, Produktionspfad verweigert CPU als NPU. Der CPU-Kontrollknoten lief einmal und behielt bei einer numerischen Abweichung die unveränderte Referenz bei. |
| Flash Dual | Hostkontrolle PASS, reales Trio NOT_RUN | Der Index erreicht sieben. Die Transaktionsprüfung nutzt simulierte Zustände. Beide zugelassenen DFlash2-GGUFs wurden einzeln auf CPU geladen. |
| Archivvergleich | [PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50693003382) | Gleichheit der synthetischen Muse-Ausgabe und der Nano-Ausgabe mit F16 und Q8_0, jeweils direkt und bei Nano zusätzlich mit MTP, über Test45, Test48, Test49 und Test52. Q8-Prefill und Neustarts erneut am heruntergeladenen Paket geprüft. |
| Studio und Geräte | NOT_RUN | Die Radeon-Leistung, die tatsächliche Vitis-AI-Ausführung und die gemeinsame Modellabnahme sind offen. |

## 21. Dezember 2026 · Archivvergleich abgeschlossen

Der [separate Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50693003382) hat die vier Originalarchive und ihre Inhalte vor dem Ausführen gegen die festgeschriebenen Prüfsummen abgeglichen. Der heruntergeladene Test52-Bau bestand den Neustartversuch einschließlich Prozessabbruch auf einem weiteren Runner. Die [Testeingaben](CASES52.md) bleiben für die Geräteabnahme festgelegt. Die vier Erweiterungen erhalten keine automatische Aktivierung.

## Abschluss der integrierten Prüfungen

In den 16 Greedy-Kontrollen wurden 384 Tokens vorgeschlagen und 186 angenommen. Die 228 Verifikationen stimmen mit der unabhängigen Serverabrechnung überein. Von 512 Ausgabetokens lagen 21 außerhalb der erfassten Rundenzeiten. Diese Zahlen sind keine Durchsatzmessung. Die Hostprüfungen deckten 36 Schalterkombinationen, 1,4 Millionen Sampling-Ziehungen, die Maskenbits, Verdrängung bei voller Speichergrenze und beide Fälle des Projektionsvergleichs ab.

Der [zweite Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50691564810) reproduzierte den Neustartfehler. Für den geprüften Bau wird der Schlüssel aus der stabilen Windows-Engine-Umgebung gebildet. Welche einzelne flüchtige Prozessangabe den ursprünglichen Unterschied verursachte, wurde nicht isoliert.

## 21. Dezember 2026 · Speicheridentität und Protokollierung

Die Windows-Identität verwendet jetzt die konkret geladenen Kernbibliotheken, die DLL-Dateien im Engine-Ordner, vorhandene Kernelpakete und sortierte Engine- und Backend-Einstellungen. Sie hängt dadurch nicht von der Reihenfolge aller Einträge und von kurzzeitig geladenen Hilfsmodulen ab. Frühere Testeinträge werden wegen der Formatkennung neu berechnet. Beim [erweiterten CPU-Test](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50691565767) meldete die Antwort nach dem Abbruch 2.048 wiederverwendete Tokens. Vor dem sofortigen Prozessende fehlte die erwartete Protokollzeile. Der reguläre Testabschluss lässt dem asynchronen Logger jetzt Zeit, beide Nachweise bleiben verbindlich. Der absichtliche Abbruch erfolgt weiterhin sofort. Der [isolierte ONNX-Vergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50691955851) bestand einschließlich der Ablehnung einer reinen CPU-Laufzeit.

## 20. Dezember 2026 · Unterschiede zwischen CPU und Windows-Paket

Der [erste CPU-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50690938761) bestand vollständig. Beim [ersten Pakettest](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50690938736) kam es nach Neustart zu einem Cache-Miss. Die Hauptprüfung hat diesen Kandidaten zurückgehalten. Der [separate Laufzeittest](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50691703107) scheiterte vor der Kompilierung am fehlenden Arbeitsverzeichnis. Der isolierte Job legt es jetzt selbst an. Der [zweite Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50691867638) stoppte an der Hashkontrolle des isoliert gepatchten Headers. Für diesen Schritt gilt nun dieselbe LF-Konfiguration wie im Hauptbau.

## 20. Dezember 2026 · Separater ONNX-Vergleich

Die [Windows-Kontrolle](../.github/workflows/test52-runtime.yml) verwendet eine über SHA-256 fixierte CPU-Laufzeit ausschließlich im isolierten Prüfprozess. Die Produktionsschnittstelle muss diese als NPU ablehnen. Der unabhängige CPU-Aufruf muss den vom unveränderten Header erzeugten ONNX-Graphen laden und vier vorab festgelegte Ergebnisse liefern. Der Test ändert das Studio-Paket nicht.

## 20. Dezember 2026 · Zweite Prüfung von Test52

Der [erste CPU-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50690938761) hat die Auswahl des zweiten Zweigs, die Ausführung des CPU-Kontrollknotens, den Neustart und den Rückfall nach Beschädigung bestätigt. Die Nachprüfung erweitert den Schutz gegen Modellwechsel während der Initialisierung und prüft einen geänderten Präfix sowie den Prozessabbruch nach Beginn der Ausgabe. Bei einem vollständig restaurierten Präfix ist kein Zurückspulen auf einen älteren Teilzustand erforderlich. Der optionale ONNX-Ausgabepuffer überlebt nun die Freigabe des zugehörigen Tensorobjekts. Das [Entwicklungsprogramm für drei Modelle](../verification/analysis52/trio.py) bleibt bis zur Geräteabnahme unbenutzt. Die Überprüfung seiner Auswertung mit zwei positiven und sieben negativen Fällen bestand.

## Bisheriger Nachweisstand bis Test51

**20. Dezember 2026. Entwicklung vor der Geräteabnahme.** [Roadmap](ROADMAP.md) · [Schalter](TEST48.md) · [Pakete und Prüfsummen](PORTABLE.md) · [Prüfverfahren](../verification/analysis49/README.md)

| Prüfung | Stand | Aussage |
| --- | --- | --- |
| Test46 und Test47 | PASS für Quellstufen und Hostkontrollen | Moduswahl, Grenzen, Pausen, Zeitwerte und bestätigte Kopierkette mit vorgegebenen Annahmen. Kein eigenständiges Windows-ZIP. |
| Test48 | [Windows PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50686735265) · [CPU PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50686735304) | Vollständiges [Paket geprüft](../verification/analysis48/package.json). Alle sechs Modusfälle, Exakt- und Schattenbetrieb, fester Sampling-Seed und Nano-MTP. |
| Test49 | [Windows PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50687365708) · [CPU PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50688517928) | Vollständiges [Paket geprüft](../verification/analysis49/package.json). Beide Muse-Tiefenregler mit Sampling, Pausenbeobachtung, Trefferklassen, vier TLAR-Vergleiche, Q8-Prefill und zwei echte Flash-Drafter ohne Zielmodell. |
| Test50 | [Paketvergleich PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50688751942) | Die drei Originalpakete lieferten dieselben Tokens auf den geprüften Eingaben. Checkpoint und kalte Neuberechnung stimmen überein. [Aufgeteilte Projektion](TEST50.md) auf CPU bestanden, tatsächliche NPU/GPU-Aufteilung BLOCKED. |
| Test51 | [Gemeinsamer Zielbatch PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50689115490) | [32 Fälle](TEST51.md) mit synthetischen Zielgewichten und echten Zuständen. Eigenständiges Prüfprogramm außerhalb des Servers. |
| Echtsystem | NOT_RUN | Keine Änderung an Studio, installierten Modellen oder Nutzer-Engine. Keine Aussage zu Radeon-Tempo, Stabilität, HIP-Dispatch, realer Sampling-Qualität oder Langkontext. |

## 20. Dezember 2026 · Abschluss der Prüfserie

Der ursprüngliche Test49-CPU-Job scheiterte am nicht ausgegebenen Graphmarker. Der [erste Wiederholungslauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50688168013) traf danach wie der erste Pakettest auf nicht dekodierbare Bytes im ausführlichen Log. Nach Anpassung des Teststarts und byteweisem Einlesen ist die vollständige Windows-CPU-Suite grün. Der Engine-Bau blieb bei `dba210120ba305f3b16ab9e075fa8c339b55a17c`. Der Q8-Test prüft zusätzlich die ausgeführte kompakte Attention nach der Graphberechnung.

Die [Rundenabrechnung](../verification/analysis49/controls.json) aus je 16 synthetischen Greedy-Anfragen stimmte für Angebote, Annahmen und Verifikationsrunden vollständig mit den unabhängigen Serverzählern überein. Test48 meldete 381 Vorschläge bei 227 Prüfungen, Test49 meldete 378 bei 226. Je 186 wurden angenommen. Von 512 Antworttokens je Lauf lagen 491 innerhalb gemessener Runden. Die Auswertung weist 21 Tokens außerhalb dieser Zeiten aus. Dazu gehören die 16 ersten Zielausgaben. Die Kosten der gesamten Antwort dürfen daraus nicht abgeleitet werden.

Der [Indextest](../verification/analysis49/copies.py) deckte Breiten drei bis sieben, bestätigte Fortsetzung, Teilablehnung, einmalige Rücknahme, Lexikon, Phrasen und Beobachtungsmodus ab. [Sieben Verteilungstests](../verification/analysis49/sampling.py) mit je 200.000 Ziehungen bestanden. Der [Dualtest](DUAL49.md) verwendete simulierte Zustände. Für den getrennten Test51 mit echter Bibliothek konnte Muse in acht Fällen direkt kürzen, Nano benötigte acht Neuaufbauten. Alle geprüften Fortsetzungen stimmten überein. Die Grenze drei für Flash Dual bleibt bestehen.

**Offene Umsetzung** betrifft die Serverintegration der Zweige, unabhängige persistente Zustände und das NPU-Backend. Für längere Dual-Kopien fehlt der Nachweis mit beiden Köpfen. Der experimentelle parallele [Gather](GATHER48.md) war auf dem Host langsamer und bleibt deaktiviert.

## 20. Dezember 2026 · Gemeinsame Zielverifikation als Test51

Der [Archivvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50688751942) hat für die synthetischen Testfälle identische Ausgaben mit den Originalpaketen Test45, Test48 und Test49 ergeben. Die [Test51-Prüfung](../.github/workflows/test51.yml) baut einen separaten Prüfer gegen die verifizierten Test49-Header. Er lädt die echte Bibliothek in einer temporären Kopie des Pakets. Die zwei Sequenzen teilen einen Präfix und prüfen je einen Zweig im selben Zielbatch. Planmäßig werden Treffer, Teilablehnung, Gleichstand, verworfener Zustand und Fortsetzung geprüft. Dies ändert keine ausgelieferte Datei.

## 20. Dezember 2026 · Test50 besteht die Paketkontrollen

Der [Wiederholungslauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50688517941) bestätigt die Greedy-Parität, Wiederherstellung und den CPU-Rückfall der Nano-Maske. Die Q8-Prüfung sah die kompakte Attention nach der CPU-Berechnung nur bei freigegebenem Versuch. Ohne Freigabe und bei beiden Sperrschaltern blieb die bisherige Attention aktiv. Für den anschließenden Vergleich sind die unveränderten Archive von Test45, Test48 und Test49 über die unabhängigen Prüfsummen gebunden. Die neue Messung vergleicht synthetische Muse-Zielausgabe sowie Nano-Zielausgabe und MTP bei F16 und Q8_0.

## 20. Dezember 2026 · Checkpoint bestätigt, Diagnoseleser korrigiert

Die [erste Paketprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50688358479) bestätigte den Checkpoint bei 2.048 Tokens. Bei bearbeiteter Fortsetzung wurden 2.048 statt 1.920 Tokens wiederverwendet. Greedy-Ergebnis und Kaltstart stimmten überein. Die Nano-Positionsmaske fiel auf CPU korrekt auf die dichte Maske zurück. Der anschließende Q8-Test scheiterte beim Einlesen des ausführlichen Serverlogs an einem ungültigen UTF-8-Byte. Der Test liest den Bytestrom nun wie die übrigen Servertests mit Ersetzung ungültiger Zeichen und verlangt weiterhin alle ASCII-Diagnosemarker sowie unveränderte Tokens.

## 20. Dezember 2026 · Test50 als separate Prüfserie

Die vollständigen [Test48](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50686735265)- und [Test49](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50687365708)-Windows-Bauten und die unabhängigen Archivprüfungen sind bestanden. Die neue [Paketprüfung](../.github/workflows/test50.yml) verwendet das unveränderte Test49-Archiv mit festgeschriebenen Prüfsummen. Sie vergleicht eine bearbeitete Fortsetzung und die kalte Berechnung am 2.048er-Checkpoint sowie die Q8-Diagnose auf CPU. Der [separate Projektionsversuch](TEST50.md) hat die CPU-Kontrolle bestanden. Der heterogene Lauf ist mangels registrierter Geräte blockiert.

## 20. Dezember 2026 · Q8-Diagnose nachgeschärft

Der [erste Test49-CPU-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50687365728) scheiterte am erwarteten Q8-Graphmarker. Der Prüfprozess lief mit Logstufe 3. `common_log_get_verbosity` ordnet die GGML-Infoausgabe der Stufe 4 zu. Der Wiederholungstest verwendet wie der bisherige Nano-Test Stufe 5 und prüft zusätzlich nach erfolgreicher Berechnung die kompakte Attention auf der CPU. Die Auswahl der Tokens und die geforderte Gleichheit bleiben unverändert. Alle übrigen Schritte einschließlich der beiden Muse-Tiefenregler, der Pausenbeobachtung und der Trefferklassenprüfung waren erfolgreich. Keine Engine-Änderung.

## 20. Dezember 2026 · Test49 als eigene Quellstufe

Test48 hat die [Windows-CPU-Kontrollen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50686735304) einschließlich der sechs Schalterfälle, des Shadow-Modus, expliziter Sampling-Seeds, des Nano-MTP-Vergleichs und der verzweigten Referenzprüfung bestanden. Die CPU-Protokolle zeigen echte Suchaufrufe und Ergebnisse für alle vier TLAR-Varianten. Die beiden Flash-Köpfe wurden ohne Zielmodell geladen.

Test49 ergänzt die auswählbare Trefferklassensteuerung, die optionale Nano-Positionsmaske und einen separaten Q8_0-Prefill. Die integrierte Syntaxprüfung der geänderten Graph-, Kontext-, Modell- und Serversteuerungsquellen und die CPU-Prüfung des F16-Maskenoperators sind bestanden. Die 104 Einträge des Test49-Inventars stimmen nach erneutem Aufbau überein. Die Windows-Läufe für diese Stufe stehen an. Keine Aktivierung der Versuche als Standard und keine Prüfung auf dem Echtsystem.

## 20. Dezember 2026 · Test46 bis Test48 integriert

Die Stufen enthalten die Schalterkorrektur, getrennt prüfbare Regler, erweiterte Kopiergrenzen im Einzelbetrieb und zwei optionale Prefill-Versuche. Der Nachbau über Test45 stimmt mit 101, 102 und 104 Inventareinträgen überein. C++17-Syntaxprüfung der integrierten Serversteuerung, Spekulation und Nano-Modellquelle bestanden. Windows-Bau und synthetische Serverläufe stehen zur Prüfung an. Echtsystem und Studio bleiben zurückgestellt.

## Archiv · Test45

**[Geprüftes Windows-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50683026769/artifacts/17389108693)** · [Bedienung](TEST45.md) · [Prüfsummen](PORTABLE.md) · [Roadmap](ROADMAP.md) · [Entwicklung](START_HERE.md)

## 20. Dezember 2026 · Vorrang für den Erhalt bisheriger Erweiterungen

Die [Roadmap](ROADMAP.md) beginnt mit den [offenen Korrekturen und Vergleichstests](REGRESSION45.md). Der Quellabgleich mit allen 100 Einträgen des Test45-Inventars war erfolgreich. Eine isolierte C++17-Prüfung mit sechs Konfigurationen zeigt eine Abweichung vom Test43-Verhalten. Bei aktiver Einzelsteuerung führt `Q4R_COPY43=0` zur Abschaltung des Wörterbuchs. Die gekoppelte Suche muss wiederhergestellt werden.

Weitere Prüfaufträge betreffen Modellpausen, MTP-Anpassung, Muse-Tiefenwahl, Nano-Fortsetzungen, lange Kopien, TLAR und die Vorrangregeln für Schalter. Für die neueren Flash-Pfade bleibt die Schutzgrenze bis zur gesonderten Abnahme bestehen. Die Auswirkungen auf die Geschwindigkeit sind ungemessen. Dieser Stand ändert ausschließlich die Dokumentation. Engine, Paket, Prüfsummen und bisherige Testergebnisse bleiben unverändert.

## 20. Dezember 2026 · Test45-Paket und Abschlussprüfung

- **PASS** für den [Windows-HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50683026769) bei `9de1ae4bbdbe1aaf3dbe87601fbc737f3489ff44`, Start und Hilfe, 50 Profile, Muse-Zulassung, synthetische Nano-Rücknahme und tatsächliche CPU-Batchgrößen. Von 7.359 frischen Nano-Tokens gingen bei angeforderten 8.192 alle 7.359 gemeinsam ein.
- **PASS** für die [erneute CPU-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50683026688) mit zwei geladenen echten Flash-Draftern ohne Ziel, separaten synthetischen Muse- und Nano-Kontrollen und beobachteter Quellenwahl. Der ursprüngliche [Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50682271880) gehört zur Vorversion `985395f`. Nur der jüngere Stand ist oben verlinkt.
- **PASS** für den erneuten Download, Nutzdaten, Elternvergleich und [Quellinventar](../verification/analysis45/package.json). Der Negativtest wies das erste Test45-Paket bei Vergleich mit dem neuen Quellstand ab. Die [Host-Prüfungen](../verification/analysis45/README.md) decken die Dual-Auswahl, Wörterbuchgrenzen, Wiederherstellungen und elf Kopierdistanzen ab.
- **NOT_RUN** für Studio und echte Zielinferenz auf gfx1151. Keine Geschwindigkeits-, Speicher- oder GPU-Stabilitätsfreigabe. Die [Test44-HIP-Optionen](TEST44.md) bleiben einzeln schaltbar. Kein Release-Tag und keine externe PR.

## 20. Dezember 2026 · Automatik und Rücknahme

Die [erste CPU-Integration](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50682271927) bestand den Greedy-Vergleich mit dem isolierten Muse-Paar im Beobachtungs- und Aktivmodus. Die [GGUF-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50682497600) bestätigt beide SHA-256, fünf Schichtpositionen, SWA-Fenster und identische Tokenlisten. Neu hinzugekommen sind die offizielle Inco-Datei im Dual-Modus, die automatische Auswahl bei passenden Textanfragen, acht interne Zeilen für den Flash-Diffusionsblock, die Sicherung des SWA-Zustands und separate Lade- und Nano-Laufzeitprüfungen. Windows-Nachprüfung läuft.

## 20. Dezember 2026 · GGUF-Prüfung

[Metadatenprüfung](../verification/test45/sidecars.py) für beide gleichnamigen Flash-Next-GGUFs. Prüfsumme vor dem Parsen, keine Modellgewichte in Git oder Artefakten. Die Windows-Läufe der ersten Integration sind gestartet.

Aktiver Zweig [test45-realtime-flash-muse-nano](https://github.com/Griggelor/Qwen4-Rulith/tree/test45-realtime-flash-muse-nano). [Test45, Prüfstand und Bedienung](TEST45.md). Der [native Test44-Build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50675455757) ist erfolgreich. Die folgenden älteren Einträge dokumentieren den Verlauf.

---

# Test44 · Rulith 0.10.0, Muse and Nano

## 20 December 2026 · Nano zero-output correction

[Windows CPU run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50674817017) reproduced an unallocated graph input during Nano MTP catch-up. The zero-output KV-only return must precede registration of output row IDs. This is separate from the historical 8,192 GPU failure. Default, GEMM and unfused Nano HC controls without MTP passed, as did Muse production and isolated DFlash checks. The large batch fixture needed a matching synthetic context length to avoid a legitimate HTTP 400. [Test44 controls](TEST44.md) describe the target-device work that remains.

## 20 December 2026 · Retest with explicit crop control

The [first Windows CPU run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50674231835) compiled the separate CPU-only server. Its isolated positive DFlash-2, mixed acceptance and split prefill tests passed. Two production checks stopped in Python's CP1252 output handling. Use UTF-8 throughout. Rulith 0.10.0 unconditionally crops the final Muse attention output. Restore the Test43 explicit off control, the early-crop eligibility checks and the diagnostic marker. Add submitted-row tests at 2,048, 4,096 and 8,192 on synthetic inputs.

## 20 December 2026 · Diagnostics and safety checks

[Native integration](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50673649642) passed the full 96-path source check on Windows. The compact Muse mask now also requires all transformer layers on one accelerator. New diagnostics distinguish a dispatched mask from its graph description and a completed HIP step from a launch attempt. Use per-step fences only for fault localization. Host fixtures passed 17,920 comparisons, rollback bounds and grammar overrides. Radeon and Studio tests remain open.

## 20 December 2026 · Integration candidate

- **PASS** · The [reference job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50672603591) reproduced the Test43 inputs. The local integration resolved the overlapping files, verified 96 paths and preserved the adaptive and dictionary code. Explicit large batches are no longer subject to the automatic Test43 limit.
- **Validation** · Local CPU syntax, compact mask operation, sparse models and expert routing checks passed. [Test43](TEST43.md) remains the previous portable reference. Windows build and qualification of Test44 are pending.
- **NOT_RUN** · Real models, GPU dispatch, Studio parity and performance. New wide Muse, mask and Nano sparse paths are opt-in. No external contribution submitted.

## 20 December 2026 · Planning snapshot before integration

[Roadmap](ROADMAP.md) · [Flash agent workload](TEST44_FLASH.md) · [Nano sparse attention](TEST44_SPARSE.md) · [Developer checks](../verification/analysis44/README.md) · [Rulith contributions](../contrib/rulith/README.md)

- **Current package** · [Test43](TEST43.md) is pinned to 0.9.0. Windows export and independent package audit PASS. Matched Studio and Radeon qualification for Test43 remains open.
- **Observed** · 129 completed Flash answers, 74,045 timed tokens at 41.91 tok/s. The dictionary contributed 9,571 accepted tokens. Copy cap three throughout, no verified Test43 wide copy. The log does not identify an exact package.
- **Local PASS** · The source-bound sparse selection check covered 182 synthetic shapes. The two existing sampler and MTP history proposals applied separately to the 0.10.0 target files and passed their extracted guard tests.
- **Next** · Build unmodified 0.10.0 as a reference. Carry forward adaptive drafting and text proposals. Measure Muse BLAS and memory, Nano residual stability and sparse attention separately. Review results against the established Flash QSA and history paths.
- **NOT_RUN** · Combined Test44 integration, native build, device dispatch, model parity, performance and packaging. No new contributions submitted.

## 20 December 2026 · Research after Test43

[Results and integration plan](TEST44_ANALYSE.md) · [Reproducible checks](../verification/analysis44/README.md). The Test43 cap is a workaround. Muse completed 8,192 in Test40. Two graph input copies of dense masks account for an estimated 4,192 MiB of the 4,784.42 MiB Muse host compute reservation at 4,096. SSD paging remains unverified. Rulith 0.10.0 adds a wide Muse BLAS path and replaces Nano's extremely wide residual products. The exact failing GPU operation is still unknown.

PASS for archive comparison, source inventory, 611 synthetic visibility cases, two synthetic Nano layout comparisons and 42 existing analysis tests. Of 29 overlapping upstream files, 13 have text conflicts and one is an independent addition on both sides. A combined Windows build, HIP execution, real model parity and speed tests are NOT_RUN. The shipped Test43 engine and build pins are unchanged.

## 20 December 2026 · Test43 portable verified

[Complete ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50655402941/artifacts/17378391117) · [Job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50655402941) · [Build](https://github.com/Griggelor/Qwen4-Rulith/commit/c3216560bf3a21323cda680be94fe744de83b0b8) · [Digests, controls and comparison plan](TEST43.md) · [Analysis](../verification/analysis43/README.md). Windows build, isolated synthetic split-prefill comparison in both gather orders, process counter checks and launcher tests PASS. Downloaded both ZIP layers and independently checked 332 entries, 91 staged source records, 23 x64 images and 4276 local symbol imports. Verified unchanged GGML HIP libraries, packs and inherited notices. No ds41 or synthetic server in the package.

All 42 local analysis tests passed. Rechecking the historical sessions reproduced 37 complete replies in eight comparable sessions. No private inputs are stored here. Studio and hardware qualification NOT_RUN. Prioritize Muse and Nano memory and prefill on the Radeon, then exact Flash Next copies at model cap three. Confirm throughput and real-model parity before promotion.

## 20 December 2026 · Windows copy harness

[First job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50655164856) staged all seven deltas. Host test compilation failed on the Windows CRT deprecation annotation for getenv in the extracted code. The Windows-only fixture now requests the ISO API without that annotation and keeps warnings as errors. Production sources unchanged. The local staged suite and 17,920 comparisons passed again. No ZIP from the first attempt.

## 20 December 2026 · Test43 implementation

[Changes and test plan](TEST43.md) · [Windows job definition](../.github/workflows/test43.yml). Native Windows build pending. Staged over the exact 88-file Windows Test42 source inventory. Causal batch and cache budgets, process counters, Muse prefill timing and gather, temporary model pauses and copy limits of 7 / 7 / 5 for Muse / Flash Next / Nano. Host composition, boundary checks and 17,920 sampler comparisons PASS. The verified Test42 package supplies unchanged GGML DLLs, launcher, packs and licenses. Real-model parity, throughput, memory usage and the Nano large-input workaround on gfx1151 NOT_RUN.

## 20 December 2026 · First Test42 device measurements

[15 Studio logs on Radeon 8060S](TEST42_RESULTS.md) · [Interval diagnostics](../verification/analysis42/progress42.py). Four complete Test42 sessions, 12 balanced responses, copy accounting PASS. Muse averaged 23.68 tok/s at 96.08 ms per round. The configured 4 and 3 runs both had live cap 3. The 38.64 tok/s response included 230 accepted dictionary proposals out of 240 accepted drafts. All reported Test42 copy caps were 3. For Muse retest both batches at 2,048 to use the paired prefill path and reduce host buffers. Nano Test40 at 8,192 FAIL in three sessions with the same HIP error, two without MTP. Keep Nano at 2,048. Flash Next Q8_0 and F16 had similar short prefills. Keep Q8_0 for 2.81 GiB less KV payload. Disk attribution during prefill, Test42 Nano at 8,192, wider copies, numerical parity and controlled comparisons remain open. Engine and packages unchanged.

## 20 December 2026 · Windows candidate at export

[Complete Test42 Studio package](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50641818983/artifacts/17373624723) · [Guide and digests](TEST42.md) · [Final Windows run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50641818983) · [Offline verification](../verification/analysis42/README.md). Build `ac42b28617cc1ddce620f0a044c2c3b700a551ab`. Windows x64 HIP, 50 launcher cases, dependency closure, HTTP fixtures including control and independent downloaded ZIP audit PASS. Both kernel packs and license notices preserved. One HIP engine. 330 archive entries, 23 x64 PE files and 4,275 local imports. All 88 staged source records match the independent Windows-style stage. The first Unix comparison differed only in 110 line endings in draft42.h. The two inventories and controller results matched after reproducing the Windows checkout. No installed engine, model or sampling settings changed. Real Muse, Nano and Flash Next GPU parity, Studio and throughput were NOT_RUN at export. See the [Test40 measurements](TEST40_RESULTS.md) for the preceding device reference.

## 20 December 2026 · Source and host verification

[Studio and experiment guide](TEST42.md) · [Quantization decision](TEST42_QUANT.md) · [Reproduction](../verification/analysis42/README.md). Local UBSan fixtures PASS across Muse, Flash and Nano. The sampler fixtures cover every width 1–7 and first mismatch, including target RNG advancement on the MTP path and rollback decision boundaries. 29 log analysis tests and six historical Test40 sessions PASS. New diagnostic checks exclude timing, host launch reports are sparse. [Windows validation](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50641818983) completed in the subsequent package check. GPU, real-model parity and Studio NOT_RUN.

## 20 December 2026 · Draft controller qualification

The first controller switched to depth one too often on simulated acceptance drops. [Paired transition tests](TEST42_DRAFT.md) motivated separate cost and yield smoothing, a decay of exploratory bonuses and a shorter local probe after substantial losses. The revised controller uses depth three in 33.26% of late rounds versus 42.59% with Test41 under a synthetic 30% scenario, with essentially equal modeled throughput. No GPU speed claim. Host checks PASS. The earlier workflow at 3cac36c predates this controller revision. Its HIP source is unchanged in the new candidate.

## 20 December 2026 · Muse correction reuse

Optional VERIFY mode 3 forms the two exact eight-value Q8 sums for each lane during activation packing. Both Q4_K products reuse them across all rows. Kept mode 1 as the profile default. The CPU fixture passed 29,120 signed sums, 116,480 dot argument comparisons, 315 launch cases and the simulated per-lane accumulations. Mode 3 introduces no model conversion. Windows and GPU qualification pending. The initial workflow at 68ca4d4 predates this mode.

## 20 December 2026 · Test42 implementation

[Changes, controls and evidence](TEST42.md). Derived from Test41 at ddc44ab962ce7ec043c3e90be7af1a2e6fc7821e. Local stage and CPU/UBSan tests PASS for proposal boundaries, MTP/DFlash-2 handoff, depth selection, HIP control logic and simulated panel indexing. Native Windows and archive verification pending. GPU parity, timing and Studio NOT_RUN. New dual-product and full-panel kernels remain opt-in.

## 20 December 2026 · Test41 Windows candidate

[Complete studio package](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50633160230/artifacts/17370666349) · [Checksums, setup and controls](TEST41.md) · [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50633160230) · [Independent download audit](../verification/analysis41/portable.py). Pinned build `093efc196d55d38b3aee491c78c05cc14fd66b0f`. Windows HIP compilation, 50 launcher cases, local dependencies, synthetic CPU regressions and independent archive verification PASS. 329 entries including the manifest. 84 staged source records match the independent rebuild. Only tools/server/server-context.cpp and tools/server/flash41.h differ from the 83-file Test40 input. Both kernel packs and existing notices are unchanged. No separate ds41 engine or routing. The regenerated Test40 source report only changes its project commit metadata. Test41 GPU, Studio and multimodal model checks NOT_RUN.

## 20 December 2026 · Analysis and host verification

[Thirty Test40 requests](TEST40_RESULTS.md) on the 8060S gave cold prompt rates of 404.05 tok/s for Muse and 332.62 tok/s for Nano across two processes each. No matched on/off comparison. The [architecture analysis](TEST41_ARCHITEKTUR.md) separates synchronization from GPU costs. [Implementation choices and experiments](TEST41_VERFAHREN.md) cover projection layout, GDP, expert routing, scale coding and longer text verification. CPU experiments PASS for integer subproducts, round-trip exponent coding and synthetic route coverage. Their device speed and real weight distributions are unknown.

Rebuilt the candidate independently from the 83-file input and matched all 84 staged source records. The additional [host fixture](../verification/analysis41/integration41.py) ran the actual admission, choice and handoff expressions with simulated dependencies in eleven configurations. GNU C++ bounds assertions and undefined behaviour sanitizer PASS. Log analysis tests PASS for 19 cases across Test39–41. All six earlier sessions parse as legacy data and are rejected as Test41 Flash runs. No private inputs included.

## 20 December 2026 · Flash implementation

[Candidate and test protocol](TEST41.md). Reproduced all 83 Test40 source entries from the packaged inventory. Single-slot sampled Flash Auto-MTP requests can use a second exact candidate, lexicon, phrase search and independent TLAR observation. Image positions remain explicit boundaries. Local host checks passed with the staged production lookup and both chat predictors, including a 136K synthetic history. Subsequent Windows checks are recorded above.

# Test40 · Muse first, Nano second

[Development branch](https://github.com/Griggelor/Qwen4-Rulith/tree/test40-muse-nano-hip) · 20 December 2026. [Test40](TEST40.md) stages the new candidate over [verified Test39 inputs](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50620448238). All 74 source records match the distributed Test39. [Test40 Windows ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676/artifacts/17365173963) · [Studio guide](TEST40_STUDIO.md) · [Checksums](TEST40.md). Windows build, synthetic CPU HTTP checks and independent archive audit PASS. Initial device evidence now available in [Test40 results](TEST40_RESULTS.md). Matched comparisons still open.

## 20 December 2026 · Verified full Test40 portable

Use [run 50622332676](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676) and artifact 17365173963 from `46d483c7145bb14ca8613cf7b1de06c3a350d1e3`. The [earlier integration run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50621374680) is superseded even if its completion time is later. The complete candidate includes the optional Muse down path, shared Nano routes and the sorted intermediate. Checked both archive layers, all 83 source files, 328 ZIP entries, 23 x64 binaries, the old and new launcher signatures, unchanged notices and kernel packs, and the absence of the 273 ds41 files. The [archive report](TEST40_PORTABLE.md) distinguishes binary checks from real-device evidence. Next measure Muse G2/G0, then Nano N3/N0, with matched inputs and separate cold, cached and generation times. Keep all other model work paused.

## 20 December 2026 · Independent CPU checks

Compared the staged Muse fused input with the separate input in a CPU simulation of the DS4 quantizer. All 44,928 bytes matched for two rows. Simulated the new Nano GDP kernel source using 32 lanes, six selected columns and 96 updates. Outputs and state matched the independent square path, including nonempty upper columns. See [the controls and limits](TEST40.md). The [extended Windows build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676) remains separate from GPU qualification.

## 20 December 2026 · Extended Muse and Nano candidate

Include the optional direct SwiGLU-to-Q8_1 input path, reuse of expert bounds within one closed graph segment and an optional sorted intermediate layout. Add native on/off controls, dispatch checks and a privacy-preserving [single-process log reader](../verification/analysis40/evidence40.py). The [initial build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50621374680) predates these options. Use the complete candidate for hardware tests.

## 20 December 2026 · Test40 integration

Compose guarded Muse Q4_K activation reuse and tile selection, Nano expert dispatch and GDP, exact text prefix comparison and request-local TLAR shadow evaluation. Rebuild HIP and the server. Replace the dual router with the pinned HIP launcher. Exclude ds41 from the new archive.

# Test39 · Muse Glimmer 1.5 and Nano

20 December 2026 · [Start here](START_HERE.md) · [Test34](TEST34.md) · [Test33 evidence](https://github.com/Griggelor/Qwen4-Rulith/blob/423bfa644a71e11652aa4a755cb398dfd55cb162/docs/STATUS.md)

**Test39 reference** · [test39-muse-nano-hip](https://github.com/Griggelor/Qwen4-Rulith/tree/test39-muse-nano-hip). [Test39 implementation and qualification](TEST39.md). [Experimental ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50563890630/artifacts/17339714578) · [Studio guide](TEST39_STUDIO.md) · [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50563890630) · [Prefill analysis](TEST39_PREFILL.md). Windows build, synthetic CPU tests and downloaded archive PASS. NOT_RUN on the 8060S with real weights. Keep Test38 for comparison and stock for rollback.

**New research** · [TLAR, Annul and Crucible](TEST39_TLAR_ANNUL.md). Offline CPU checks PASS. Nano projection and routing controls, rectangular GDP reference, Muse compute budget and dictionary ablation. No change to the package or its qualification.

**Test38 reference** · [test38-muse-nano-hip](https://github.com/Griggelor/Qwen4-Rulith/tree/test38-muse-nano-hip). [Test38 implementation](TEST38.md). [Experimental ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50553874275/artifacts/17336557282) · [Studio guide](TEST38_STUDIO.md) · [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50553874275). PASS Windows export, synthetic CPU tests and independent package audit. PASS for [first Studio runs on the Radeon 8060S](TEST38_RESULTS.md). Separate raw observations and load estimates. Matched performance and parity tests remain open. Keep Test37 for A/B and stock for rollback.

**Test37 reference** · [test37-muse-nano-hip](https://github.com/Griggelor/Qwen4-Rulith/tree/test37-muse-nano-hip). [Experimental Test37 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50528975269/artifacts/17326865356) · [Studio guide](TEST37_STUDIO.md) · [Windows build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50528975269) · [Evidence and hashes](TEST37.md). Package, synthetic HTTP and offline tests PASS. [First 8060S Studio results](TEST37_RESULTS.md) PASS for Muse INT4, DFlash-2, Nano MXFP4 and Auto-MTP. A distinct N4 run, matched performance pairs and output parity remain open.

**Test36 reference** · [test36-nano-muse-hip](https://github.com/Griggelor/Qwen4-Rulith/tree/test36-nano-muse-hip). [Experimental Test36 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50518349891/artifacts/17321593680) · [Studio guide](TEST36_STUDIO.md) · [Windows build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50518349891) · [Checks and hashes](TEST36.md). Windows build, [mixed DFlash-2 acceptance](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50519612248), synthetic CPU checks and downloaded archive PASS. Original Muse INT4 and DFlash-2, Nano MXFP4 and 8060S speed NOT_RUN. [Test35](TEST35_RESULTS.md) remains the Nano fallback. Use the working stock engine for Muse until G0 passes.

**Post-build audit** · [Analysis, comparison method and open risks](TEST35_ARCHITECTURE_AUDIT.md). After G0 passes, verify actual Muse drafting even when text generation succeeds. The [offline screening tool](../verification/test35/opportunity.py) needs no installation on the Studio system.

**Test34 reference** · Revised experimental [Test34 Studio ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408655012/artifacts/17277195672) and [setup guide](TEST34_STUDIO.md). [Windows export](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408655012) and [paired CPU checks](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50410181765) PASS. [First Nano Studio runs](TEST34_RESULTS.md) on the 8060S PASS for text generation at 25–27K with physical batch 512. Adaptive 1–2 observed. [Latest analysis](TEST34_AUTO_ANALYSIS.md) covers Nano at 2,048 / 2,048 and 28 Flash-Next Auto requests with and without images. Wide admission was BLOCKED in Test34. Controlled qualification and the previous 8,192 failure case remain open. See [Test33 Studio observations](TEST33_RESULTS.md). Stock remains available for rollback after the historical Test33 prefill failures. Discard the first Test34 artifact (17266755037) due to Q8_0 divergence.

## 18 December · Initial Nano changes

Add a cache-only graph for the single NextN layer, strip the prompt index and attention work by query, and gather selected cache rows with their original per-query mask. Add opt-in fused gather, skip unused draft hidden-row reads, preserve the replay guard on sampler clones, and measure complete rounds for explicit caps four and five. Add Nano graph submission counters and optional synchronized graph timing. Host graph syntax, strict patch application, strip sizing, cap, rollback arithmetic and controller tests PASS.

## 19 December · Windows export

The [first Windows run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50383941919) at `f10a90764e6a5aeb0d6447ac66a2074ed4d61df1` verified all 588 payloads and the launcher. Packaged CPU greedy continuations agreed for plain generation, MTP1 checkpoint and MTP1/3 rollback. [Paired checks](../verification/test34/verify.py) pin both ZIP hashes and exercise larger prompts, cache reuse, MTP4/5 and compact attention. The local staged [controller replay](../verification/test34/replay.cpp) passed all winners, task and context resets, contaminated rounds and seed guards.

[First paired CPU run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408351470) FAIL. Plain and MTP5 F16 continuations matched. The Q8_0 compact + segmented plain run diverged. Hold the candidate and isolate the two paths before selecting a default.

[Isolated runs](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408483761) reproduced the difference with compact Q8_0 both with and without strips. Strips alone matched at depths 0 and 5. Restrict both compact variants to F16 caches. Keep native attention over Q8_0 caches, without changing user-selected cache or weight types. Rebuild and recheck all comparisons including depth 3. Pin the paired workflow to the revised archive only.

[Revised Windows export](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408655012) PASS at `477d4f659cdf8a78ffda91920e585366d79d5a02`. All 588 payload hashes checked. The CPU workflow reopens the exact archive and verifies both ZIP digests.

[Revised archive verification](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50409961287) FAIL at the test's global Q8_0 assertion. Q8_0 plain matched. The rejected depth-three sample was a draft graph. The draft has a separate default F16 cache (common_params_speculative_draft and common_base_params_to_speculative). Verify each context independently. Add explicit Q8_0 for both caches at depths 3 and 5, retaining the mixed default cases, full token comparisons and the same artifact hashes.

## 19 December · Revised archive verified

[Paired CPU workflow](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50410181765) PASS on artifact 17277195672 after checking both [pinned digests](../verification/test34/artifact.json). Two generated models, 19 server launches, 38 HTTP completions. Each launch used prompts of 141 and 144 tokens with a shared prefix and 24 greedy output tokens per request. All comparisons matched their respective plain reference token IDs. Without Flash Attention the optimized runs covered depths 0, 1, 3, 4 and 5. With Flash Attention both F16 and Q8_0 caches passed at 0, 3 and 5. Depths 3 and 5 passed with Q8_0 target and F16 draft and with both caches set to Q8_0. The graph checks required compact F16 and native Q8_0 attention independently for each context. A second fixture exercised mixed acceptance at 5. No direct HIP gather was tested.

Staged controller replay with synthetic costs PASS. The [offline summary](../verification/test34/summarize.py) and [two local tests](../verification/test34/test_summary.py) cover numeric request timing, incomplete records, cache-only graphs and depth decisions. Run `python -m unittest discover -s verification/test34` locally for the parser. Keep raw Studio logs outside Git.

Next, compare Test33 and Test34 on the 8060S following the [Studio procedure](TEST34_STUDIO.md). Verify real device dispatch and quality before making speed claims or promoting the [next experiments](TEST35_CANDIDATES.md).

## 19 December · Test33 device evidence received after Test34 packaging

[Six Studio logs](TEST33_RESULTS.md) on the 8060S. Test33 Nano load PASS, cold prefill FAIL twice at 24,213 tokens with and without MTP. No Nano decode measurement. Auto-MTP blocked by projector. Qwen4 Q8_0 and Flash-Next EXL3 completed 3 and 21 requests respectively. Test34 GPU status remains open. Prioritize a plain text prefill check before tuning MTP. The [Studio guide](TEST34_STUDIO.md) includes a batch isolation procedure.

## 19 December · Test34 device evidence, first five processes

[Results and diagnostics](TEST34_RESULTS.md) from Nano MXFP4_MOE. One load interrupted. Four sessions completed five replies with no projector, batch 2,048 and physical batch 512. Plain decode 27.72 tok/s and cold prefill 264.81 tok/s. Maximum 2 selected depths 2 and 1, yielding 26.51 tok/s. Maxima 4 and 5 both showed mtp_only=0, pure=1 and capacity 3, with no wide decisions. Effective depth three averaged 20.52 tok/s for the maximum-5 reply. Next measure physical batch scaling and separate configuration admission from runtime caps. No code or package change.

## 19 December · Flash-Next text run and two more Nano sessions

[Device observations](TEST34_RESULTS.md) cover nine Flash-Next replies at 145–152K averaging 38.87 tok/s. Maximum 4 gave capacity 3, Auto28 ineligible. Prior Test33 adaptive choices with the projector loaded were confirmed on text and image-bearing requests. Added a [media-aware comparison](TEST35_CANDIDATES.md) for Test35. Nano plain cold prefill at 2,048 / 1,024 reached 283.63 tok/s. A separate 1,024 / 512 run reused a checkpoint. No engine or package changes.

## 19 December · Physical batch 2,048 and adaptive Flash-Next

[Three further Studio logs](TEST34_AUTO_ANALYSIS.md), 29 completed replies. Nano plain 292.51 cold prefill and 27.64 decode tok/s. Flash-Next Auto 1–3 reached 39.45 tok/s without the projector and 36.53 with image history. All 28 Flash-Next requests allowed adaptation and reset timing. Lookup32 accepted 507 of 738 proposals. The recorded conversation ID was empty throughout. No evidence that simply reusing the index or disabling MTP on images improves throughput.

[Earlier implementation plan](https://github.com/Griggelor/Qwen4-Rulith/blob/6afa19a75dd94277122df3cdc10af7eb31386973/docs/TEST35_PLAN.md) prioritized Nano profiling, reliable Auto admission, bounded learning across compatible turns and an isolated continuation dictionary. Prioritize automatic operation wherever safe and requested. No engine, package or sampling changes. Test35 NOT_RUN.

## 19 December · Focus moved to Nano and Muse Glimmer 1.5

[Research review](HIP_ENGINE_REVIEW.md) completed against the pinned Rulith sources and published Gufo, Gufo-win, model extensions, Crucible, Maya and llama.cpp evidence. The inspected Nano and Muse extension manifests target Linux. Upstream Gufo has a native Windows build. The pinned Rulith tree includes a Muse text graph and DFlash selector. Compatibility of the 1.5 target, assistant, template and installed Studio invocation is unverified.

Studio Vulkan orientation supplied for Muse with DFlash-2 is about 380 prompt and 30 generated tok/s. No matched Muse log or HIP run in this review. Keep GGUF and packed safetensors measurements separate. Prioritize matched cold prompt measurements, GPU phase timing, Nano Auto admission and a full Muse block followed by measured prefix verification. Chat persistence and additional model work are deferred.

[Updated plan](TEST35_PLAN.md) replaces the earlier order. Source inspection and documentation only. Test35 implementation, CPU tests, Windows export, device dispatch and quality/performance qualification NOT_RUN. No package, model, engine, sampler or source lock change.

## 19 December · Test35 initial implementation

Staged the Test35 candidate over the revised Test34 recipe. Added bounded graph diagnostics and an opt-in segmented host probe, final-block row selection for Nano and Muse, guarded batching of Muse DFlash-2 layer reads and the short Auto-MTP admission correction. Flash-Next and Qwen4 keep their existing media paths. No GGML DLL change, new image pipeline, live Muse width control or quantization change.

Local patch application and drift rejection, Auto35 and Muse contract tests, server timer replay, log summary tests and syntax checks for the model graphs and context PASS. [Windows workflow](../.github/workflows/test35.yml) pending. Real target and assistant compatibility, GPU dispatch, throughput and Studio qualification NOT_RUN.

## 19 December · Test35 Windows verification

[Build source](https://github.com/Griggelor/Qwen4-Rulith/commit/456b36115764ab6e5eb2b3d5f440772d4a496752) and [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50502375260) PASS. The [archive](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50502375260/artifacts/17315602796) contains the complete portable with 590 verified payloads plus manifest. [Both digests, source scope and delivery checks](TEST35.md) recorded. An independent download check matched both archive digests, all 590 payloads and the nine staged source hashes. Synthetic Nano embedded-head checks and 19 server configurations PASS, including two mixed-acceptance runs. Four target-only Muse configurations agree on two greedy responses each. These are CPU checks with synthetic weights.

Extended local admission and metadata negatives, sanitizer replays and four numeric-summary tests PASS. Replaying the 29 earlier Test34 requests reproduces 292.51 prompt and 27.64 decode tok/s for Nano, with 39.45 and 36.53 decode tok/s in the two distinct Flash-Next sessions. This validates the parser against historical observations. No private logs were added.

No new device timing. The first package combines independently switchable experiments to avoid extra Studio installations. The unchanged Muse device control and isolated comparisons are still required. Test real metadata and target correctness before changing DFlash verification. The existing media path is unchanged. No promotion of a kernel, sampler, image path or wider controller.

## 19 December · Independent Test35 source and workload audit

Reviewed the staged [Test35 build](TEST35.md), pinned backend predicates and current [external comparisons](TEST35_ARCHITECTURE_AUDIT.md). No runtime change or new artifact. The historical Nano run at 2,048 / 2,048 has 12 full zero-output prompt batches plus 698 final rows and records a WY launch with 6,144 steps. The MXFP4 compact-dispatch exclusion, convolution matcher shape and Muse host feature path are source findings. Counts of potential early exits and logical bytes are conditional estimates. Device importance remains NOT_RUN.

Added [screening calculations](../verification/test35/opportunity.py) and [host checks](../verification/test35/test_opportunity.py). Ten combined Python tests PASS, including the previous four summary tests. The historical single cold request parses correctly. A local C++ check of the Test34 strip and compact helpers confirmed the forced corner case and normal single-strip behavior through 1M cells. F16 output comparison, explicit invalid Muse pair startup, cache overwrite, real device dispatch and numerical performance comparisons remain open. No raw logs or weights added.

## 19 December · Test35 on the Radeon 8060S and Test36 priorities

[Four process logs](TEST35_RESULTS.md) cover one Muse startup and four completed Nano responses. Muse G0 FAIL at vocabulary initialization. The original INT4 Q4_K file declares GPT-2 BPE with `inkling2`, missing in the staged loader. The synthetic CPU fixture uses a different tokenizer. G2 BLOCKED. Verify the [upstream handling](https://github.com/ggml-org/llama.cpp/blob/f863e4313525bee97d44bd79749cb347f129d511/src/llama-vocab.cpp#L3017) with token IDs, special tokens, chat templates and actual inference before attempting the assistant.

Nano plain text and short Auto-MTP PASS for generation. Timed rates were 28.95 tok/s pooled plain, 35.37 with maximum 3 and 31.45 with maximum 4. Both used an effective limit of three. Lookup accounts for 173 of 420 accepted proposals at maximum 3. At maximum 4 lookup and related optimizations were off, and physical batch changed from 2,048 to 512. The 52.86 and 53.05 ms mean cycles yielded 1.870 and 1.668 timed tokens. These observations do not establish a paired speedup.

[Next steps](TEST36_PLAN.md) separate the tokenizer repair, Nano bounds and safety, lookup, profiling and controlled comparisons. Quantized parity, actual four-wide verification, fixed-workload comparisons and long-context qualification remain NOT_RUN. Documentation only. No raw logs, engine edits, new build or change of artifact pins.

## 19 December · Test36 source candidate

Branch from [Test35 findings](https://github.com/Griggelor/Qwen4-Rulith/commit/6b3e8959a41f0ab27bd87e2f57ef60a64b7ab3ca). Added the inkling2 loader, explicit Muse DFlash-2 startup checks, bounded Nano optimizations and request evidence. Local strict staging, byte comparison for the nine affected files, second application rejection, Test34/35 replay and four Test36 C++ checks PASS. The Windows job independently verifies the full source inventory, pins and archive. Device parity and speed NOT_RUN.

### 2026-12-19 · Test36 · contiguous Muse features and verification

[First Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50516186533) compiled the server, then stopped at the combined selector/CLI byte check before HTTP qualification. The new check uses an emitted diagnostic and exercises both CLI spellings through the actual server. Added a guarded no-copy input view and paired reference tests, Nano graph shape diagnostics and optional synchronized phase probes. Extended the inventory with two pinned engine inputs. All 13 changed files matched local staging, including drift refusal. Added the short-controller replay and five sanitized evidence tests. Windows verification pending, device measurements NOT_RUN.

### 2026-12-19 · Test36 · isolated launcher correction

[Second Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50517409328) passed the Windows build, 592-file archive audit, Nano baselines, Muse target, inkling2, templates and wrong-assistant rejection. The synthetic copy lacked the sibling .kpack directory. The launcher reported incomplete_local_bundle before loading the synthetic target. No artifact published. The isolated test now copies the complete tree, checks its own DLL marker and verifies both history paths. The original package and engine source are unchanged. Added a sanitized host test for row lifetimes, dimensions, positions, unsupported layouts and cleanup. Full recheck pending.

### 2026-12-19 · Test36 · Windows archive verified, additional synthetic acceptance coverage

[Windows build 67a3f19d](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50518349891) PASS. Independent download verified the full 592-file payload, source delta, predecessor manifest and absence of the test-only module. Synthetic Muse G2 issued and verified 87 draft tokens over 30 rounds per request, two requests on each of three paths. None were accepted with the random pair. Add a second fixture that shares a two-token output projection, requires both acceptance and rejection and checks the follow-up. No changes to the engine, package or release archive. Extend the offline analyzer with monotonic progress intervals, last observed Muse timings and separate graph samples. Nine tests passed locally.

### 2026-12-19 · Test36 Windows qualification

[Build 67a3f19d](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50518349891) and [artifact 17321593680](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50518349891/artifacts/17321593680) PASS. Independently verified both ZIP layers, all 592 file hashes and 13 source changes. The portable rejects an incompatible synthetic assistant. The isolated test DLL exercises the tiny DFlash-2 pair with and without the two copy optimizations. See [QA and outstanding device tests](TEST36.md) and [Studio runs G0, G2, N0, N3, N4](TEST36_STUDIO.md). No measured Test36 device gain yet.

### 2026-12-19 · Test36 mixed DFlash-2 verification

[Supplemental Windows run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50519612248) PASS with unchanged engine sources. The synthetic pair accepted 12/55 and 16/43 proposals in 19 and 15 verification steps. Greedy continuations agreed with the 32-token target reference on both requests for each of the three feature/history paths. The second request reused 81 prompt tokens. Independently checked request accounting on both fixtures. Nine analyzer tests passed. See the [complete evidence](TEST36.md). This run intentionally exported no new artifact. Use only the [verified Studio ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50518349891/artifacts/17321593680). Original model acceptance and Radeon throughput remain NOT_RUN.

### 2026-12-19 · Test37 candidate

[Parent fa60cfb9](https://github.com/Griggelor/Qwen4-Rulith/commit/fa60cfb984971841a96dbba8e681d93be655b0e2). Added an online predictor and single-edit phrase search for Nano after exact misses. Added a narrow Muse DFlash-2 transfer and optional omission of the anchor projection. Preserved the verifier and the padded public output layout. All eight patched inputs match the Test36 source manifest. Local staging, drift rejection, controller replay, prediction, edit and row layout tests PASS. Windows export, real device and performance NOT_RUN.

### 2026-12-19 · Test37 Muse transfer evidence

[First Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50527574203) compiled and passed the mixed pair. Its two-row startup used the only transfer log entry. The separate check required a four-row transfer and stopped publication. Record the first transfer per context and width, plus anchor guard diagnostics. Keep the four-row assertion. Local strict staging, controller and layout replays and C++ syntax checks passed again.

### 2026-12-19 · Test37 Windows qualification and predictor review

[Build 197ca447](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50528975269) and [artifact 17326865356](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50528975269/artifacts/17326865356) PASS. Independently verified both ZIP layers, all 594 file hashes and eleven source changes. The packaged DLL rejects the incompatible tiny pair. The isolated DLL tests DFlash-2 with compact transport and anchor projection on and off on the mixed-acceptance fixture. The additional offline tests check the source counters, pattern coverage and 60,000 target sampling rounds. See [QA and outstanding device tests](TEST37.md) and [Studio runs G0, G2, N0, N3, N4](TEST37_STUDIO.md). No measured Test37 device gain yet.

### 2026-12-20 · Test37 first Studio results on the 8060S

[Six process records and 20 completed requests](TEST37_RESULTS.md) checked against the timing and accounting counters. Muse 13.35 tok/s plain and 21.23 with DFlash-2. Compact retrieval and reduced projection observed. All 622 rounds offered three proposals despite four configured. Nano 28.50 plain and 30.90 across two max-3 processes. Both reported a duplicated maximum argument. N4 NOT_RUN as a distinct configuration. Exact lookup contributed 52 accepted tokens, lexicon 12 and phrase matching 2. Most measured time was in target decode. Matched comparisons and device parity remain open. Documentation only, no binary or engine changes.

### 2026-12-20 · Test38 implementation and local verification

[Changes](TEST38.md) address the [Test37 device findings](TEST37_RESULTS.md). The original noncausal Muse block stays intact. Only the consumed proposal prefix needs projection. Trace the cap inputs and CLI precedence. Nano gets an anonymous timing prior for strict append-only follow-ups, narrower initial probes and a longer two-way lexicon with a four-position phrase index. Phase timing is opt-in. PASS local staging with input-drift rejection, C++ replays, controller resets, bounded tables, 60,000 sampling rounds and core syntax. Windows, actual GPU dispatch, quantized parity and device rates remain open.

### 2026-12-20 · Test38 first Windows run and follow-up

[First job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50553028191) FAIL after PASS for the native package, CPU HTTP, mixed DFlash-2 continuation and counters. Windows denied removal of a temporary synthetic weight after process exit. The new parser and capped-prefix checks were skipped and no artifact was exported. [Fixture wrapper](../verification/test38/fixture.py) retries only bounded temporary directory deletion on Windows access or sharing errors. A test failure is never retried. Export still requires all checks.

The phrase index now reuses the last three checked IDs. On the [synthetic 25K history](../verification/analysis38/history.py) it reads 16,423 entries instead of 65,572 in the first Test38 implementation, with the same two-token match. Host drift rejection and controller, sampling and analysis checks PASS. The [new analyzer](../verification/analysis38/evidence38.py) also checks the initialized Nano width. Second native build and device validation pending.

### 2026-12-20 · Test38 Windows export and independent checks

[Build a0d9ff79](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50553874275) PASS including the packaged parser, synthetic HTTP, isolated Muse continuations and capped prefix comparisons. The [downloaded artifact](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50553874275/artifacts/17336557282) matches its GitHub digest. Verified 596 payloads, the manifest, dependency checks and all 15 source changes. See [hashes and verification scope](TEST38.md) and [Studio runs](TEST38_STUDIO.md). The analysis and pointer update after export changes no shipped code.

[Offline source comparison](../verification/analysis38/sources.py) on two public text pairs gives 299/376 to 346/443 correct first suggestions. More positions are covered with a lower hit rate per offer. The exact-only and isolated-source cases are documented with startup time and memory cost. No new hardware speed measurement. Original model parity, real GPU dispatch, confirmed N4, chat benefit, long context and controlled throughput remain open.

### 2026-12-20 · Test38 first Studio runs on Radeon 8060S

[Device analysis and method](TEST38_RESULTS.md) cover 46 completed answers in five processes. PASS for execution of the original Muse INT4 pair, prefix projection for five and seven decoder rows, Nano MXFP4 MoE Auto-MTP, N4 admission and verified chat proposals. All completed counters balance. One separate invalid chat request received HTTP 400. Muse raw 20.98 tok/s, 23.51 in normal-duration intervals, 23.85 estimated for the same outputs after modeling excess round time. No synchronized second process log was available. All 6,719 Muse rounds offered three tokens because both the live limit and sampled table were three. Nano raw 31.48 tok/s across N3 and N4, with effective depth at most three. Lexicon 48/57 accepted. Prior timing was not reused on any of six follow-ups. A grammar sampler is sufficient to block the current guard. Paired device comparisons, output parity and true Muse width four remain open. Documentation only.

## 20 December · Test39 implementation

Based on the verified Test38 tree and the first 8060S measurements. Added guarded Muse cap alignment, adaptive sampled verification, the shared request-local chat fallback, Nano timing admission with matched constraints, stronger sparse lexicon decisions, graph reuse diagnostics and optional prefill paths. Local C++ replay PASS including 74 Muse routing and 102 exclusion cases, legacy Nano sampler and controllers. Native build, package, CPU HTTP and hardware measurements pending. No changes to the pinned HIP binary, model files or main engine.

## 20 December · First Windows gate and output input fix

[Run 50562990515](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50562990515) built successfully, with PASS on legacy tests and real HTTP routing on the isolated small DFlash-2 pair. The optional target-only KV graph FAILED at the first 16-row batch with an unbacked buffer assertion. No artifact was uploaded. The graph no longer registers an unused output index input when no output gather exists. The first sampled fixture uses top-k one for repeatable suffix coverage. Two subsequent requests still use unconstrained candidate selection with the default sampler settings. Local graph syntax and patch checks PASS. Repeat the full Windows gate before distribution.

## 20 December · Test39 native and archive checks

[Build 6e96ec43](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50563890630) PASS after omitting the unused output index writer. All eight prefill runs across four pairs passed on the packaged CPU server. The isolated small DFlash-2 pair verified live, shadow, fixed-seed and sampled routing, source balances and greedy parity. Independent archive verification covered all 598 payload entries and eleven staged changes. [Detailed evidence](TEST39.md) separates the unshipped FFN and expert probes from shipped opt-ins. The [Test38 prefill audit](TEST39_PREFILL.md) measures 413.93 and 331.22 new tok/s for Muse and Nano. The 1,000–2,000 target, real-model parity, dispatch, speed, memory and concurrent-load behavior remain open. No user weights or raw logs in this repository.

## 20 December 2026 · External prefill evidence and dictionary controls

[Research and reproduction](TEST39_TLAR_ANNUL.md) on the Test39 sources. The public text probes reproduced the Test38 controls. After 512 word/punctuation units and only where all three existing sources missed, approximate retrieval found 138 correct first units in 654 proposals. Requiring a matching final unit and two agreeing occurrences gave 25 in 70. This is coverage, not model acceptance. The independent single-head, serial FP32 test matched active GDP state and outputs at eleven lengths for both band sizes. Both C++ probes also passed UBSan. Matrix budgets and a synthetic routing model identify different constraints for the two models. Compare compact and rectangular expert scheduling at equal tile width before tuning the width. The original Nano graph link now points to the pinned project source. No changes to the engine, package or CI. Windows and GPU measurements for these ideas NOT_RUN.
