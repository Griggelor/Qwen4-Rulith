# Test54a · sparsamer Nano-Down-GEMV

Der Versuch liegt im Test54-Overlay für `ggml/src/ggml-cuda/mmvq.cu`. Test53 bleibt Vergleichsbasis. `Q4R_NANO_SPARSE54=1` schaltet den Versuch ein, jeder andere Wert und die fehlende Variable lassen den bisherigen Pfad unverändert. Die einmalige Zeile `Q4R_NANO_SPARSE54 active=1` belegt nur den Start des alternativen Kernels, weder tatsächliche Nullgruppen noch Parität oder Geschwindigkeit.

Die Auswahl beschränkt sich auf RDNA3.5, MXFP4, die benannte `ffn_down_exps.weight`, Expert-IDs, eine Ausgabespalte, ein Sample und keine Fusion. Alle anderen Fälle benutzen den bisherigen Dispatcher. Die bestehende Q8_1-Quantisierung, Indizes, Reduktionsreihenfolge und die Wahl der Arbeitsgruppengeometrie bleiben erhalten. Die Prüfung umfasst die 16 Q8-Werte, die der jeweilige MXFP4-Teilpunkt liest. Sind sie alle null, werden nur bei sicher endlichen Skalen die MXFP4-Quantbytes ausgelassen. Der Exponent wird weiter gelesen. NaN, Unendlich und große Exponenten gehen über die ursprüngliche Punktproduktfunktion. Die Nulladdition bleibt erhalten, damit auch das Vorzeichen von null nicht durch ein ausgelassenes Akkumulieren verändert wird. Es gibt keine Annahme, dass ein reeller Aktivierungswert nur durch Rundung auf null entsteht: geprüft wird der tatsächliche Q8_1-Wert nach der unveränderten Quantisierung.

Gufo [PR 2263](https://github.com/gufo-org/gufo/pull/2263), Datei [nemochonk_kernels.hip](https://github.com/gufo-org/gufo/blob/360a72a1462a43c08fa9a17caffe5874ece1e629/src/models/nemochonk_nano/hip/nemochonk_kernels.hip), Blob `ea0e23ef8eb96b755c31b6b029085eb5f16afeb4`, beschreibt das Überspringen von Nullprodukten für einen anderen Aktivierungs- und Kernelaufbau. Es wurde kein Quelltext daraus übernommen. Dessen gemeldete Messungen und Parität gelten nicht für Rulith.

| Prüfung | Stand | Umfang |
| --- | --- | --- |
| Hostmodell | PASS | `SPARSE54_SOURCE=engine/ggml/src/ggml-cuda/mmvq.cu python3 verification/analysis54/sparse54_test.py`: 12.000 deterministische Fälle, Null- und Nichtnullgruppen, Skalengrenzen und Ausnahmefälle. Außerdem statische Auswahlprüfung. Das ist keine Ausführung des GPU-Codes. |
| HIP-Kompilierung | PASS | Die geänderte MMVQ-Datei wurde im Windows-Vollbau übersetzt. |
| Tatsächlicher Dispatch und bitgleiche GPU-Ausgabe | NOT_RUN | Auf gfx1151 mit aktivem und inaktivem Schalter, synthetischen Randfällen und echtem Nano prüfen. |
| Geschwindigkeit | NOT_RUN | Gemäß Benchmarkprotokoll getrennt und bei gleicher Last messen. Keine Geschwindigkeits- oder Paketfreigabe. |

Die Hostprüfung modelliert die Arithmetik, ersetzt aber weder den nativen Build noch einen Vergleich der Geräteergebnisse. Vor einer Übernahme muss insbesondere geprüft werden, dass der Compiler den bedingten Zugriff tatsächlich vor den Quantbytes belässt und die aktivierte Variante mit dem unveränderten Kernel bitgleich ist. Auch Fusion, mehrere Token, andere Formate und Flash müssen als Rückfallfälle geprüft werden.

[Integration und Schalter](TEST54.md) · [Windows-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766448048) · [Aktueller Nachweisstand](STATUS.md)
