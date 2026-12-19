# Test36 in Unsloth Studio

19. Dezember 2026 · [Windows-ZIP für die Radeon 8060S](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50518349891/artifacts/17321593680) · [Prüfprotokoll und Grenzen](TEST36.md) · [Messplan](TEST36_PLAN.md)

**Zuerst Muse ohne Draft starten.** Das ist der kürzeste Test für den bisherigen Ladefehler. Sobald eine korrekte Antwort und eine Folgefrage funktionieren, denselben Test mit DFlash-2 wiederholen. Danach Nano vergleichen. Für die ersten fünf Läufe sind weder eine Installation noch Skripte oder Umgebungsvariablen erforderlich.

## Vorbereitung

1. Das GitHub-Artefakt und darin `Qwen4-Rulith_Portable_gfx1151_Test36-Studio.zip` in ein neues Verzeichnis entpacken. Die Unterordner `hip`, `.kpack` und `ds41` zusammenlassen. In Studio **hip aus Test36** als eigene Engine wählen. Vorhandene Installationen behalten.
2. Einen Slot, Standard-Seed, Text ohne Projektor. Kontext, Template, KV-Typ, Sampling und Ausgabelimit je Modell konstant halten. Nach Änderungen an Modell, Assistent oder Maximum neu laden. Im Startlog die effektiven Größen `n_batch` und `n_ubatch` prüfen.
3. Je Lauf einen kurzen neuen Chat und eine Folgefrage testen. Für die Zeitmessung denselben längeren Text in einem frischen Kontext verwenden. `Q4R_REQUEST cached=0` für kalten Prefill prüfen. Wiederverwendete Präfixe getrennt auswerten. Auch Antwortinhalt und Ende der Ausgabe kontrollieren.

## Muse Glimmer 1.5

| Lauf | In Studio | Nachweis im selben Serverprozess |
| --- | --- | --- |
| G0 | Original `Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` unverändert, Spekulation aus. Dieselben Einstellungen wie beim funktionierenden Vulkan-Lauf. | Vokabular, Tensoren und Kontext laden. `Q4R_GRAPH35 family=muse draft=0`, Antwort und Folgefrage plausibel, `drafted=0`, `verifies=0`. |
| G2 | Dasselbe Ziel und `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`. Nur DFlash wählen. Dieselbe zulässige Draftgrenze wie bei Vulkan verwenden. | `Q4R_MUSE35 ... admitted=1`, `Q4R_MUSE36 ... required=1 active=1`, `Q4R_MUSE35 block_rows` größer null. Für die Antwort `Q4R_ROUND36 source=dflash2` sowie `Q4R_REQUEST` mit `drafted>0` und `verifies>0`. |

Für den Assistenten akzeptiert die Engine die Schreibweisen `draft-dflash` und `draft-dflash2`. Entscheidend ist, welche Option und welche Datei Studio an den Server übergibt. Der 16er-Modellblock enthält den Anker. Falls die Oberfläche **Vorschläge** zählt, liegen 1 bis 15 im zulässigen Bereich. Bei einer Einstellung für die **Blockgröße** den Anker mitzählen. Die gesamte konfigurierte Breite muss in eine physische Draft-Charge passen. `borrowed=1` zeigt den schnellen Weg für zusammenhängende Textzeilen. Bei `borrowed=0` bleibt der Kopierpfad verfügbar.

Wenn G0 abbricht, den ersten Fehler samt unmittelbar vorausgehender Ladephase sichern. Bei `unknown pre-tokenizer type: 'inkling2'` auch den gewählten Engine-Ordner kontrollieren. GGUF nicht umbenennen oder bearbeiten. Wenn nur G2 scheitert, G0 beibehalten und Startoptionen, Assistenten-Metadaten, erste Fehlermeldung und gegebenenfalls die Abschlusszähler sichern. Eine normale Antwort allein belegt keine Spekulation.

Nach dem Kurztest mit 2K und 8K frischen Tokens fortsetzen. Fälle knapp unter und über 2.048 Tokens trennen. Gegen Stock jeweils G0 mit G0 und G2 mit G2 vergleichen. Die bisher berichteten rund 380 tok/s Prefill und 30 tok/s Ausgabe sind Orientierung für den dortigen Vulkan-Lauf.

## Mistral Nano

Nano MXFP4 MoE wie in Test35 mit beiden Teilen im selben Ordner, K und V auf **F16**, Batch **2.048**, physischer Batch **2.048**. Für N3 und N4 nur das eingebaute MTP wählen. Kein externes Draftmodell und kein zusätzliches N-Gramm-Verfahren. Die adaptive Wahl läuft in der Engine, sobald MTP aktiv ist und die Prüfungen erfüllt sind.

| Lauf | Einstellung | Auswertung |
| --- | --- | --- |
| N0 | Spekulation aus | Referenz, `drafted=0`, `verifies=0`. |
| N3 | MTP, Minimum 0, Maximum 3 | `Q4R_FAMILY33 family=nano matched=1 embedded=1`. Bei kurzem Auto `Q4R_AUTO35 ... eligible=1 effective=3`, `Q4R_NANO36 bound=0 learn=1`. Bei 3 ist keine Sonderfreigabe nötig. |
| N4 | MTP, Minimum 0, Maximum 4 | Bei `requested=4 initialized=4 effective=3 wide=0` jetzt `bound=1 learn=1` erwarten. Bei `wide=1` ist der breite Regler aktiv. Nur eine gemessene Breite 4 belegt vier tatsächliche Vorschläge. |

Für beide MTP-Läufe die Werte von `Q4R_GATE32` für `rate`, `fit`, `lookup` und `proposal` prüfen. `lookup=1` bedeutet Freigabe. Erst `Q4R_ROUND36 source=lookup` belegt eine geprüfte Übernahme aus der Historie. Alle `Q4R_TOTAL36`, `Q4R_RESULT32` und `Q4R_REQUEST` pro Antwort zusammenhalten. Ein ungewollter Rückfall auf `n_ubatch=512` macht den Prefill-Vergleich mit 2.048 unbrauchbar.

## Vergleich und Rückweg

Die erste Serie dient der Funktionsprüfung. Für Geschwindigkeitsaussagen einen Warmlauf und mindestens drei abwechselnde Paare mit gleichem Energieprofil ausführen. Kurze Folgefragen, kalte 8–10K-Texte und stark wiederholende Texte getrennt betrachten. Median und Streuung für Prefill, Zeit bis zum ersten sichtbaren Token, Ausgaberate und gesamte Antwortzeit berichten. Einen Abbruch mit anschließender neuer Anfrage mitprüfen.

Für die Auswertung genügen bereinigte Start- und Zählerzeilen je Prozess, die wirksamen Ladeparameter und der erste Fehler. Keine Chattexte, Bilder, privaten Pfade oder Zugangsdaten ins Repository übernehmen. Bei einer Regression in Studio wieder [Test35 für Nano](TEST35_STUDIO.md) oder die funktionierende Stock-Engine für Muse wählen.
