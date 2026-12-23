# Einstieg · Test62

**Nächste Arbeit ab 23.12.2026** auf Basis von Test62-Nano-PP. Mit [A0–A2 einschließlich R0, D0 und I0](NANO_BACKLOG63.md) beginnen. Als ersten Versuch MTP mit einem passenden Textrest ergänzen (R2). [Basalt, TensorFold und gemeinsame Verifikation](NANO_MULTISTEP63.md) · [CPU-Gegenproben](NANO_LAB63.md). [Quellvergleich und Zeitbudget](NANO_TRACE63.md) · [CPU-Prüfungen](NANO_PROOFS63.md) · [Flash Next](FLASH_PP63.md) · [Roadmap](ROADMAP.md). Kein Test63-Paket. Die Anleitung unten beschreibt die vorhandenen Nano-Varianten.

Gufo ist nach **[OwnGufo](https://github.com/Griggelor/OwnGufo/tree/studio/integrations/stock-studio)** umgezogen. [Windows-Pakete](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/PORTABLE.md) · [Roadmap](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/ROADMAP.md) · [Prüfstand](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/STATUS.md). Rulith Test62 bleibt als Vergleich verfügbar. [Vorliegender Nano-Plan](ROADMAP.md#nano-in-rulith-beschleunigen).

[Test62-Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033583134/artifacts/17539355867) · [Test62-Nano-PP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040670955/artifacts/17538064183) · [Test62-Nano-MTP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040670955/artifacts/17539318519)

1. Zunächst Test62-Studio als Vergleich laden. Die beiden ZIP-Ebenen jeweils in einen neuen Ordner entpacken. In Unsloth Studio `hip` auswählen und `.kpack` daneben belassen. Keine Laufzeitdateien austauschen.
2. Im letzten Serverprozess `Q4R_TEST62 build=d66da40f357372ab1dc7035424cfee2b59e15047` und `enabled=1` prüfen. Erst ein kurzer Kontrolllauf, anschließend denselben langen Chat aus einem frisch gestarteten Server laden.
3. Nano-PP mit gleicher Konfiguration separat testen. `Q4R_NANO_PREFILL62 dispatch=1` belegt den ersten Aufruf des gruppierten HIP-Pfads. Anschließend wieder Standard und dann Nano-MTP prüfen. Bei MTP `Q4R_NANO62` mit `active=1` und tatsächliche Vorschläge beachten. Beide Varianten sind Experimente.
4. Für die Beurteilung die vollständigen Serverlogs je Prozess getrennt aufbewahren. Gleiche Modellversion, Sampling, Cache, Bilder und Ausgangsstelle sichern. Antworten auf Schleifen und Bildverständnis prüfen. Für Werkzeuge ausschließlich isolierte Tests mit unabhängigem Rücklesen.

[Anwendung und Grenzen](BUILD62.md) · [Prüfsummen](PORTABLE.md) · [Status](STATUS.md) · [Roadmap](ROADMAP.md) · [Prüfnachweise](../verification/test62/engine/README.md) · [Vorherige Referenz](BUILD61.md)

Aktive Entwicklung auf [test62-strix](https://github.com/Griggelor/Qwen4-Rulith/tree/test62-strix). Der native HIP-Bau und die synthetischen Kontrollen sind bestanden. [Erste Messung am Gerät](FIELD62.md) mit neun Bildern und 134.073 frischen Positionen. Nano-PP verkürzt den Aufbau von 208,41 auf 135,24 s und ist der bevorzugte nächste Langchat-Versuch. Geräteparität, gesicherter Aufgabenerfolg und der exakte 130k-Zieltest stehen aus.
