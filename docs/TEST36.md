# Test36 · Muse Glimmer 1.5 und Mistral Nano

19. Dezember 2026 · [Ausgangsdaten](TEST35_RESULTS.md) · [Plan und Prüfkriterien](TEST36_PLAN.md) · [Windows-Workflow](../.github/workflows/test36.yml) · [Stand](STATUS.md)

Der Kandidat baut auf dem vollständigen Test35-Paket auf. Windows-Export, synthetische Serverläufe und erneute Geräteprüfung stehen noch aus.

- **Muse** erhält den [inkling2-Zweig](https://github.com/ggml-org/llama.cpp/blob/f863e4313525bee97d44bd79749cb347f129d511/src/llama-vocab.cpp#L3017) mit Metadatenvorrang. Der DFlash-2-Pfad prüft den Assistenten, die physische Blockkapazität und die Kandidaten. Explizit angefordertes Muse-DFlash muss initialisiert sein. Die Kopie der Textgeschichte entfällt beim reinen, geprüften Treiber. Der CPU-Selektor kann am erlaubten Präfix stoppen.
- **Nano** prüft kurze Auto-Runden auch bei initialisiertem Maximum 4. Historie, Vorschläge und Lookup bleiben an die tatsächlichen Grenzen gebunden. Der Regler prüft die Tiefen 2, 1, 3 früher. Ein zweiter Kandidat für dieselbe Endsequenz kann eine längere Übereinstimmung liefern. Im Graphen schließen sich geteilte und kompakte Attention aus. Für reine Cache-Schreibvorgänge wird kein Ausgabekopf aufgebaut.
- **Nachweis** über [Quellpatch](../research/test36/engine.patch), [Rundenzähler](../research/test36/round36.h), [Hosttests](../verification/test36/replay.py), [BPE-Prüfungen](../verification/test36/inkling.py) und [synthetisches Modellpaar](../verification/test36/muse_pair.py). Das Auslieferungspaket muss das kleine Paar ablehnen. Ein getrennt kompiliertes Testmodul darf ausschließlich im isolierten Prüfverzeichnis die synthetischen Dimensionen zulassen.
