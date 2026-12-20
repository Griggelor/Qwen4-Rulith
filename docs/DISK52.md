# Test52 · Persistente Präfixzustände

`Q4R_DISK52=1` und `Q4R_DISK52_DIR=<absoluter lokaler Ordner>` schalten den Versuch ausdrücklich ein. Der Ordner muss bereits existieren und soll nur diesem Server gehören. Ohne beide Angaben bleibt das bisherige Verhalten erhalten. `Q4R_PROFILE=0`, `Q4R_COMPAT45=1` und `Q4R_BRANCH52=1` schalten diesen Pfad ab. Der vorhandene STRIX-Disk-Cache und Test52 laufen nicht gleichzeitig.

Unterstützt werden ein Slot, eine einzelne nicht gesplittete GGUF-Datei, CPU oder genau ein ROCm-Gerät sowie `--fit off` ohne Context-Shift. Anfragen müssen zustandsbehaftete Text-Completions mit Prompt-Cache sein. Draft- und spekulative Verfahren, Medien, LoRA, Control-Vektoren, Metadaten-Overrides und Cache-Reuse-Verschiebungen sind ausgeschlossen. Nicht passende Konfigurationen und Anfragen verwenden den üblichen Pfad. Die Option verändert keine Servereinstellungen.

An bereits ausgewerteten Grenzen von 2.048 Tokens wird ein vollständiger unabhängiger Sequenzzustand gespeichert, keine partielle Rückspulsicherung. Ein späterer Prozess sucht nur nach einem exakt passenden Tokenpräfix, das länger als sein vorhandener Präfix ist. Mindestens ein Token bleibt für frische Logits auszuwerten. Das Dateiformat prüft Schlüssel, Länge und SHA-256-Prüfsumme vor dem Wiederherstellen. Bei fehlenden, beschädigten oder nicht ladbaren Daten berechnet der Server den Prompt erneut.

Die Identität umfasst den Inhalt der Modelldatei, das laufende Programm, Build- und Gerätemerkmale und die vollständige Kommandozeile. Unter Windows prüft der Server die Herkunft der geladenen Kernbibliotheken und bindet alle DLLs des Engine-Ordners sowie die vorhandenen Kernelpakete ein. Die relevanten Engine- und Backend-Umgebungsvariablen werden in fester Reihenfolge gehasht. Flüchtige Windows-Hilfsmodule und die Reihenfolge der Prozessumgebung beeinflussen den Schlüssel nicht. Modellgröße und Änderungszeit werden zusätzlich während der Laufzeit überwacht. Dadurch verhindern bereits andere Ports, Pfade oder Einstellungen eine Wiederverwendung. Das Hashen großer Modelldateien und Bibliotheken kostet beim ersten geeigneten Prompt Zeit und Lesezugriffe. Änderungen der Modelldatei während des Ladens oder des Betriebs sind nicht unterstützt.

Pro Datei sind höchstens 1 GiB und insgesamt 4 GiB zugelassen. Bei Platzbedarf werden die ältesten eigenen Einträge entfernt. Eine Betriebssystemsperre erlaubt jeweils nur einem Prozess die Nutzung des Ordners. Ein zweiter Prozess fällt auf den normalen Pfad zurück. Dateien werden über temporäre Dateien und Umbenennen veröffentlicht. Die Dateien enthalten Promptzustände und sind entsprechend vertraulich zu behandeln. Die Begrenzung betrifft nur Test52-Dateien, nicht andere Dateien im Ordner.

Die synthetische Paketprüfung startet den Server mehrfach mit demselben Port und derselben Umgebung, prüft das Speichern bei 2.048 Tokens, Wiederverwendung nach Neustart, eine geänderte Fortsetzung gegen kalte Berechnung und den Rückfall nach Beschädigung. Zusätzlich werden eine Änderung innerhalb des Präfixes, die Löschung der Dateien, der Prozessabbruch nach der ersten gestreamten Antwort und ein weiterer Neustart kontrolliert. Für die Entwicklung gilt folgender Aufruf.

```text
python -u verification/test38/fixture.py verification/test52/disk.py ABSOLUTER_PFAD_ZUM_SERVER
```

Der Test verwendet CPU und `--fit off`. Er belegt keine ROCm-Leistung oder allgemeine Leistungssteigerung. Vollständige Zustände können große Dateien erzeugen. Das Speichern erfolgt synchron und kann die Promptverarbeitung verlangsamen.
