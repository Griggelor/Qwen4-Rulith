# Einstieg · Test59 in Vorbereitung

Dieses Arbeitsverzeichnis enthält die [neue Speicherprüfung und die Gufo-Auswertung](VRAM59.md). [Quellstand](https://github.com/Griggelor/Qwen4-Rulith/commit/1d6f462bf70b4a23805bdb024216691e25626c95) · [Prüflauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50870718625) · [Roadmap](ROADMAP.md). Test58 bleibt das letzte vollständige Studio-Paket. Die Anleitung und der Download unten beziehen sich auf Test58.

## Test58

**[Studio-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218745/artifacts/17461365759)** · [Arbeitszweig](https://github.com/Griggelor/Qwen4-Rulith/tree/test58-nano-guard) · [Bedienung und Schalter](BUILD58.md) · [Prüfsummen](PORTABLE.md) · [Status](STATUS.md) · [Roadmap](ROADMAP.md)

Ziel ist eine portable HIP-Engine für Muse Glimmer 1.5, Mistral Nano und Flash Next in Unsloth Studio. Sie soll große Kontexte korrekt verarbeiten, die erste Ausgabe beschleunigen und die Zeit pro Ausgabetoken senken. Der Zielsampler prüft die Vorschläge. Antwortqualität, Kontextverhalten und Quantisierung bleiben eigene Prüfkriterien.

Windows x64, Strix Halo gfx1151, Rulith 0.10.0, Engine `e71cd5c6`, ROCm `10.2.0a20260925`. Das Paket enthält die Laufzeit und den Studio-Launcher. Beide ZIPs entpacken. In Studio `hip` wählen, `.kpack` daneben lassen. Modelle und bisherige Installation beibehalten.

## Erste Geräteserie

1. **Nano** am zurückgespulten Werkzeugergebnis im großen Chat testen. Auf normale Antwort, Schutzlimit oder erneute Wiederholung sowie eine kurze Folgefrage achten. Die lange Variante mit aktivem Bildprojektor separat prüfen.
2. **Flash Next** mit offenem Seed, einem Slot und den bisherigen Einstellungen erst im Text, dann mit gleicher Bildhistorie und wieder mit Text testen. Beide Speicherberichte und tatsächliche Drafter-Aktivität festhalten.
3. **Muse** mit identischem DFlash2 und kaltem Prefill vergleichen. Die lange Antwort für die Breiten- und Pausenauswertung verwenden. Keine zusätzliche Synchronisation im normalen Lauf.

Der [HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218745), die [Archivprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50854558910) und der [Paketvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50854889675) sind abgeschlossen. Die synthetischen Kontrollen liefern keinen Geschwindigkeitsnachweis für die echten Modelle. Bisher liegen [Gerätedaten für Test57](FIELD57.md) vor.

[Entwicklungsregeln](../AGENTS.md) · [Ausgangsstand](BASELINE.md) · [Messprotokoll](BENCHMARK_PROTOCOL.md) · [Reproduktion](../verification/analysis58/README.md)
