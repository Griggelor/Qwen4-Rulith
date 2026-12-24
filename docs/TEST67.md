# Test67 · Nano, Strix Halo und separater Q8_0-Kopf

Basis ist das [geprüfte Test66-Paket](../verification/test66/complete.json). Die [49 Arbeitspakete](NANO_BACKLOG63.md) bleiben einzeln abnahmepflichtig. Das neue [HIP-Rezept](../verification/test67/hip67.py) prüft zuerst den vollständigen Test65-Bildstand. Es exportiert ausschließlich das Backend. Die Bildbibliothek und Modellgewichte bleiben unverändert.

Der HIP-Versuch umfasst D1–D3 und H0 für einen getrennten Draft-Kopf, E1/E2 für gemeinsame Experten, P1/P2 für die langen Textmatrizen, G1 für die drei kurzen GDP-Produkte und I2/I3 für die exakte Auswahl von 2.048 Positionen. Der Parallelversuch bei GDP startet unabhängige Projektionen auf zwei Streams. Die vorgezogene Berechnung von Router und Latent-down bleibt gesondert zu prüfen. Die neuen HIP-Wege sind bis zur numerischen Abnahme auf gfx1151 einzeln zuschaltbar. Die Geräteabnahme und Zeitmessung haben den Status NOT_RUN.
