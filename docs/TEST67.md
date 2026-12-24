# Test67 · Nano, Strix Halo und separater Q8_0-Kopf

[Vier zusätzliche Radeon-Profile mit demselben Backend](RADEON67.md) · [Stand aller 49 Aufgaben](COVERAGE67.md) · [Paketprüfung](../verification/test67/radeon/artifacts.json)

[Test67-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51554473956/artifacts/17754397980) · [Studio](START_HERE.md) · [Prüfsumme und Ablauf](PORTABLE.md) · [Maschinenlesbarer Nachweis](../verification/test67/complete.json)

**Der erste Lauf braucht keine zusätzlichen Einstellungen.** Die direkte Suche bleibt vorrangig. Ist sie erfolglos, darf der Server mit dem separaten Kopf nach einem oder zwei MTP-Tokens das Wörterbuch erneut befragen. Nur vom Ziel bestätigte Tokens gelangen in die Ausgabe. Die neuen HIP-Kernel und die Neuaufteilung der letzten Textblöcke sind für getrennte Versuche eingebaut. Ein schnellerer Lauf ist noch nicht belegt.

Basis ist das [geprüfte Test66-Paket](../verification/test66/complete.json). Die [49 Arbeitspakete](NANO_BACKLOG63.md) bleiben einzeln abnahmepflichtig. Das neue [HIP-Rezept](../verification/test67/hip67.py) prüft zuerst den vollständigen Test65-Bildstand. Es exportiert ausschließlich das Backend. Die Bildbibliothek und Modellgewichte bleiben unverändert.

Der HIP-Versuch umfasst Teile von D1–D3 und H0 für einen getrennten Draft-Kopf, E1/E2 für gemeinsame Experten, P1/P2 für die langen Textmatrizen, G1 für die drei kurzen GDP-Produkte und I2/I3 für die exakte Auswahl von 2.048 Positionen. Der Parallelversuch bei GDP startet unabhängige Projektionen auf zwei Streams. Die vorgezogene Berechnung von Router und Latent-down bleibt gesondert zu prüfen. Die neuen HIP-Wege sind bis zur numerischen Abnahme auf gfx1151 einzeln zuschaltbar. Die Geräteabnahme und Zeitmessung haben den Status NOT_RUN.

## Abgleich der acht Arbeitsbereiche

| Bereich | In Test67 enthalten | Offener Nachweis oder Restarbeit |
|---|---|---|
| 1 · D1–D3, H0 | [MTP-Kopf](../verification/test67/GPU_HEAD67.md) mit vollständigem Q8_0-Kernel, ein- oder zweibittiger Vorauswahl, 2.048 exakt nachgerechneten Zeilen und Vergleichsmodus. | Der D2-Transport zum Host ist weiterhin dicht. 1.536-Spalten-Vergleich, andere Kandidatenzahlen und echter Gewinn nach Sampling offen. |
| 2 · E0–E2 | [Experten](../verification/test67/GPU_EXPERTS67.md) teilen die MXFP4-Dekodierung bei W1/W2. W2 prüft gemeinsam unbesetzte Q8_1-Gruppen. Histogramme und Produktintervalle sind auswertbar. | Echte Maskenhistogramme, Verkehr und Bitgleichheit auf der Radeon. |
| 3 · P1–P3 | Gemeinsames QKV-Raster, kurze und volle W2-Warteschlangen mit den vorhandenen W1-Deskriptoren, [Planer](../verification/test67/DEVICE67.md) mit getrennten Zeiten für letzte und vorletzte Blöcke. | Keine neue Maximalgröße. P3 braucht ein lokales Messprofil. Übernahme erst nach Folgezustandsprüfung. |
| 4 · L2, R2 | [Mischkette](../verification/test67/mix67.md) aus einem oder zwei MTP-Tokens und passendem Wörterbuchende innerhalb einer Zielprüfung. Direkte Kopie bleibt vorrangig. | Nutzen im echten kurzen Chat, Denkphase, Werkzeugverlauf und Medienwechsel. |
| 5 · G1–G2 | Einmalige Q8_1-Konvertierung und direkte GDP-Ausgabe, optional parallele Q/V- und K-Produkte. Getrennter [G2-Prototyp](../verification/test67/early67.h) für die frühere Router- und Latent-Berechnung. | G2 ist auf der CPU getestet. Keine vorgezogene Routerarbeit im Live-Graph. Faltung, Snapshots, Replay und effektive Wartezeit offen. |
| 6 · I2–I3 | [Exakte Zweiteilung](../verification/test67/index67.cuh) oberhalb von 131.072, stabile Gleichstände und konservative Untergrenze innerhalb derselben Zeile. | Attention-Folgewerte, Kosten der Zusammenführung und Registerauslagerungen. Keine Wiederverwendung alter Scores. |
| 7 · R1, R3, R5 | Bestätigte Fortsetzungen, optionale verworfene Kandidaten, Beobachtung von Wiederholungen und Formatzyklen, lokale Kostensteuerung und [Auswertung](../verification/test67/costs67.py) nach Quelle und Kontext. | Die Live-Anbindung des [Zahlenschritt-Tests](../verification/test67/ordinal67.py) und ein produktiver Regler über sämtliche Quellen einschließlich AR und DFlash bleiben offen. |
| 8 · F0–F2 | [Offline-Referenz](../verification/test67/f0_67/README.md) für TensorFold Nano DFlash-2 mit Eingangsprüfung, Merkmalsauswahl, fünf Schichten, 16 Positionen und KV-Grenzfällen. | Synthetische Gewichte. Echte Gewichte, Tokenizerpaar, Live-Aufzeichnung, HIP und vollständige Rücknahme fehlen. |

[Geräteprotokoll und statische Registeranalyse](../verification/test67/DEVICE67.md) · [CPU-Prüfungen](../verification/test67/cpu.sh) · [Auswerter für Kernelvergleiche](../verification/test67/gpu_report67.py) · [Wörterbuch und Mischketten](../verification/test67/field67_mix.py)

Die [erste isolierte Probe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51550950449) und der [Bau vor der Breitenkorrektur](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51551524187) zeigten funktionierende direkte Kopien, aber keine Suche hinter MTP. Der Server konnte beispielsweise 62 verbleibende Tokens melden, obwohl der MTP-Kopf höchstens drei entwirft. Der Code prüft nun in beiden Bibliotheken die effektive Breite. Die alte Prüfung scheitert als Negativkontrolle im [Bindungstest](../verification/test67/test_mix67_bindings.py).

## Nachweise vom 24.12.2026

| Prüfung | Ergebnis | Umfang |
|---|---|---|
| [HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51550081545) | PASS | gfx1151. Vier geänderte HIP-Quelltexte unabhängig rekonstruiert und per SHA-256 abgeglichen. [Maschinencode](../verification/test67/isa67.json). |
| [Serverbau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51552263404) | PASS | Beide Produktions-DLLs mit der MTP-Breitenkorrektur. Keine Testmodell-Ausnahme im Paket. |
| [Windows-Probe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51552263395) | PASS | Separater synthetischer CPU-Kopf am echten HTTP-Server, mit modifizierter Zulassung nur in diesem Testbau. Drei Test66-Kontrollen. Bei 62 verfügbaren Tokens galt Breite 3. Je zwei gestartete Ketten bei Präfix 1 bzw. 2, im Beobachtermodus keine. Alle Antworten einschließlich Folgeanfragen und festem Seed geprüft. |
| [CPU-Prüfungen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51554473956/job/159334190475) | PASS | 24.000 Suchen, 5.800 erzwungene Treffer, 180 Indexauswahlen, P3 für Längen 1–134.073, Kernel- und Speicherverträge, 16 synthetische DFlash-Tests. |
| Lokaler Sampler und Bindung | PASS | Gepinnte Ziehung. 16.384 Zufallsfolgen. 3.840 / 5.366 / 4.374 / 2.804 Fälle mit 0 / 1 / 2 / 3 angenommenen Vorschlägen. 30 Limitkombinationen und 15 Sperr- bzw. Beobachtungsfälle. ASan und UBSan für den Samplertest, lokale Leak-Erkennung in der eingeschränkten Umgebung aus. |
| [Komplettpaket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51554473956/job/159334500006) | PASS | Windows x64, synthetische CPU-Modelle, Kaltstart, Präfix und Neuberechnung gegen Test66 für 0–3, Abbruch, Vorlage und Werkzeugaufrufe, fehlerhafter MTP-Kopf, PNG, BF16 und zusätzliche Bildanfrage. |
| Unabhängiger Archivvergleich | PASS | 335 von 335 Dateien bytegleich mit erneutem Zusammenbau. 330 von 335 unverändert gegenüber Test66. Alle 334 Manifest-Einträge geprüft. 23 PE-Dateien, 4329 lokale Importsymbole. Dynamische Ladevorgänge nicht vollständig erfasst. |
| [Defender](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51554473956/job/159336328480) | PASS | Engine 1.1.26110.10, Signaturen 1.467.149.0. Sieben explizite Prüfungen ohne Fund. |
| [ClamAV](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51554473956/job/159336328533) | PASS | Version 1.5.5, Datenbank 28221, 336 Dateien einschließlich Archiv, 0 infiziert. |
| Reales Nano-Modell, echte Bilder, Studio, GPU-Parität, Durchsatz | NOT_RUN | Erfordern das vollständige Modell und den Radeon-Rechner. Die Scanner ersetzen keine Prüfung lokaler Warnungen. |

Der [erste Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51553915481) stoppte vor dem Export. Der absichtliche Profilkonflikt wurde korrekt abgelehnt. Die Prüfung erwartet jetzt die vollständige Meldung einschließlich `Q4R_NANO_CHECK67`. Kein Umbau der Binärdateien für diese Korrektur.

## Welchen Teil der Kette hat der Server wirklich angenommen?

Der [zusätzliche Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51555744317) prüfte die unveränderten Server- und Sampleränderungen mit zwei künstlichen Entwurfsköpfen. Die Form- und Gerätefreigabe des isolierten Testservers ist ausschließlich für die winzige CPU-Fixture gelockert. Die ausgelieferten DLLs enthalten diese Ausnahme nicht.

| Synthetischer Kopf | Aufgaben je Tiefe | MTP 1 + Wörterbuch 2 vollständig | MTP 2 + Wörterbuch 1 vollständig |
|---|---:|---:|---:|
| Zwei konkurrierende Ausgabetokens | 32 | 20 | 0 |
| Gezielte Positiv- und Gegenfälle | 32, davon 16 passend | 16 | 16 |

Gezählt wurde jeweils die erste Runde mit drei angenommenen Vorschlägen. Im [ersten Versuch](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51554054202) ergab die Serie mit zwei konkurrierenden Tokens bei Tiefe zwei keinen passenden Suchschlüssel. Sie bleibt im Test erhalten. Die Positivkontrolle variiert nur den synthetischen Kopf und die erzwungene Zielantwort. Sie verlangt die vollständige Annahme der passenden Fälle und prüft jede der 16 ausgegebenen Token-IDs für alle 32 Anfragen je Tiefe. Die Ablehnungsfälle, die Beobachterläufe und die festen Seeds bleiben eigene Tests. Die Ergebnisse belegen die Funktion beider Kettenformen. Sie liefern keine Schätzung für die Trefferquote im echten Chat.

## Regressionen und Rücknahme

Die Windows-CPU-Tests liefen mit synthetischen Modellen. Der 9+1-Kontrollfall zählte 7.017 und 91 Bildzeilen. Die beiden Projektionsprüfungen verglichen jeweils 6.815.744 Werte exakt mit der jeweiligen CPU-Referenz. Im variierten BF16/F32-Vergleich betrug der relative L2-Fehler 0,002919. Für die getesteten PNG-Ausreißer lag die größte absolute Abweichung bei rund 0,00000373. Der echte Bildinhalt auf der Radeon wurde nicht geprüft.

Die Werkzeugtests umfassten 148 kontrollierte Aufrufe, davon 108 Unterbrechungen. Die Profilprüfung kontrollierte acht Kombinationen aus eingebettetem und separatem Kopf und Prefill-Vorgaben sowie den neuen Prüfmodus, dessen Sperre und einen expliziten Konflikt. Die drei ersetzten DLLs behielten alle 1.001, 3.672 bzw. 10 benannten Exporte des Servers, der gemeinsamen Bibliothek und des HIP-Backends. Die gemeinsame Bibliothek ergänzt drei benannte Exporte. Alle 57 Einträge unter `licenses/` sind unverändert.

Für die reine Funktionskontrolle verhindert `Q4R_MIX67=0` die neuen Ketten. `Q4R_TEST67=0` sperrt zusätzlich die neuen GPU-Pfade und P3. Für einen vollständigen Rückvergleich den alten Server beenden und den unveränderten Test66-Ordner verwenden. Keine DLLs zwischen den Verzeichnissen austauschen.

## Reproduktion

Der [Server](../verification/test67/server.py) und das [Backend](../verification/test67/hip67.py) prüfen die bisherige Quellkette vor dem Einbau. Die ausgelieferten Eingaben sind durch [Server-Pins](../verification/test67/server.json) und [HIP-Pins](../verification/test67/hip.json) datiert und gebunden. Die [Paketprüfung](../verification/test67/package.py) liest die GitHub-Laufzuordnungen und SHA-256-Werte der Eingaben, kontrolliert die Exporte und vergleicht den fertigen Ordner nach den Tests. Für eine Reproduktion nach Ablauf der internen Artefakte sind archivierte Originaleingaben erforderlich. Ein neuer Build hätte eigene IDs und Prüfsummen.
