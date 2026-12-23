# Test65 · Nano Vision auf Strix Halo

**Test65 in Arbeit.** [BF16 und FP32](TEST65.md) · Q4_K_XL und Q8_0-MTP bleiben erhalten. Windows-Bau und Gerätetest offen. Bis zur Paketprüfung gilt der folgende Stand.

# Test64 · Nano Complete für Strix Halo

[Test64-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51424375304/artifacts/17702200519) · [Prüfsumme](PORTABLE.md) · [Prüfprotokoll](TEST64.md)

## Ein Test in Unsloth Studio

1. ZIP frisch entpacken. Die bisherige Instanz beenden und in Studio den neuen Ordner `hip` auswählen. `.kpack` bleibt direkt daneben. Bei einer Sicherheitswarnung abbrechen.
2. Nano wie bisher mit dem separaten Q8_0-MTP-Kopf und Bildprojektor laden. Sampling, Kontext und Batch-Einstellungen beibehalten. Keine alten Slots importieren.
3. Im frischen Prozess denselben langen Verlauf mit neun Bildern laden. Danach das bisherige Zusatzbild senden und den beschriebenen Inhalt prüfen. Bei einer Schleife abbrechen. Produktive Schreibtests auslassen.

Die Diagnose läuft automatisch. Der Server trägt die Build-Kennung `789f6c7d`. Der gemeinsame Launcher meldet weiterhin `Q4R_VARIANT63 profile=Complete`. Für Test64 sind `Q4R_TEST64`, `Q4R_LIMIT64` und bei Bildern `Q4R_IMAGE64` relevant. Im alten Feldlauf dauerte allein die CPU-Projektion von Bild 4 bis 9 gut 110 Sekunden. Das Ziel sind zehn vollständige GPU-Übergaben mit korrekter Bildantwort. Eine erfolgreiche CPU-Rettung separat erfassen.

Bei Problemen die Instanz beenden und den bisherigen Engine-Ordner wieder auswählen. [Test63 R5](FIELD63R5.md) bleibt der letzte bestätigte Feldstand. Die frühere Test63-Revision R2 bleibt gesperrt. Private Logs vor Weitergabe prüfen.

[Änderungen und Grenzen](TEST64.md) · [Paketprüfung](PORTABLE.md) · [Status](STATUS.md) · [Roadmap](ROADMAP.md)
