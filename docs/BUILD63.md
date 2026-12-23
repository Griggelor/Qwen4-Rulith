# Test63 · Versuche mit NemoChonk Nano auf Strix Halo

[Start](START_HERE.md) · [Pakete mit Prüfsummen](PORTABLE.md) · [Prüfprotokoll](../verification/test63/README.md) · [Roadmap](ROADMAP.md) · [49 Arbeitspakete](NANO_BACKLOG63.md) · [Engine-Diff](../research/test63/engine.patch)

**Entscheidung für den ersten Bau.** Der interessanteste Langchat-Vergleich ist Nano-PP gegen Nano-Duo. Beide nutzen die in Test62 erprobte gruppierte Suche im Prefill. Duo lässt zusätzlich den bisherigen Breitenregler unter den beiden vorhandenen Slot-Tabellen zu. Diese Kombination ist ein neuer Versuch. Ob sie die Gesamtzeit senkt und die Antwortqualität erhält, entscheidet erst ein Lauf mit echten Gewichten. Zwei neue HIP-Pfade lassen sich gegen dieselbe PP-Basis einzeln prüfen. Das Standardpaket übernimmt keinen der neuen Schalter automatisch.

## Pakete und Rückweg

Jedes Paket ist eigenständig. In einen leeren Ordner entpacken, auch das innere ZIP. In Unsloth Studio den jeweiligen Ordner `hip` wählen. `.kpack` bleibt direkt daneben. Den vorherigen Server vollständig beenden. Es gibt keine Änderungen an der Installation, an Modellgewichten oder globalen Variablen. Für den Rückweg wieder den bisherigen Ordner wählen.

| Paket | Prozessvorgaben bei fehlender expliziter Einstellung | Aussagekräftiger Vergleich |
| --- | --- | --- |
| Studio | Profilstarter von Test43, keine zusätzliche Vorgabe | Test62-Studio, anschließend PP |
| Nano-PP | `Q4R_NANO_PREFILL62=1` | Test62-Nano-PP und Studio |
| Nano-Duo | PP und `Q4R_NANO_TABLE62=1` | PP, gleiche Tabellen und gleicher Seed-Modus |
| Nano-Index | PP und `Q4R_NANO_INDEX63=1` | PP bei langen Verläufen mit T=1–4 |
| Nano-Gather | PP und `Q4R_NANO_GATHER63=1` | PP bei F16-KV mit T=2–4 |
| Nano-Trace | PP, `Q4R_TRACE63=1`, `Q4R_GPU62=2`, `Q4R_NANO_MIX63=1`, `Q4R_NANO_EXPERT63=1` | Kurze Graphen, Vorschlagsquellen und Experten. Nur Diagnose |
| Nano-TracePP | PP, `Q4R_TRACE63=1`, `Q4R_GPU62=1` | Große Graphen und Speicher. Nur Diagnose |

`Q4R_VARIANT63` nennt die Vorwahl. `set` zählt gesetzte Variablen, `matched` passende Werte, `requested=1` bedeutet vollständige Anforderung. Die Variante ersetzt keine ausdrückliche Einzelvorgabe. Bei `Q4R_TEST63=0` oder `Q4R_TEST62=0` setzt der neue Starter keine Defaults. Vorhandene externe Variablen bleiben erhalten. Für einen sauberen Kontrolllauf ohne eigene Extras Studio wählen. Das ältere `Q4R_TEST62` bleibt als eigener Marker sichtbar. In allen Varianten muss `Q4R_TEST63 build=4dc131e19586fc3042a1c654e1b21e2bc4d1812a` zum Engine-Bau passen. Die Varianten haben einen eigenen Quellstand für den Starter.

### Was im Log zählen darf

- PP braucht `Q4R_NANO_PREFILL62 dispatch=1`. Für Duo zusätzlich `Q4R_NANO62` mit aktiver Zulassung, tatsächlich angebotene MTP-Tokens und `Q4R_NANO60_CHOICE`. Höchstens drei Vorschläge, bestehende kleinere Limits gelten. Ein expliziter Sampling-Seed kann den Zeitregler sperren. Zwei bekannte Tabellen, QScale-Veto, aktuelle Reserve und Profilgrenzen bleiben maßgeblich.
- Für Index oder Gather den jeweiligen Marker `Q4R_INDEX63 dispatch=1` bzw. `Q4R_GATHER63 dispatch=1` verlangen. Er belegt die erste Einreihung im Backend. Bei Graphaufnahme kann der Marker vor einer Wiedergabe erscheinen. Der Marker alleine belegt weder Anzahl noch erfolgreiche Ausführung oder Parität. Graphmeldungen über unterstützte Formen separat führen.
- Bei fehlendem Marker gilt der Versuch als unbelegt. Trace und TracePP enthalten zusätzlich Warte- und Auslesekosten und sind nicht zur Qualifikation geeignet. Die Verlangsamung gegenüber PP separat messen. Bei mehr als zwei Prozent Aufwand nur als Stichprobe interpretieren.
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

## Entscheidung am Gerät

Vergleich bei geladenem Modell mit 262.144 Kapazität, einem Slot, 2.048er Batch und Microbatch, denselben Shards, Projektor, KV-Typen und Energieprofil. Einstellungen wie in [FIELD62](FIELD62.md) und das alternative Sampling getrennt auswerten. Kein Zusammenlegen der Maxima verschiedener Läufe.

1. Referenz gegen sich selbst, dann Test62-PP gegen Test63-PP. Identische Eingabe, separater Prozess, erster Versuch kurz. Bei Auslagerung, defektem Cache, Schleifen, unzulässigen Werkzeugaufrufen oder abweichender Referenz stoppen.
2. PP und Duo mindestens dreimal abwechseln. Pro Durchlauf kalt 131.072 frische Textpositionen, Cache null, kein Restore, mindestens 512 Ausgabetokens. Für Index und Gather denselben Vergleich einzeln wiederholen. Keine Diagnosezeiten verwenden.
3. Separat den Fall mit 134.073 Positionen, neun Bildern und 7.017 Bildzeilen prüfen. Für 2.500/3.000 PP stehen einschließlich Vorarbeit 53,63/44,69 Sekunden zur Verfügung. Warmstart, Rewind, kurze Antworten, Bildinhalt, Flash Next, EXL3 und Direct Read gesondert überprüfen.
4. Eine isolierte Agentenaufgabe einschließlich Rücklesen, exakt einer Wirkung, unveränderten Nachbarwerten und allen Wiederholungen messen. Kein produktiver Schreibtest. Gufo nur bei übereinstimmenden Artefakten, Eingaben, Modus und Residenz direkt vergleichen.

Zuerst 2.000 PP und 50, später 70 TG. Forschung bei 130k mit 2.500–3.000 PP und 100–130 TG im selben Lauf. Sobald Kosten und Parität vorliegen, pro Phase die zwei größten beeinflussbaren Zeitanteile auswählen. [Messprotokoll](BENCHMARK_PROTOCOL.md).
