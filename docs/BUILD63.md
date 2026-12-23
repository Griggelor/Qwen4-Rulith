# Test63 · Versuche mit NemoChonk Nano auf Strix Halo

[Start](START_HERE.md) · [Pakete mit Prüfsummen](PORTABLE.md) · [Prüfprotokoll](../verification/test63/README.md) · [Roadmap](ROADMAP.md) · [49 Arbeitspakete](NANO_BACKLOG63.md) · [Engine-Diff](../research/test63/engine.patch)

## R5 · ein Windows-Paket

Der [Modulbau](../.github/workflows/test63-host-r5.yml) prüft den vollständigen festgelegten Test63-Stand und drei zusätzliche Pixtral-Quellen vor dem [Overlay](../verification/test63/r5/stage_r5.py). Nur `mtmd.dll` wird als Laufzeitdatei übernommen. Der [Paketbau](../.github/workflows/test63-r5.yml) verifiziert die R4- und Moduleingänge, die exportierten Namen sowie alle lokalen statischen Importe. [Modul-Pin](../verification/test63/r5/host.json) · [Archiv-Pin](../verification/analysis63/complete-r5.json). `build_id` bleibt die Identität des unveränderten R4-Servers. Das Manifest trägt `variant.revision=R5` und `sources.r5`. Der Starter und sämtliche Optionen entsprechen R4. [Funktion und Diagnose](TEST63R5.md).

## R4 · archivierter Aufbau

[Hostbau](../.github/workflows/test63-host-r4.yml) und [Paketbau](../.github/workflows/test63-r4.yml) verwenden getrennte Eingänge. Der Host prüft die R3-Quellen vor Anwendung des [R4-Overlays](../verification/test63/r4/stage_r4.py). Der Paketbau bezieht Original-Complete und den [geprüften Host](../verification/test63/r4/host.json) anhand von Lauf, Zweig, Commit, Artefakt und Digest. Er verwirft die reinen Link-Abhängigkeiten und prüft das vollständige HIP-Paket vor und nach den Tests. Die Quellen stehen in `sources.r4`. Der Starter behält `Q4R_AUTO_PP63R3=1`. Der neue Server wendet die Vorwahl auch auf das erkannte separate 40-Block-Ziel an. [Logsignale und Schalter](TEST63R4.md) · [Prüfprotokoll](../verification/test63/README.md) · [Paket](PORTABLE.md)

## R3 · archivierter Aufbau

Der [Hostbau](../.github/workflows/test63-host-r3.yml) prüft die festgelegte Test63-Quelle und das SDK, spielt Jinja- und MTP-Reparatur erneut aus dem Quellcode ein und erzeugt die neuen Module `llama-common.dll` und `llama-server-impl.dll`. Die beim Linken verwendeten CPU-Abhängigkeiten werden verworfen. Der [Paketbau](../.github/workflows/test63-r3.yml) prüft Lauf, Zweig, Commit, Artefaktname und SHA-256 der [ursprünglichen Complete-Ausgabe](../verification/analysis63/complete.json) und der [Hostmodule](../verification/test63/r3/host.json). Interne Actions-Eingaben laufen ab. Für einen späteren Neubau sind erneuter Export und erneuter Abgleich erforderlich.

Der Starter wird aus der bisherigen Complete-Quelle mit `Q4R_AUTO_PP63R3=1` anstelle des direkten PP62-Standards gebaut. Bei gleichem Dateibestand ändern sich gegenüber Complete nur der Starter, die beiden Host-DLLs, der Einstiegstext und das Manifest. Alle HIP-Kernel, Modelllader, Laufzeitbibliotheken, Lizenzen und beide Kpacks bleiben erhalten. Im Manifest benennt `build_id` den neuen Hoststand. `sources.r3` enthält den Basisstand, Quell- und Modulprüfsummen sowie die Paketrevision. R2-Binärdateien sind kein Bau-Input.

[Prüfprotokoll](../verification/test63/README.md) · [Routing, Sampling, Cache und Protokollierung](TEST63R3.md) · [Paket](PORTABLE.md)

## Archiv · R2

**Test63-Nano-Complete-R2 ist wegen einer Firefox-Malwarewarnung gesperrt.** [Aktueller Stand](START_HERE.md) · [Paketbau](../verification/test63/recovery/package.py) · [Prüflauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51346861973).

## Was im Feldpaket R2 aktiv war

Sieben der acht nativen DLLs stammen aus dem geprüften Test63-Bau. Die Hostbibliothek enthält die [Jinja-Korrektur](FIELD63.md) und den [R2-Schutz für die Draft-Ausgabe](FIELD63R1.md). Der alte Server-Buildmarker bleibt gleich. `Q4R_MTP63R2 guard=1` kennzeichnet die aktive Prüfung. Der Schutz greift für Nano mit einem Slot und einem MTP-Kopf unabhängig vom Leistungsprofil. Das Manifest enthält beide Quellnachweise unter `sources.jinja63` einschließlich des MTP-Diffs unter `mtp`. Der unveränderte Starter fordert die vier vorhandenen Beschleunigungspfade gemeinsam an und setzt den Diagnosemodus. Zulassung und Rückfall bleiben Aufgabe der Engine. Die Optionen gelten nur für den gestarteten Prozess. Geerbte Einstellungen haben Vorrang. `Q4R_TEST63=0` oder `Q4R_TEST62=0` unterbindet die zusätzlichen Vorgaben. Die bisherigen Versionen und das installierte Modell bleiben unverändert.

| Funktion | Vorwahl | Nachweis oder Grenze |
| --- | --- | --- |
| Gruppierte Suche im Prefill | `Q4R_NANO_PREFILL62=1` | `Q4R_NANO_PREFILL62 dispatch=1` |
| Adaptive Länge der MTP-Vorschläge | `Q4R_NANO_TABLE62=1` | Nur mit eingebettetem Kopf. Zulassung unter vorhandenen Tabellen, beobachtete Breitenwahl und tatsächlich vorgeschlagene Tokens. Keine erzwungene Breite |
| Gepackter Indexer | `Q4R_NANO_INDEX63=1` | Nur passendes Nano-Profil, gfx1151, Wave32 und T=1–4. `Q4R_INDEX63 dispatch=1` |
| Direkter K/V-Gather | `Q4R_NANO_GATHER63=1` | F16, T=2–4 und erlaubte Maske und Geometrie. `Q4R_GATHER63 dispatch=1` |
| Auftrag, Runde und Speicher | `Q4R_RUNTIME_LOG=1`, `Q4R_TRACE63=1` | Request, Abbruch, Speicherphasen und Runden. Keine zusätzliche Logdatei |
| Prefill-Diagnose | `Q4R_NANO60_TRACE=1` | Plan, unterstützte Formen, Rückfallgründe. Auch die Initialisierung und kurze Formen können Meldungen erzeugen |
| GPU und Experten | `Q4R_GPU62=2`, `Q4R_NANO_EXPERT63=1` | Stichproben kurzer Graphen plus begrenzte Histogramme. Keine gleichzeitige große PP-Timeline |
| Texttreffer nach MTP | `Q4R_NANO_MIX63=1` | Schattenvergleich ohne zusätzliche Ziehung. Keine aktive Mischkette |

`Q4R_VARIANT63 profile=Complete` zeigt die Vorwahl. Bei vollständiger Übereinstimmung stehen dort `requested=1 matched=10`. `set` zählt nur neu gesetzte Werte. `Q4R_OPTION63` meldet je erlaubtem Namen, ob die Vorgabe übernommen wurde und passt. `Q4R_COMPLETE63 timeline_override=1` zeigt einen geerbten Timeline-Schalter an, der den speziellen GPU-Timer verdrängt. Der Starter schreibt keine geerbten Werte in diese Marker. Allgemeine Serverlogs können private Daten enthalten.

**Auswertung.** Die Messung kann die Laufzeit beeinflussen. PP und TG im selben Lauf sind Diagnosewerte. Ein einzelner Lauf belegt weder Parität noch den Anteil jedes Pfads am Ergebnis. Beim Vergleich mit Test62 auch auf das neue Logging achten. Bei Problemen den Server beenden und den vorherigen Ordner auswählen.

### Was im Log zählen darf

- PP braucht `Q4R_NANO_PREFILL62 dispatch=1`. Für den adaptiven Regler zusätzlich `Q4R_NANO62` mit aktiver Zulassung, tatsächlich angebotene MTP-Tokens und `Q4R_NANO60_CHOICE`. Höchstens drei Vorschläge, bestehende kleinere Limits gelten. Ein expliziter Sampling-Seed kann den Zeitregler sperren. Zwei bekannte Tabellen, QScale-Veto, aktuelle Reserve und Profilgrenzen bleiben maßgeblich.
- Für Index oder Gather den jeweiligen Marker `Q4R_INDEX63 dispatch=1` bzw. `Q4R_GATHER63 dispatch=1` verlangen. Er belegt die erste Einreihung im Backend. Bei Graphaufnahme kann der Marker vor einer Wiedergabe erscheinen. Der Marker alleine belegt weder Anzahl noch erfolgreiche Ausführung oder Parität. Graphmeldungen über unterstützte Formen separat führen.
- Bei fehlendem Marker gilt der Versuch als unbelegt. Complete sowie die früheren Diagnoseprofile enthalten zusätzlich Warte- und Auslesekosten und eignen sich nur für die Diagnose. Die Verlangsamung gegenüber PP separat messen. Bei mehr als zwei Prozent Aufwand nur als Stichprobe interpretieren.
- Die CPU-Tests erzwingen teilweise kleine Formen, deaktivieren HIP oder verwenden einen synthetischen Modellzugang. Ihr Erfolg sagt nichts über die Laufzeit am Gerät aus.

## Umsetzung und offene Nachweise

### Messbasis A0–A3, R0, P0 und E0

Die [Matrix](../verification/test63/metrics/matrix.json) hält Eingaben, Sampler und Leistungsklassen getrennt. Der [lokale Auswerter](../verification/test63/metrics/README.md) verwirft ungeprüfte Eingabefelder und gibt keine Inhalte aus. Zum Nachrechnen der historischen Werte werden pro Antwort genau ein Anker und die Zähler für Verifikationen verwendet. Bei 2.826 Folgetokens und 1.321 Prüfungen sind es 2,139 Tokens pro Prüfung, 68,904 ms und 31,05 TG. In Test63 zusätzlich direkt erzeugte Schritte getrennt ausweisen. Die vollständige Rundenzahl aus dem Trace gilt nur bei ausgeglichener Rechnung. Die Zeit bis zum ersten empfangenen Inhalt muss vom Client kommen.

`Q4R_ROUND63` koppelt Auftrag, Runde, Breite, akzeptierte Vorschläge, Folgetokens, Zielzeilen, Kontext und Replay. Quelle 1 bezeichnet den reinen Modellpfad, 2 eine Kopie einschließlich Lookup, 0 direkte Schritte oder unbekannte Herkunft. Der Replay-Marker hat Vorrang. Bei einem Stopp mitten in einer bestätigten Gruppe können mehr Tokens geprüft als ausgegeben worden sein. Das ältere `Q4R_ROUND36` liefert weitere Quellen und Rundenzeiten. Keine doppelte Summierung. Noch offen sind die vollständige Zuordnung jeder GPU-Ausführung zu einer Runde, getrennte Ziel- und Draftköpfe, tatsächliche Transfergrenzen, Nachführung und Entropie.

`Q4R_GPU62` erweitert den vorhandenen Geräte-Timer. Modus 1 erfasst Graphen ab 512 Zeilen des ersten Knotens, Modus 2 beprobt kurze Graphen unter 64 Zeilen im 64er-Raster. Gemeldet werden unter anderem Indexer, Top-k, Maske, Flash Attention, MoE, GDP-Rekurrenz, Kopf, dichte Produkte, Gather, Kopien, Faltung und Normierung. Klassifikation über den ersten Dispatch einer Fusion und Form. W1 und W2 sind Teil von MoE. Der Zeitbereich ist separat und enthält Messaufwand. Überlappungen, CPU-Zeiten, inklusive Bildzeit und Teilmengen nicht addieren. Ungültige und abgeschnittene Proben verwerfen. Für P0 jeweils 2.048 neue Textzeilen nach 0/32.768/65.536/98.304/131.072 Positionen prüfen. Reale Expertengruppen und Restbreiten fehlen noch.

E0 markiert nur erkannte Nano-Projektionen. Ein Diagnosekernel liest zusammenhängende Auswahlindizes vor dem jeweiligen MXFP4-Produkt 768→4.096 mit 512 Experten. Pro Zeile zehn Routen, maximal acht Zeilen. Er speichert nur Häufigkeiten, maximal 32 Datensätze am Ende des vorhandenen Timeline-Puffers. Am Messpunkt entsteht eine zusätzliche synchrone Kopie von höchstens 256 Byte. Fehlende Markierung, Fusion oder Überschreiten der Grenze kann Beobachtungen auslassen. Keine Schlussfolgerung aus null Proben. U und Σ m·H(m) prüfen. Die Vereinigungen der Q8_1-Gruppen fehlen. Ohne sie keine Entscheidung für E1/E2.

`Q4R_MEMORY63` erfasst freie Hostseiten, Commit-Spielraum, gemeldete HIP-Reserve sowie lokales DXGI-Budget und Nutzung in MiB. −1 ist unbekannt. Phasen 0 vor Initialisierung, 1 nach gemeinsamer Modell- und Kontextinitialisierung, 2 nach Nano-Erkennung, 3 beim ersten und jedem größeren Batch, 4 beim ersten bestätigten Verify, 5 bei der ersten erfassten Wiederherstellung und 6 beim Entladen. Kein kontinuierlicher Spitzenwert. Gewichte und KV werden in Phase 1 zusammen erfasst. Temporärer Speicher und Auslagerung sind gesondert nachzuweisen. Die bestehenden Speichergrenzen bleiben aktiv. Keine neue Gewichtskopie.

### Suche I0–I4

Der [CPU-Test](../verification/test63/index/test_index63.py) verwendet die Float-Bitabbildung des Backends mit Vorzeichen, NaN, Gleichständen, nicht sichtbaren Positionen und Zellzahlen um 65.536, 131.072 und bis 262.144. Die Kandidatenmenge nach lokaler Auswahl und Merge über 2/4/8 Bereiche liefert noch keinen Beweis für identische Reihenfolge. I2 bleibt deshalb ein CPU-Versuch.

I1 packt vier Köpfe à 128 Elemente und bis zu vier Abfragen in eine 16×16-Kachel auf gfx1151, Wave32. F16/F32-Schlüssel, gleiche Reihenfolge der Kopfaddition und echte Maske. T=5/16 sowie andere Familien benutzen den alten Weg. Die [statische Prüfung der ausgelieferten DLL](../verification/analysis63/INDEX_ISA.md) findet acht statt 32 WMMA-Stellen je Funktion. Die LDS-Größe sinkt von 16.644 auf 4.096 Byte. Die F16-Variante braucht 177 statt 134 Vektorregister. Deshalb getrennt mit beiden Schlüsseltypen messen. Der [optionale IndexCheck](../verification/test63/device/README.md) erzeugt dafür synthetische Eingaben ohne Modellgewichte. [Skalarer Differenztest](../verification/test63/tiles/README.md) und tatsächliche ISA getrennt bewerten. Bei der Geräteprüfung zuerst drei Referenzdurchläufe, dann Scores, Reihenfolge, Sichtbarkeit, Attention und nächste Logits vergleichen.

I4 verwendet die vorhandene Gather-Operation für kurze Verifikationen bei gleicher sichtbarer Maske, passender Bankform, Ausrichtung, einzelnem Slot und unterstütztem Backend. Bei Ablehnung bleibt der vorhandene Fallback. Ein explizites `Q4R_NANO_FUSED34=0` bzw. `STRIX_FA_GATHER=0` verhindert die Anforderung. Ein bereits extern erzwungener alter Fusionspfad ist keine isolierte Kontrollgruppe.

### Vorschläge D0–D5, H0, L1 und R2

Der [Sampler-Test](../verification/test63/sampling/README.md) kompiliert vier Originalfunktionen und prüft Korrektur, Filterfolge und synthetische Ziehungen. Eindeutige IDs sind Voraussetzung. Der erste Treffer einer doppelten ID bestimmt den Tabellenwert. Die Annahme mit Delta-q ist nur für eine tatsächlich deterministische, vor der Zielziehung gewählte Position zulässig. Keine Freigabe für veränderte Samplerzweige, Grammatik oder neue RNG-Abfolgen.

Im [synthetischen Kopfvergleich](../verification/test63/head/README.md) in voller Größe gehen mit 1.536 Vorzeichenspalten korrekte Maxima verloren. Eine Kandidatenliste kommt höchstens als Vorschlag infrage. Die volle Zielprüfung bleibt erhalten. Der Versuch mit voller Spaltenzahl trifft das Maximum bei diesem einen Eingabevektor. Modellqualität lässt sich daraus nicht ableiten.

Der [Schattenvergleich](../research/test63/mix/README.md) betrachtet nur den bestätigten Text der aktuellen Antwort, höchstens 16.384 Tokens. Nach einem oder zwei MTP-Tokens prüft er ein hypothetisches Suffix der Länge acht gegen frühere Stellen und vergleicht den Treffer mit dem nächsten MTP-Vorschlag. Die kumulierten Zähler je Tiefe nicht aufaddieren. Übereinstimmung mit MTP ist keine Annahme durch das Ziel. Kontrolltoken, unbekannte Token, Trunkierung und Slotwechsel sperren oder leeren den Textbereich. Eine semantische Trennung aller als normaler Text codierten Werkzeug- und Denkgrenzen ist offen. Es werden weder Kopien eingefügt noch Ziehungen ersetzt.

[Serielle Referenz und Baumtests](../verification/test63/replay/README.md) prüfen Ablehnung an jeder Position, Bonus, Abbruch und Zustandsfortschreibung in einem synthetischen Modell. R2 läuft nur als CPU-Referenz und beobachtender Vergleich. Nachweis der realen KV-, GDP-, Konvolutions- und Samplerzustände fehlt. Keine breitere Verifikation, keine zusätzliche Generation durch einen externen Drafter. [F0](../verification/test63/f0/README.md) prüft nur das Metadatenschema. [P3](../verification/test63/prefill/README.md) ist ein eigener Offline-Planer.

## Weitere Prüfungen

Der einzige angeforderte Feldlauf ist in [START_HERE](START_HERE.md) beschrieben. Die [Roadmap](ROADMAP.md) führt die separaten internen Gegenproben und die noch offenen Geräte- und Leistungsnachweise. Das [Messprotokoll](BENCHMARK_PROTOCOL.md) gilt für die spätere Qualifikation.
