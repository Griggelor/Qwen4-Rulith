# Test65 · BF16 für den Bildpfad von Nano

23.12.2026 · Aufbau aus Test64 mit unverändertem Server und neuen Bibliotheken für Pixtral und HIP. [Quelländerung](../verification/test65/vision.py) · [Windows-Bau](../.github/workflows/test65-host.yml)

[Erster Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51447735939) vor der Kompilierung abgebrochen. Der Importpfad zum bestehenden Bauwerkzeug ist an die neue Verzeichnistiefe angepasst.

[Zweiter Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51448276512) beim Kompilieren wegen einer Kollision mit dem Windows-Makro `small` gestoppt. Bezeichner umbenannt. Die lokale C++-Prüfung mit simulierter BLAS-Übergabe und die drei Auswertertests bestehen.

1. Die ursprünglichen Quellen und die Änderungen bis Test64 sind fixiert. Der lokale Probelauf für die Quelländerung ist bestanden. Windows-Bau, HTTP-Prüfung, Paket und GPU stehen aus.
2. Alle Bildmatrixprodukte einschließlich Patch-Projektion, KQ, V, FFN, Merger und Adapter erhalten BF16-Operanden und FP32-Akkumulation. Die explizite Markierung gilt nur in diesem Bildgraphen. Norm, Softmax, Residuen und die Schnittstelle zum Sprachmodell bleiben in FP32. Bei der separaten Attention kann mehr temporärer Speicher anfallen. Die Flash Attention des Sprachmodells bleibt erhalten.
3. Native BF16-Matrizen werden direkt geladen, F16-Matrizen beim Einlesen umgerechnet. Das gewinnt keine schon verlorene Präzision zurück. Die Originaldatei bleibt unverändert. Q4R_PIXTRAL65=0 dient zum Entwicklervergleich mit dem bisherigen Graphen.
