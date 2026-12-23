# Test65 · BF16 für den Bildpfad von Nano

23.12.2026 · Aufbau aus Test64 mit unverändertem Server und neuen Bibliotheken für Pixtral und HIP. [Quelländerung](../verification/test65/vision.py) · [Windows-Bau](../.github/workflows/test65-host.yml)

[Windows-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51448845395) PASS. Alle vier generierten Quelldateien stimmen nach Berücksichtigung des abschließenden Zeilenumbruchs im eingebetteten Header mit den CI-Prüfsummen überein. Alle bisherigen benannten Exporte beider Bibliotheken bleiben erhalten. [Fixierte Module](../verification/test65/host.json). Paketprüfung bestanden.

[Erster Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51447735939) vor der Kompilierung abgebrochen. Der Importpfad zum bestehenden Bauwerkzeug ist an die neue Verzeichnistiefe angepasst.

[Zweiter Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51448276512) beim Kompilieren wegen einer Kollision mit dem Windows-Makro `small` gestoppt. Bezeichner umbenannt. Die lokale C++-Prüfung mit simulierter BLAS-Übergabe und die drei Auswertertests bestehen.

1. Die ursprünglichen Quellen und die Änderungen bis Test64 sind fixiert. Der lokale Probelauf für die Quelländerung ist bestanden. Die echte GPU-Prüfung steht aus.
2. Alle Bildmatrixprodukte einschließlich Patch-Projektion, KQ, V, FFN, Merger und Adapter erhalten BF16-Operanden und FP32-Akkumulation. Die explizite Markierung gilt nur in diesem Bildgraphen. Norm, Softmax, Residuen und die Schnittstelle zum Sprachmodell bleiben in FP32. Bei der separaten Attention kann mehr temporärer Speicher anfallen. Die Flash Attention des Sprachmodells bleibt erhalten.
3. Native BF16-Matrizen werden direkt geladen, F16-Matrizen beim Einlesen umgerechnet. Das gewinnt keine schon verlorene Präzision zurück. Die Originaldatei bleibt unverändert. Q4R_PIXTRAL65=0 dient zum Entwicklervergleich mit dem bisherigen Graphen.

## Numerik und Grenzen

Der konkrete [Messpunkt in Test63](FIELD63R5.md) war eine Matrix mit 6.144 Eingängen, 2.048 Ausgängen und 3.328 Patches. Ein Betrag von 66.650 wird in BF16 zu 66.560 gerundet. Die Rundung verändert den Wert geringfügig, er bleibt endlich. Bei den Matrixprodukten verwendet der [HIP-Code](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/ggml-cuda.cu#L1620-L1631) mit dem BF16-Typ FP32 für die Summe. Der Backend-Code wählt die Ausgabepräzision nach Hardware. An GGML gehen FP32-Tensoren zurück.

Die Standardform ergibt 274 Produkte. Pro Schicht sind es je drei für Query, Key und Value, zwei für die Attention, eines für den Attention-Ausgang und drei für das FFN. Dazu kommen die Patchprojektion, der Merger und zwei Adapter. Die Markierung folgt der Operation im Graphen und hängt weder vom Schichtnamen noch von der Bildgröße ab. Der private Marker in MUL_MAT-Parameter 12 gilt nur für den fixierten GGML-Stand und muss beim nächsten Basiswechsel geprüft werden.

Im [Gufo-Encoder](https://github.com/gufo-org/gufo/blob/531529ddc10830aa821f4043b1c2f8cea1f4651e/src/models/nemochonk_nano/vision/nemochonk_vision_encoder.hip) sind die Matrizeneingänge ebenfalls BF16. Die Laufzeiten sind separat zu messen. Gufo hat eine eigene Attention. Test65 setzt für den Bildpfad auf getrennte BF16-Produkte und FP32-Softmax, um den früheren FP16-Cast von K und V auszuschließen. Bei 3.328 Patches und 16 Köpfen beansprucht allein eine vollständig materialisierte FP32-Scorematrix 676 MiB. Kleinere Batches und die Begrenzung von Bildwerten sind hier nicht vorgesehen.

## Nachweise

- [C++-Prüfung](../verification/test65/contract.py) führt Auswahl, Markierung und HIP-Aufruf mit einer Ersatzfunktion für BLAS aus. Die Messung belegt nur die Entscheidungslogik.
- [Matrixprobe](../verification/test65/projection.py) vergleicht die Windows-DLL mit einem unabhängigen BF16-Rundungsverfahren. Eine Spalte prüft die Summe von 1 und 256 Beiträgen von jeweils 1/512. Zwei weitere Produkte prüfen Zeilen und Kopfabstände der Attention. Der optionale HIP-Modus verlangt eine 8060S oder gfx1151 und protokollierte BF16-Übergaben.
- [PNG-Vergleich](../verification/test65/overflow.py) vergleicht alle Ausgabezeilen zweier synthetischer Projektoren mit derselben Test64-Kontrolle. Für die exakt gleich darstellbaren Koeffizienten müssen native und konvertierte BF16-Matrizen identisch ausgeben. Gegen Test64 sind bei den Punktbildern 2 % je Wert plus 0,000001 absolute Abweichung zulässig. Beim variierenden RGB-Muster müssen relativer L2-Fehler unter 5 % und Kosinusähnlichkeit über 0,999 liegen. Dies sind technische Regressionstests.
- [Feldprotokoll](../verification/test65/field65.py) prüft den bisherigen Verlauf mit 7.108 Bildpositionen einschließlich Zusatzbild. Ein positiver Befund erfordert die passenden HIP-Übergaben für jede Matrixgröße, endliche Ausgaben, konsistente Zielpositionen und zehn fehlerfreie Bildübergaben ohne CPU-Rettung. Eine Graphaufzeichnung belegt keine einzelne spätere Wiedergabe. Die inhaltliche Bildantwort muss gesondert beurteilt werden.

Für den Gerätevergleich Test64 und Test65 mit identischem Projektor, denselben Bildern und einem frischen Prozess messen. Vor einer zweiten Messreihe mit nativem BF16 genau diese eine Eingabe wechseln. Zeit für den gesamten Prefill, Projektion, Bildübernahme und freie Speichermenge getrennt auswerten. Die reale Hardwareprüfung bleibt offen.

Lokale Nachweise für Test65 umfassen vier Auswertertests und den Abgleich der neuen GGML-Importe mit den 1.408 Exporten der bestehenden Basisbibliothek. Die native Prüfung ist davon getrennt.

## Ergebnisse auf Windows x64

[Windows-Prüflauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51455446385/job/159007216602) mit künstlichen Gewichten und Bildern auf der CPU.

| Prüfung | Beobachtung |
|---|---|
| BF16-Matrix mit 3.328 Patches | Zweimal je 6.815.744 exakt erwartete Ausgaben einschließlich Bereichs- und Summenprobe |
| Attention mit 16 Köpfen | Je zwei Durchgänge mit 102.400 und 163.840 Werten |
| Vier Punktbilder, Positionen 3, 413 und 449 | Je 109.696 Werte. Natives und konvertiertes BF16 identisch. Größte absolute Differenz gegenüber Test64 rund 0,00000373 |
| Variierende RGB-Werte | 1.792 Ausgabewerte, relativer L2-Fehler 0,292 %, Kosinusähnlichkeit 0,999996 |
| Neun Bilder und Zusatzbild | 7.108 Positionen, zehn Übergaben und gültige Folgeantwort |
| Text und MTP | Vergleich der Tiefen 0 bis 3, Präfixnutzung und Neuberechnung bestanden |

Die Meldungen der Matrixprüfung beziehen sich auf das synthetische Prüfmuster. Die Berechnung der echten Nano-Gewichte und ein Geschwindigkeitsgewinn auf gfx1151 sind offen. [Paketnachweis](../verification/test65/complete.json).
