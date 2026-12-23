# Test64 · Nano Complete für Strix Halo

[Start](START_HERE.md) · [Prüfsumme](PORTABLE.md) · [Roadmap](ROADMAP.md) · [Stand der 49 Arbeitspakete beim Einstieg](COVERAGE63R6.md)

## Warum diese Änderungen

Beim [letzten bestätigten Bildchat](FIELD63R5.md) liefen die ersten beiden Bilder auf der GPU. Beim dritten Bild entdeckte der Server eine ungültige Zeile. Die CPU rettete das Bild in 24,441 Sekunden und berechnete die sechs weiteren Bilder derselben Anfrage in 110,143 Sekunden. Das ist der gemessene Aufwand des Vorgängers. Der Gewinn auf der Radeon bleibt offen.

Test64 übernimmt [die gezielte F32-Projektion](TEST63R6.md) für die letzte Pixtral-Abwärtsmatrix, die Zahlenprüfung vor dem Ziel, den CPU-Ersatz, die Übergabeprüfung und die Sperre alter unbestätigter Slotdateien. PP62, INDEX63, GATHER63 und die bisherigen Diagnoseoptionen bleiben enthalten. Die tatsächliche Ausführung hängt von Modell, Backend und Form ab. Sampling, Kontextgrenze, Gewichte und KV-Typen bleiben gleich.

## Eingriffe im Server

| Bereich | Verhalten im Testpaket | Grenze |
|---|---|---|
| P5 · Bilder | Nach erfolgreich ersetzter fehlerhafter GPU-Projektion erhält die GPU beim nächsten neuen Bildblock derselben Anfrage eine weitere Chance. Der CPU-Kontext bleibt für einen zweiten Fehler verfügbar. | Höchstens eine Rückkehr je Anfrage. Kein Neuversuch nach Backend-Fehlercode, bei fehlendem Puffer oder im Vergleichsmodus. Scheitert auch die CPU, bricht der Server vor der Übergabe ab. |
| D0/Z1 · Getrennter Kopf | Bei passendem Nano-Paar mit separatem Q8_0-Kopf darf der reine MTP-Pfad die zusätzliche Textkopie auslassen. Der Server kann auch eine redundante Samplerkopie sparen. | Ein Slot, höchstens drei Vorschläge, keine konkurrierende Methode. Die neue Textabkürzung schließt Medien und Replay aus. Die Samplerkopie bleibt für Replay, unklare Rücknahme und zu kurze Rücknahmetiefe erhalten. Die vollständige Zielprüfung bleibt aktiv. |
| R1/R3 · Wiederholungen | Ein lokaler Index mit 4.096 Einträgen vergleicht die letzten acht bestätigten Ausgabetokens mit bis zu vier zuletzt beobachteten Fortsetzungen. Er zählt auch Wiederholungen und kurze Wechselmuster. | Beobachtung ohne Vorschläge. Kein Zugriff auf alte Prompts, kein Export von Token-IDs. Kollisionen ersetzen Einträge. Zurücksetzen unter anderem an Kontrolltokens, bei Replay und am Anfrageende. Freitextgrenzen in Templates bleiben eine offene Aufgabe. |
| A0 · Eingabegröße | Die lokale Anfragenummer verbindet HTTP-Größe, Nachrichten, Werkzeugergebnisse mit String-Inhalt, gerenderten Prompt, Tokenisierung, Medienanteil und tatsächliche Kapazität. | Byte- und Tokenzahlen getrennt lesen. Die Engine kürzt nichts. Felder zu Einzelmeldungen gelten für die Chat-Route mit ursprünglichem Nachrichtenobjekt. |
| A1/A2/P0 · Kosten | Textblöcke einschließlich kurzer Reste liefern Positionen und Prüfzeiten. Der Auswerter verbindet Ziel, Hidden-Prüfung und MTP-Nachführung. Er weist die gemessenen Speicherreserven separat aus. | Hostzeiten enthalten mögliche Wartezeit. Das Zeitfenster eines Blocks enthält weder Tokenisierung noch alle Arbeiten bis zum ersten sichtbaren Token. |
| E0/I4/R0 · Zuordnung | GPU-Stichproben nach Rolle, Produktform und Expertenbelegung. Planungsgründe für direkten Gather und tatsächlich beobachtete Dispatches werden getrennt gezählt. | Stichproben belegen keine vollständige Abdeckung. Replay, inkonsistente Runden und abgebrochene Anfragen fließen nicht in die ausgewählten MTP-Fenster ein. |

## Kontrollen

Der reguläre Studio-Start braucht keine Schalter. Für isolierte Entwicklervergleiche setzt `Q4R_TEST64=0` die neuen Eingriffe aus. Einzelne Gegenproben sind `Q4R_REENTER64=0`, `Q4R_SPLIT_FAST64=0` und `Q4R_BANK64=0`. Bestehende explizite Einstellungen bleiben wirksam. Die adaptive Breite für den getrennten Kopf bleibt ein gesonderter Versuch. Die bisherige Freigabe über `Q4R_SPLIT_WIDTH63R6=1` verlangt weiterhin alle Profil- und Rücknahmebedingungen. Eine dynamische Wahl beeinflusst die Folge der Zufallsziehungen und braucht einen eigenen Vergleich.

[Serveränderungen](../verification/test64/stage64.py) · [Index und Rückkehrzustand](../verification/test64/nano64.h) · [Windows-Bau](../.github/workflows/test64-server.yml) · [Paketprüfung](../.github/workflows/test64.yml) · [CPU-Prüfungen](../.github/workflows/test64-cpu.yml)

## Auswertung im Entwicklungszweig

Für eine lokale Auswertung genau eines Serverprozesses genügt Python 3 mit Standardbibliothek im Repository. Für den Studio-Test ist dieser Schritt optional.

```powershell
py -3 verification/test64/field.py PRIVATE_SERVERLOG
```

Der [Auswerter](../verification/test64/field.py) gibt Zahlen und feste Kategorien aus. Ein nicht vollständiger Prozess kann Teildiagnosen liefern. `server.status=INCOMPLETE` verhindert eine belastbare Zuordnung der Gesamtraten. Bei vollständigen Daten bleibt der einzelne Lauf unqualifiziert. Das erste Token jeder Antwort zählt nur zur Eingabephase. Für den Vergleich die Summe der Folgetokens durch die Summe der Generierungszeiten teilen. Die Zeit von Draft bis Verifikation ist kürzer als die gesamte Runde und ersetzt diese Rechnung nicht.

Für die alte Bildfolge prüft `vision.gpu_sequence` die Reihenfolge der zehn Übernahmen mit 7.108 Positionen. `third_input_overflow` zeigt, ob die dritte Eingabe wieder den kritischen Wertebereich erreicht. `projection.rescues` zählt gerettete GPU-Blöcke und `return_ok` die erfolgreiche Rückkehr. Die inhaltliche Antwort bleibt separat zu prüfen. Rohlogs können private Daten enthalten.

## Nächste Abnahme

1. Bildlauf mit unverändertem Modell, Q8_0-Kopf, Projektor und Verlauf. Abbruch, Schleife, fehlende Übergabe oder falsche Bildantwort zuerst untersuchen.
2. Kosten von Textblöcken derselben Länge nach Starttiefe vergleichen. Ein kalter Textlauf braucht exakt 131.072 frische Positionen ohne Wiederherstellung und mindestens 512 generierte Tokens. Bild- und Warmfälle separat halten.
3. Breiten 0 bis 3 gegen serielles Decoding, Rewind und Bildübergänge mit echtem Kopf vergleichen. Bei gleicher Ausbeute wie im langen R5-Verlauf müsste Breite zwei unter 64,04 ms pro Runde bleiben. Das ist eine Prüfschwelle.
4. Erst mit Gerätebelegen eine neue Aufteilung der letzten Prefill-Blöcke, reduzierte Kopfberechnungen, Expertenkernel oder gemischte Vorschlagsketten aktivieren. DFlash2 benötigt zusätzlich die vollständigen Gewichte und einen geprüften Zustandsvertrag. Flash Next und Direct Read bleiben Regressionstests.
