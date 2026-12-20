# Test45 · Flash Next, Muse und Nano

## 20. Dezember 2026 · Erste Integration

Ausgangspunkt ist Test44 bei `19af365`. Der [Windows-Build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50675455757) liefert die vier unveränderten GGML-Bibliotheken. Die neue Stufe prüft zunächst 96 und anschließend 100 Dateien. Sie baut llama, llama-common, mtmd und den Server aus dem geprüften Quellstand neu. Die Laufzeitumgebung inklusive Starter stammt aus dem geprüften Test43-Paket. Die alten Bauvorschriften bleiben unverändert.

Der experimentelle Modus `Q4R_REALTIME45=1` steuert pro Textanfrage die Auswahl und Vorschlagslänge anhand der Zeit je ausgegebenem Token. Ein Slot, passender Drafter und Zielverifikation sind erforderlich. Im Testpaket ist die Steuerung für passende Anfragen automatisch aktiv. Mit `Q4R_REALTIME45=0` bleibt der vorherige Einzelpfad als Kontrolle verfügbar. `Q4R_ADVANCED45=0` deaktiviert die neuen Wörterbuchverfahren. `Q4R_SHADOW32=1` misst Suchtreffer ohne ihre Verwendung. `Q4R_PREFILL45_BUFFER=1` erprobt wiederverwendbaren Speicher für den DFlash-Prefill.

| Ziel | Pfade |
| --- | --- |
| Flash Next | MTP, [DFlash2 mit Stream-Mittel](FLASH45.md), [experimentelle Kombination](DUAL45.md) |
| Muse Glimmer 1.5 | Eigener DFlash2-Vertrag, Wörterbuch und Entfernungsstatistik |
| Mistral Nano | MTP und Wörterbuch. Kein fremder DFlash2-Kopf |

[Steuerung](POLICY45.md) · [Wörterbuch](ADVANCED45.md) · [Prefill](PREFILL45.md) · [Paketprüfung](PORTABLE45.md)

Lokale Quellprüfung, Syntax, Flash-Zulassungsfälle und Dual-Vertragsprüfung PASS. Die [erste CPU-Integration](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50682271927) bestand den Muse-Vergleich. Die aktualisierte Integration wird erneut geprüft. GPU, Studio und echte Modelle NOT_RUN. Keine Aussage über Beschleunigung.
