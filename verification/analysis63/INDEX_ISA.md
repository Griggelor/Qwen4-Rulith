# I1 · Statischer Befund am exportierten gfx1151-Code

Untersucht wurde `hip/ggml-hip.dll` aus dem inneren Test63-Studio-ZIP, abgeglichen mit [native.json](native.json). Die vier Funktionen stammen aus demselben eingebetteten AMDGPU-Codeobjekt. [Maschinenlesbarer Befund mit Offsets](index-isa.json) · [Prüfprogramm](isa.py).

| Schlüssel | Pfad | Code in Byte | WMMA-Fundstellen | LDS in Byte | VGPR | SGPR | gemeldete Spills |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| F16 | Referenz | 10.496 | 32 | 16.644 | 134 | 58 | 0 |
| F16 | gepackt | 5.676 | 8 | 4.096 | 177 | 46 | 0 |
| F32 | Referenz | 9.216 | 32 | 16.644 | 207 | 58 | 0 |
| F32 | gepackt | 4.320 | 8 | 4.096 | 166 | 46 | 0 |

Die feste LDS-Reservierung fällt um 12.548 Byte pro Workgroup. Alle vier Funktionen melden Wave32, keine feste private Segmentgröße und keinen dynamischen Stack. Die F16-Variante benötigt 43 Vektorregister mehr, die F32-Variante 41 weniger. Getrennt messen, besonders bei F16. Die Registerbelegung kann die Zahl gleichzeitig aktiver Waves begrenzen. Aus Codegröße, LDS und Fundstellen lässt sich kein Durchsatzfaktor ableiten.

## Reproduktion

Unter Linux mit Python 3, msgpack 1.2.4 und libLLVM-19 das **innere** Studio-ZIP als Argument übergeben. Weder Modell noch GPU werden geöffnet.

```bash
python3 verification/analysis63/isa.py Qwen4-Rulith_Portable_gfx1151_Test63-Studio.zip
```

Der Prüfer verifiziert Länge und Hash der DLL vor dem Auslesen. Er begrenzt die Untersuchung über ELF-Sections und dynamische Funktionssymbole und liest die AMDHSA-Metadaten. LLVM 19 kann einige andere Befehle dieses neueren Compilers nicht lückenlos disassemblieren. Deshalb wird an ausgerichteten 32-Bit-Positionen die beobachtete Signatur gesucht und jedes gefundene 8-Byte-Wort separat von LLVM für gfx1151 als `v_wmma_f32_16x16x16_f16` dekodiert. Die Fundstellen stimmen mit der entrollten Schleifenstruktur überein. Das Verfahren kann Instruktionsgrenzen und Erreichbarkeit nicht vollständig beweisen. Es zählt weder dynamische Ausführungen noch beantwortet es Fragen zur WMMA-Rundung. Hardwarezeit, Auslastung und Registerverkehr sind NOT_RUN.
