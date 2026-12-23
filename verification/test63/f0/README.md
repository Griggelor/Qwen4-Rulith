# F0 · Nano DFlash2

[Öffentlicher Modellstand](https://huggingface.co/TensorFold/NemoChonk-Nano-95B-A7B-DFlash2/tree/58774b4a72a121a0ed1dfdb33de1504649b11a3f) · [Referenz für den Abgleich](https://github.com/ashhart/TensorFold/blob/2e284b6f843d9a2ccf9af8be1b7bb5c2e6ae1749/engines/vulkan_tf/src/nemochonk_dflash2_weights.zig) · [Abruf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51319241185).

Der Abruf hat die öffentliche Revision aufgelöst, Konfiguration und LFS-Metadaten gelesen und den Header aus einem begrenzten 64-KiB-Bereich extrahiert. Nur Strukturinformationen sind gespeichert. Der LFS-Wert ist eine Sollvorgabe des Anbieters. Der komplette Inhalt wurde nicht heruntergeladen oder gehasht.

`python verification/test63/f0/check.py` vergleicht 81 BF16-Tensoren, Formen, lückenlose Bereiche, 921.720.064 Parameter, 1.843.440.128 Nutzbytes und 8.880 Byte Präfix und Header. Zielschichten 0, 10, 19, 29, 39, 16 Positionen, Selektor 256/32. Vier lokale Attention-Schichten und eine volle. Mit zwei optionalen privaten Dateiangaben für config.json und model.safetensors prüft Python ab 3.11 zusätzlich beide lokalen Hashwerte. Kein Modellcode wird importiert.

**BLOCKED** für Auslieferung von Gewichten und aktiven Loader. Karteneintrag „other“, Tokenizer, Ziellesepunkte, Zahlenparität, Zustandsführung, Speicherreserve und Laufzeit sind gesondert zu klären. Der Header allein beantwortet diese Fragen nicht.
