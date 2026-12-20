# Test40 · Muse Glimmer 1.5 und Mistral Nano

Der neue Windows-Kandidat für Unsloth Studio auf gfx1151 enthält nur die HIP-Engine. Test39 bleibt als [Vergleich und Rückweg](TEST39_STUDIO.md) erhalten. Für weitere Modelle ist keine aktive Entwicklung vorgesehen.

## Umsetzung

1. [Muse](TEST40_MUSE.md) hat Vorrang. Zwei benachbarte Projektionen können dieselbe quantisierte Eingabe verwenden. Die Auswahl der Kachelbreite und die [direkte Quantisierung nach SwiGLU](TEST40_DOWN.md) lassen sich getrennt prüfen.
2. [Nano](TEST40_EXPERTS.md) erhält alternative MXFP4-Expertenpfade, [gemeinsame Sortierung](TEST40_ROUTES.md) und einen getrennten Versuch für [drei aufeinanderfolgende Zustandsupdates](TEST40_GDP.md).
3. Für beide Modelle vergleicht der Server Textpräfixe blockweise und prüft auf Tokenebene exakt bis zur ersten Abweichung. Der bisherige Cache bleibt für die Wiederverwendung maßgeblich. Eine [TLAR-Schattenmessung](TEST40_TLAR.md) wertet Vorschläge gegen bestätigte Ausgabetoken aus. Sie verändert weder Sampling noch Verifikation.

## Prüfstand

Der [Windows-Build](../.github/workflows/test40.yml) prüft den Vorgänger und erstellt HIP, Server und Starter. [Paketprüfung](TEST40_PORTABLE.md). Die 74 Quelldateien des Test39-Manifests wurden bytegenau reproduziert. Der vollständige Test40-Bau steht noch aus. Gerätemessungen und Tests mit echten Gewichten sind offen.
