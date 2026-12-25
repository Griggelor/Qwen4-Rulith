# Qwen4-Rulith

**Test74 für die Radeon 8060S** · **[Test74-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51687582258/artifacts/17808504388)**

[Start in Studio](docs/START_HERE.md) · [Prüfsumme](docs/PORTABLE.md) · [HIP und Messung](docs/TEST74.md) · [Roadmap](docs/ROADMAP.md) · [49 Aufgaben](docs/COVERAGE73.md) · [Status](docs/STATUS.md)

Windows x64, Nano UD-Q4_K_XL mit separatem Q8_0-MTP-Kopf. Fast fragt den HIP-Stream nach Wiederverwendung kurzer Zielgraphen einmal ab. Die aufwendige GPU-Timeline ist aus. Test74-Base lässt nur die Abfrage weg. Zwei zusätzliche Kontrollmodi trennen die Messkosten.

Der [Test74-Feldlauf](docs/FIELD74.md) erreichte 1.031,48 frische Positionen/s im großen Prompt und 32,99 Folgetokens/s im langen Kontext. Die Abfrage lief. Ein isolierter Zeitgewinn gegenüber Base ist offen. Bisherige Installation als Rückweg behalten.

**Test75 ist geplant.** [Gesamtroadmap](docs/ROADMAP.md) · [Crucible-Vergleich](docs/CRUCIBLE75.md) · [W2-Gegenprobe](verification/analysis75/README.md). Die neue Untersuchung enthält ausschließlich Offline-Prüfungen. Das aktuelle Studio-Paket bleibt Test74.

[Test73](https://github.com/Griggelor/Qwen4-Rulith/tree/test73-strix) · [Test72](https://github.com/Griggelor/Qwen4-Rulith/tree/test72-strix) · [Test71](https://github.com/Griggelor/Qwen4-Rulith/tree/test71-strix) · [Gufo und JIT](docs/GUFO69.md) · [Test70](https://github.com/Griggelor/Qwen4-Rulith/tree/test70-strix) · [Test69](docs/TEST69.md) · [Test68](docs/TEST68.md) · [Test67-Profile](docs/RADEON67.md)

## Vergleich mit Test67

**Test67 Nano Complete** · [Test67-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51554473956/artifacts/17754397980) · [Studio](docs/START_HERE.md) · [Prüfsumme](docs/PORTABLE.md)

Nach einem oder zwei MTP-Tokens kann der Nano-Server die laufende Vorschlagskette aus dem bestätigten Text ergänzen. Das Bildprofil mit BF16 und FP32-Akkumulation bleibt erhalten. Neue HIP-Kernel sind für den getrennten Gerätevergleich eingebaut. Windows-CPU-Tests, Archivabgleich und beide Scanner bestanden. Eine reale Leistungsmessung steht aus.

[Alle acht Arbeitsbereiche](docs/TEST67.md) · [GPU- und Prefill-Prüfung](verification/test67/DEVICE67.md) · [Status](docs/STATUS.md) · [Roadmap](docs/ROADMAP.md)

## Vergleich mit Test66

**Test66 Nano Complete** · [Test66-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51464474260/artifacts/17716839893) · [Studio](docs/START_HERE.md) · [Prüfsumme](docs/PORTABLE.md)

Verifizierte Wörterbuchvorschläge und adaptive MTP-Breite für Nano mit separatem Q8_0-Kopf. Bildverarbeitung mit BF16 und FP32-Akkumulation wie in Test65. Windows-CPU-Tests, Archivabgleich und beide Scanner bestanden. Eine reale Leistungsmessung steht aus.

[Änderungen und Tests](docs/TEST66.md) · [Feldbefund Test65](docs/FIELD65.md) · [Status](docs/STATUS.md) · [Roadmap](docs/ROADMAP.md)

## Vergleichsstand

**Test65 Nano Complete** · [Test65-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51455446385/artifacts/17713264213) · [Studio](docs/START_HERE.md) · [Prüfsumme](docs/PORTABLE.md)

Nano auf Strix Halo mit BF16-Matrixprodukten und FP32-Akkumulation für Bilder. Test64-Server, Q4_K_XL, Q8_0-MTP und der Textpfad bleiben erhalten. Windows-CPU-Tests und beide Scanner bestanden. Die Prüfung unter Studio mit der Radeon 8060S steht aus.

[Änderungen](docs/TEST65.md) · [Stand](docs/STATUS.md) · [Roadmap](docs/ROADMAP.md)

## Weitere Vorgänger

**Test64 Nano Complete** · [Test64-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51424375304/artifacts/17702200519) · [Einrichtung](docs/START_HERE.md) · [Prüfsumme](docs/PORTABLE.md)

Ein Studio-Paket für Windows x64 und gfx1151. Der Server kann nach einem geretteten Bild bei der nächsten Projektion einmal zur GPU zurückkehren. Hinzu kommen bedingtes Einsparen von Kopien beim separaten Q8_0-Kopf, ein beobachtender Textindex und Messungen für Textblöcke, MTP und Kontextgrenzen. Windows-Prüfungen mit synthetischen Eingaben und Archivprüfung bestanden. Reale Radeon-Messung offen.

[Änderungen und Prüfergebnisse](docs/TEST64.md) · [Status](docs/STATUS.md) · [Roadmap](docs/ROADMAP.md) · [Backlog](docs/NANO_BACKLOG63.md) · [Rückfallstand](docs/FIELD63R5.md)

## Vorgänger Test63

**Test63 Nano Complete R6** · [Test63-Nano-Complete-R6.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51410885721/artifacts/17695656875) · [Änderungen und Prüfergebnisse](docs/TEST63R6.md) · [Stand der 49 Aufgaben](docs/COVERAGE63R6.md)

R6 schützt die letzte Pixtral-Projektion auf der Radeon und trennt Prefill, MTP und GPU-Zeiten. Windows-Tests mit synthetischen Eingaben bestanden. Reale Radeon-Prüfung offen. [R5](docs/FIELD63R5.md) bleibt der Rückfallstand. R2 bleibt wegen der [Firefox-Warnung](docs/FIREFOX63R2.md) pausiert. Bei Sicherheitswarnung abbrechen.

[Kurzanleitung](docs/START_HERE.md) · [Prüfsumme](docs/PORTABLE.md) · [Prüfprotokoll](verification/test63/README.md) · [Funktionsumfang](docs/BUILD63.md) · [Status](docs/STATUS.md) · [Roadmap](docs/ROADMAP.md) · [Backlog](docs/NANO_BACKLOG63.md)

## Vorgänger Test62

Gufo ist nach **[OwnGufo](https://github.com/Griggelor/OwnGufo/tree/studio/integrations/stock-studio)** umgezogen. [Windows-Pakete](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/PORTABLE.md) · [Roadmap](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/ROADMAP.md) · [Prüfstand](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/STATUS.md). Rulith Test62 bleibt als Vergleich verfügbar.

**Test62 für Unsloth Studio** · Windows x64, HIP, gfx1151 · [Einstieg](docs/START_HERE.md) · [Schalter](docs/BUILD62.md) · [Prüfsummen](docs/PORTABLE.md) · [Status](docs/STATUS.md) · [Roadmap](docs/ROADMAP.md)

[Test62-Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033583134/artifacts/17539355867) · [Test62-Nano-PP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040670955/artifacts/17538064183) · [Test62-Nano-MTP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040670955/artifacts/17539318519)

Test62 konzentriert sich auf NemoChonk Nano. Das Standardpaket ist die Vergleichsbasis. Nano-PP erprobt eine gemeinsame Indexberechnung für mehrere Attention-Abschnitte. Nano-MTP erprobt die Wahl der Draft-Länge unter vorhandenen Slot-Limits. Alle Varianten sind vollständige Pakete. Beide ZIP-Ebenen jeweils in ein neues Verzeichnis entpacken, in Studio `hip` wählen und `.kpack` daneben belassen.

[HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033583134) · [Paketprüfung und Varianten](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040670955) · [Prüfnachweise](verification/test62/engine/README.md) · [Agentenlauf](docs/FIELD61B.md) · [Referenzprojekte](docs/STRIX62.md)

Die Windows- und CPU-Prüfungen sind bestanden. Im [ersten Test62-Gerätevergleich](docs/FIELD62.md) mit neun Bildern verkürzt Nano-PP den Aufbau von 208,41 auf 135,24 Sekunden. Der separate Nano-MTP-Lauf erreicht 33,54 Tokens/s bei der Ausgabe. Wiederholungen und verifizierte Schreibzugriffe stehen aus. Flash Next behält sein Profil und erhält eine Zeitmessung im Bildpfad. Muse bleibt zurückgestellt.

## Vorgänger Test61

**[Test61 für Unsloth Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392427/artifacts/17502908145)** · Windows x64, HIP, gfx1151 · [Einstieg](docs/START_HERE.md) · [Schalter](docs/BUILD61.md) · [Prüfsummen](docs/PORTABLE.md) · [Status](docs/STATUS.md) · [Roadmap](docs/ROADMAP.md)

Beide ZIP-Ebenen in ein neues Verzeichnis entpacken. In Studio `hip` wählen und `.kpack` daneben belassen. Die automatische Auswahl braucht keine zusätzlichen Skripte oder Variablen. Modelle, Projektoren und Drafter bleiben separat.

Test61 hält Werkzeugaufrufe der unterstützten Mistral-Vorlage bis zur Abschlussprüfung zurück. Eine unvollständige oder ungültige Gruppe wird verworfen. `Q4R_TOOL61` meldet die Freigabe am Server. Bei Schreibzugriffen danach immer den gespeicherten Zustand prüfen. Bekannte, bisher nicht unterstützte Schemaregeln können gültige Aufrufe sperren. [Abdeckung und Grenzen](docs/BUILD61.md)

Nano protokolliert die Voraussetzungen für die Breitenwahl und trennt periodische Thinking-Folgen vom Lernen. Für Flash Next, Muse und Hyperconnections gibt es zusätzliche Diagnosemöglichkeiten. [Nano-Plan für Test62](docs/PLAN62.md) · [Agentenlauf und Originalkontrollen](docs/FIELD61B.md) · [Test61-Feldwerte](docs/FIELD61.md) · [Strix-Vergleich für Test62](docs/STRIX62.md) · [Test60-Feldwerte](docs/FIELD60.md) · [Parserbefund](docs/TOOLS61.md) · [Test61-Messungen](verification/test61/README.md)

[Studio-Archiv](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392427/artifacts/17502908145) · [Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392427) · [Quellstand](https://github.com/Griggelor/Qwen4-Rulith/tree/fc32449e89b571897d2ba8a929ae02c1f3b5efa9) · [Archivprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50953210281) · [13 Originalpakete](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50953210279)

Der HIP-Export, die unabhängige Archivprüfung und die synthetischen CPU-Regressionen sind bestanden. Die eigentliche Ursache des gemeldeten Speicherfehlers, der Studio-Adapter, GPU-Parität und ein reproduzierbarer Zeitgewinn mit echten Modellen sind weiter offen.

## Vorgänger Test60

**[Test60 für Unsloth Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069462/artifacts/17495895894)** · Windows x64, HIP, gfx1151 · [Einstieg](docs/START_HERE.md) · [Bedienung](docs/BUILD60.md) · [Prüfsummen](docs/PORTABLE.md) · [Status](docs/STATUS.md) · [Roadmap](docs/ROADMAP.md)

Beide ZIP-Ebenen in ein neues Verzeichnis entpacken. In Unsloth Studio `hip` wählen und `.kpack` direkt daneben belassen. Die automatische Auswahl benötigt keine zusätzlichen Skripte oder Variablen. Modelle, Projektoren und Drafter bleiben separat.

Test60 startet die automatische Flash-Next-Kombination mit MTP, misst die Kosten der einzelnen Quellen und lässt DFlash2 gezielt mitprüfen. Bei Nano arbeitete MTP in beiden Feldstarts mit Breite drei. Die neue automatische Breitenwahl war inaktiv. Muse bewertet exakte Kopien nach Zeit und Annahme. Der [Test59-Speicherschutz](docs/VRAM59.md), die Wiederholungssicherung und die Medienpfade bleiben erhalten.

Die beiden neuen GPU-Versuche und die Fortsetzung nach einem leeren Assistenten erfordern eine explizite Aktivierung. [Versuchsaufbau und bekannte Grenzen](verification/analysis60/README.md) · [Strix-Recherche](docs/STRIX60.md). Die [erste Feldserie](docs/FIELD60.md) zeigt reale Zeiten auf der 8060S. Kontrollierte Parität und ein reproduzierbarer Geschwindigkeitsgewinn sind offen.

[Studio-Archiv](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069462/artifacts/17495895894) · [Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069462) · [Quellstand](https://github.com/Griggelor/Qwen4-Rulith/tree/50b2b7cdaf1ca51e83328af2f5f8dbbb7cb31d1e) · [Archivprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50935722719) · [Zwölf Versionen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50935722696)

## Vorgänger Test59

**[Test59 für Unsloth Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874264991/artifacts/17473211172)** · Windows x64, HIP, gfx1151 · [Einstieg](docs/START_HERE.md) · [Anleitung](docs/BUILD59.md) · [Prüfsummen](docs/PORTABLE.md) · [Status](docs/STATUS.md) · [Roadmap](docs/ROADMAP.md)

Beide ZIP-Ebenen in ein neues Verzeichnis entpacken und in Studio `hip` wählen. `.kpack` bleibt direkt daneben. Modelle und Drafter bleiben separat. Es sind keine zusätzlichen Startskripte erforderlich.

Test59 prüft das [VRAM-Budget für Flash Next](docs/VRAM59.md) mit MTP und DFlash2 auf einer ROCm-GPU. Es berücksichtigt die lokale Windows-Grenze, schützt die Host-Reserve und kontrolliert nach dem Laden die Platzierung beider Drafter. Der Nano-Schutz und die Muse-Regler aus Test58 bleiben erhalten. Die drei Gufo-Vorschläge sind zurückgestellt.

[Windows-HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874264991) · [Archivprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50881135493) · [Elf Originalpakete](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50881448888) · [Nano mit 130.000 Texttokens und Bildern](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874499856) · [Reproduktion](verification/analysis59/README.md)

Die [erste Studio-Serie auf der Radeon 8060S](docs/FIELD59.md) bestätigt Vorschläge beider Drafter bei reinem Text und MTP bei Bildhistorie. Der große Flash-Prefill lag nahe bei Test57. Kurzer Text war im Decode langsamer. Der kontrollierte Vergleich mit Einzel-MTP steht aus. Das Paket bleibt experimentell.

Der [lange Nano-Agentenlauf](docs/AGENT59.md) und die [Strix-Recherche](docs/STRIX60.md) ergänzen die [Planung für Test60](docs/ROADMAP.md). Test59 bleibt als Vergleich verfügbar.

## Vorgänger Test58

[Test58 für Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218745/artifacts/17461365759) · [Änderungen](docs/BUILD58.md) · [Test57 im Feld](docs/FIELD57.md) · [Reproduktion](verification/analysis58/README.md)

## Vorgänger Test57

[Test57 für Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826604971/artifacts/17450841573) · [Änderungen](docs/BUILD57.md) · [Feldbericht](docs/FIELD57.md) · [Reproduktion](verification/analysis57/README.md)

## Weitere Vorgängeren

[Test56 und Paarsteuerung](docs/BUILD56.md) · [Test55 im Feld](docs/FIELD55.md) · [Test55-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50805586325/artifacts/17441606312) · [Frühere Pakete](docs/PORTABLE.md)

## Rückfall Test54

[Test54a und Test54b](docs/TEST54.md) bleiben als Vergleich verfügbar. [Studio-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766448048/artifacts/17425510678) · [Prüfsummen](docs/PORTABLE.md) · [Sechs Pakete im Vergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50772652598) · [Nano-Prefill](docs/PREFILL54.md) · [Schalter und Grenzen](docs/TEST54.md) · [Reproduktion](verification/analysis54/README.md)

Im ursprünglichen Test54-Bau gelten andere Vorgaben. Die acht Nano-Pfade werden über `Q4R_TEST54=1` angefordert. Die parallelen Projektionen und die Schattenprüfung des Ausgabekopfs sind separat. Ohne zusätzliche Schalter gelten die Test53-Profile. Geräteabnahme und Zeitmessungen sind offen.

## Vergleichsstand Test53

[Test53](docs/TEST53.md) bleibt die Referenz. [Windows-ZIP für Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50695712819/artifacts/17394985285) · [Prüfsummen](docs/PORTABLE.md) · [Modellprofile](docs/PROFILE53.md) · [NPU-Aufteilung](docs/NPU53.md) · [Reproduktion](verification/analysis53/README.md) · [Fünf Pakete im Vergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50696824391)

Bei passenden lokalen Modellen sind die neuen Profile voreingestellt. `Q4R_TEST53=0` stellt die vorherigen Vorgaben wieder her. Die Geräteabnahme mit den echten Zielen und der NPU ist offen.

## Vergleichsstand Test52

[Test52](docs/TEST52.md) integriert die Auswahl zwischen zwei Kopiervorschlägen, persistente Präfixzustände, breitere exakte Flash-Dual-Kopien und eine begrenzte NPU-Gegenrechnung. Die vier Optionen bleiben aus, bis sie ausdrücklich aktiviert werden. [Prüfmatrix](docs/CASES52.md) · [Reproduktion und Grenzen](verification/analysis52/README.md)

[Test52 Windows-ZIP mit Prüfsummen](docs/PORTABLE.md) · [Kontrollen für Test52](verification/analysis52/controls.json) · [Paketvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50693003382) · [Geprüfter Quellstand](https://github.com/Griggelor/Qwen4-Rulith/tree/1af8cb6e1db169e7ea60b1270f37dfd4051c50fd)

Test49 vereint die [Änderungen an der Drafter- und Wörterbuchsteuerung](docs/TEST48.md) und zwei optionale Nano-Pfade. Test50 prüft das unveränderte Windows-Paket und untersucht eine geteilte Projektion außerhalb des Servers. [Test51](docs/TEST51.md) prüft zwei Vorschlagszweige in einem Zielbatch außerhalb des Servers. Die Radeon- und Studio-Abnahme steht aus.

[Windows-Pakete und Prüfsummen](docs/PORTABLE.md) · [Test50](docs/TEST50.md) · [Reproduktion und Grenzen](verification/analysis49/README.md)

## Vergleichsstand Test45

[**Test45 für Windows x64 und gfx1151 herunterladen**](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50683026769/artifacts/17389108693) · [Start in Studio](docs/TEST45.md) · [Prüfsummen](docs/PORTABLE.md)

Diese experimentelle Engine für Unsloth Studio basiert auf Rulith 0.10.0. Sie wählt bei passenden Textanfragen automatisch zwischen geladenem Drafter, Wörterbuch und direkter Zielausgabe. Flash Next unterstützt zusätzlich einen separaten DFlash2-Kopf und einen [expliziten Dualversuch](docs/DUAL45.md). Muse nutzt DFlash2, Nano internes MTP.

Die vorigen Quellstände, Bauanleitungen und Archive bleiben verfügbar.

[Einstieg für Entwickler](docs/START_HERE.md) · [Prüfstand](docs/STATUS.md) · [Roadmap](docs/ROADMAP.md) · [Logauswertung](verification/analysis45/README.md)

## Frühere Versionen

[**Test43**](docs/TEST43.md) covers Muse and Nano host memory, prefill, proposal pauses and independent dictionary depth including Flash Next. Windows build and independent download verification passed. Studio and Radeon measurements are pending.

Independent Windows x64 HIP backend for Unsloth Studio on AMD Strix Halo (gfx1151). [Test42](docs/TEST42.md) targets Muse verification and prefill, adaptive DFlash-2 depth and extended text prediction on Muse, Flash Next and Nano. Windows validation and archive audit passed. [First Studio measurements](docs/TEST42_RESULTS.md) are available. Controlled GPU speed and parity checks remain open.

**20 December 2026 · [test43-muse-nano-ram-prefill](https://github.com/Griggelor/Qwen4-Rulith/tree/test43-muse-nano-ram-prefill)**

| What you need | Where to go |
| --- | --- |
| **[Roadmap und Test44-Ausgangsplan](docs/ROADMAP.md)** | [Flash agent run](docs/TEST44_FLASH.md) · [Nano sparse attention](docs/TEST44_SPARSE.md) · [Contributions to Rulith](contrib/rulith/README.md) |
| Research after Test43 | [Muse, Nano, RAM and Rulith 0.10.0](docs/TEST44_ANALYSE.md) · [CPU checks](verification/analysis44/README.md) |
| **Try Test43** | [**Complete Windows ZIP for gfx1151**](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50655402941/artifacts/17378391117) · [Setup, controls and hashes](docs/TEST43.md) · [Windows build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50655402941) |
| Test43 verification | [RAM](docs/TEST43_MEMORY.md) · [Prefill](docs/TEST43_PREFILL.md) · [Model pauses](docs/TEST43_PAUSE.md) · [Exact text copies](docs/TEST43_COPY.md) · [Log and archive checks](verification/analysis43/README.md) |
| Compare with Test42 | [**Complete Windows ZIP for gfx1151**](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50641818983/artifacts/17373624723) · [Setup, controls and hashes](docs/TEST42.md) · [Windows build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50641818983) |
| Test42 analysis | [Model formats](docs/TEST42_QUANT.md) · [Muse verification](docs/TEST42_MUSE.md) · [Prefill](docs/TEST42_PANEL.md) · [Draft policy](docs/TEST42_DRAFT.md) · [Text proposals](docs/TEST42_COPY.md) · [Offline checks](verification/analysis42/README.md) |
| Architecture and performance | [Test40 on Radeon 8060S](docs/TEST40_RESULTS.md) · [Muse and GPU timing](docs/TEST41_ARCHITEKTUR.md) · [Nano, verification and experiments](docs/TEST41_VERFAHREN.md) |
| Compare with Test41 | [**Windows ZIP for gfx1151**](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50633160230/artifacts/17370666349) · [Studio, controls and hashes](docs/TEST41.md) · [Build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50633160230) · [Experiments and reproduction](verification/analysis41/README.md) |
| Compare with Test40 | [**Windows ZIP for gfx1151**](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676/artifacts/17365173963) · [Studio guide in German](docs/TEST40_STUDIO.md) · [Checks and hashes](docs/TEST40.md) · [Windows build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676) |
| Compare with Test39 | [Experimental Windows ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50563890630/artifacts/17339714578) · [Studio guide in German](docs/TEST39_STUDIO.md) · [Checks and hashes](docs/TEST39.md) · [Windows build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50563890630) |
| Compare with Test38 | [Experimental Windows ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50553874275/artifacts/17336557282) · [Studio guide in German](docs/TEST38_STUDIO.md) · [Checks and hashes](docs/TEST38.md) · [Windows build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50553874275) |
| Compare with Test37 | [Experimental Windows ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50528975269/artifacts/17326865356) · [Studio guide in German](docs/TEST37_STUDIO.md) · [Checks and hashes](docs/TEST37.md) · [Windows build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50528975269) |
| Compare with Test36 | [Experimental Windows ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50518349891/artifacts/17321593680) · [Studio guide in German](docs/TEST36_STUDIO.md) · [Checks and hashes](docs/TEST36.md) · [Windows build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50518349891) |
| Review Test35 and the Test36 plan | [Device results and causes](docs/TEST35_RESULTS.md) · [Test36 priorities and acceptance tests](docs/TEST36_PLAN.md) |
| Try Test35 for Nano | [Experimental Windows ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50502375260/artifacts/17315602796) · [Studio guide in German](docs/TEST35_STUDIO.md) · [Build evidence and hashes](docs/TEST35.md) |
| Decide what to optimize | [Architecture audit in German](docs/TEST35_ARCHITECTURE_AUDIT.md) · [Experiment register](docs/TEST35_CANDIDATES.md) |
| Build Test40 | [Windows candidate](.github/workflows/test40.yml) · [Archive audit](docs/TEST40_PORTABLE.md) · [Active scope](docs/TEST40.md) |
| Build Test39 | [Windows candidate](.github/workflows/test39.yml) · [Test38 device findings](docs/TEST38_RESULTS.md) · [Test37 device findings](docs/TEST37_RESULTS.md) · [Windows HIP and Gufo review](docs/HIP_ENGINE_REVIEW.md) · [Nano and Muse development plan](docs/TEST35_PLAN.md) |
| Roll back Nano to Test34 | [Experimental Windows ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408655012/artifacts/17277195672) · [Studio setup](docs/TEST34_STUDIO.md) · [Auto-MTP analysis](docs/TEST34_AUTO_ANALYSIS.md) |
| Resume development | [Start here](docs/START_HERE.md) · [Evidence log](docs/STATUS.md) |
| Test33 fallback for all three models | [Test33 experimental Windows ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50359597993/artifacts/17254502598) · [Studio setup](docs/TEST33_STUDIO.md) |
| Roll back Qwen4 or Flash-Next | [Test32 Studio guide and experimental ZIP](docs/TEST32_STUDIO.md) · [Delivery and rollback](docs/PORTABLE.md) |
| Flash-Next and Qwen4 scope | Flash Next uses the [Test42 dictionary](docs/TEST42_COPY.md) with [independent exact copy depth](docs/TEST43_COPY.md). Qwen4 Q8_0 stays the reference. [Test32 design and checks](docs/TEST32_PLAN.md) · [Test32 observations](docs/TEST32_RESULTS.md) · [Test33 scope](docs/TEST33_PLAN.md) |
| Nano scope | [Mistral 5 Nano Preview](docs/MISTRAL_NANO.md) is in scope. The unified text port is experimental. See [Test40](docs/TEST40.md). The separate DeepSeek engine is absent from Test40. |

Keep the installed engine available. Extract the entire portable package in a fresh directory and select `hip` in Studio. Windows packaging and synthetic Nano CPU checks passed for the revised Test34 package. [First Nano Studio runs](docs/TEST34_RESULTS.md) completed at 2,048 / 512. [Follow-up at 2,048 / 2,048](docs/TEST34_AUTO_ANALYSIS.md) measured 292.51 tok/s cold prefill and 27.64 tok/s plain decoding. The wide controller stayed inactive. Test32 Studio runs cover Q8, Flash-Next EXL3 and Q4_K_XL. Controlled 200K qualification remains open.

[Development contract](AGENTS.md) · [Source lock](source-lock.json) · [Benchmark protocol](docs/BENCHMARK_PROTOCOL.md) · [Flash-Next PathFix](docs/FLASH_NEXT_ROCBLAS_REGRESSION.md) · [Earlier README](https://github.com/Griggelor/Qwen4-Rulith/blob/8e352418fbb0c3d5e8198786d26e3fd285196922/README.md)
