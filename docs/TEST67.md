# Test67 · Nano, Strix Halo und separater Q8_0-Kopf

Basis ist das [geprüfte Test66-Paket](../verification/test66/complete.json). Die [49 Arbeitspakete](NANO_BACKLOG63.md) bleiben einzeln abnahmepflichtig. Das neue [HIP-Rezept](../verification/test67/hip67.py) prüft zuerst den vollständigen Test65-Bildstand. Es exportiert ausschließlich das Backend. Die Bildbibliothek und Modellgewichte bleiben unverändert.

Der HIP-Versuch umfasst D1–D3 und H0 für einen getrennten Draft-Kopf, E1/E2 für gemeinsame Experten, P1/P2 für die langen Textmatrizen, G1 für die drei kurzen GDP-Produkte und I2/I3 für die exakte Auswahl von 2.048 Positionen. Der Parallelversuch bei GDP startet unabhängige Projektionen auf zwei Streams. Die vorgezogene Berechnung von Router und Latent-down bleibt gesondert zu prüfen. Die neuen HIP-Wege sind bis zur numerischen Abnahme auf gfx1151 einzeln zuschaltbar. Die Geräteabnahme und Zeitmessung haben den Status NOT_RUN.

## Abgleich der acht Arbeitsbereiche

| Bereich | In Test67 enthalten | Offener Nachweis oder Restarbeit |
|---|---|---|
| 1 · D1–D3, H0 | [MTP-Kopf](../verification/test67/GPU_HEAD67.md) mit vollständigem Q8_0-Kernel, ein- oder zweibittiger Vorauswahl, 2.048 exakt nachgerechneten Zeilen und Vergleichsmodus. | Der D2-Transport zum Host ist weiterhin dicht. 1.536-Spalten-Vergleich, andere Kandidatenzahlen und echter Gewinn nach Sampling offen. |
| 2 · E0–E2 | [Experten](../verification/test67/GPU_EXPERTS67.md) teilen die MXFP4-Dekodierung bei W1/W2. W2 prüft gemeinsam unbesetzte Q8_1-Gruppen. Histogramme und Produktintervalle sind auswertbar. | Echte Maskenhistogramme, Verkehr und Bitgleichheit auf der Radeon. |
| 3 · P1–P3 | Gemeinsames QKV-Raster, kurze und volle W2-Warteschlangen mit den vorhandenen W1-Deskriptoren, [Planer](../verification/test67/DEVICE67.md) mit getrennten Zeiten für letzte und vorletzte Blöcke. | Keine neue Maximalgröße. P3 braucht ein lokales Messprofil. Übernahme erst nach Folgezustandsprüfung. |
| 4 · L2, R2 | [Mischkette](../verification/test67/mix67.md) aus einem oder zwei MTP-Tokens und passendem Wörterbuchende innerhalb einer Zielprüfung. Direkte Kopie bleibt vorrangig. | Nutzen im echten kurzen Chat, Denkphase, Werkzeugverlauf und Medienwechsel. |
| 5 · G1–G2 | Einmalige Q8_1-Konvertierung und direkte GDP-Ausgabe, optional parallele Q/V- und K-Produkte. Getrennter [G2-Prototyp](../verification/test67/early67.h) für die frühere Router- und Latent-Berechnung. | G2 ist auf der CPU getestet. Keine vorgezogene Routerarbeit im Live-Graph. Faltung, Snapshots, Replay und effektive Wartezeit offen. |
| 6 · I2–I3 | [Exakte Zweiteilung](../verification/test67/index67.cuh) oberhalb von 131.072, stabile Gleichstände und konservative Untergrenze innerhalb derselben Zeile. | Attention-Folgewerte, Kosten der Zusammenführung und Registerauslagerungen. Keine Wiederverwendung alter Scores. |
| 7 · R1, R3, R5 | Bestätigte Fortsetzungen, optionale verworfene Kandidaten, Beobachtung von Wiederholungen und Formatzyklen, lokale Kostensteuerung und [Auswertung](../verification/test67/costs67.py) nach Quelle und Kontext. | Validierte Zahlenschritte und ein produktiver Regler über sämtliche Quellen einschließlich AR und DFlash bleiben offen. |
| 8 · F0–F2 | [Offline-Referenz](../verification/test67/f0_67/README.md) für TensorFold Nano DFlash-2 mit Eingangsprüfung, Merkmalsauswahl, fünf Schichten, 16 Positionen und KV-Grenzfällen. | Synthetische Gewichte. Echte Gewichte, Tokenizerpaar, Live-Aufzeichnung, HIP und vollständige Rücknahme fehlen. |

[Geräteprotokoll und statische Registeranalyse](../verification/test67/DEVICE67.md) · [CPU-Prüfungen](../verification/test67/cpu.sh) · [Auswerter für Kernelvergleiche](../verification/test67/gpu_report67.py) · [Wörterbuch und Mischketten](../verification/test67/field67_mix.py)

Die [erste isolierte Probe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51550950449) und der [Bau vor der Breitenkorrektur](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51551524187) zeigten funktionierende direkte Kopien, aber keine Suche hinter MTP. Der Server konnte beispielsweise 62 verbleibende Tokens melden, obwohl der MTP-Kopf höchstens drei entwirft. Der Code prüft nun in beiden Bibliotheken die effektive Breite. Die alte Prüfung scheitert als Negativkontrolle im [Bindungstest](../verification/test67/test_mix67_bindings.py).
