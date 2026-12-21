# Test54a · Nano-Ausgabekopf: isolierter Screening-Versuch

Der isolierte HIP-Prototyp prüft die Schranke mit synthetischen Q8_0-Blöcken. Test54 enthält zusätzlich die [diagnostische Schattenprüfung](SCREEN54_SHADOW.md) nach der normalen Ausgabeprojektion. Die Auswahl der ausgegebenen Tokens erfolgt weiterhin anhand der vollständigen Logits.

## Ausgangslage und Entscheidung

Der Nano-Graph erstellt `output.weight` als `{n_embd, n_vocab}` und übergibt die Ausgabe von `build_lora_mm` als `t_logits` an den Kontext. Der Kontext kann rohe Logits an Aufrufer ausgeben. Auch Sampling, zusätzliche Transformationen und mehrere Sequenzen können diese Werte benötigen. Der Referenzansatz [gufo-Screening](https://github.com/gufo-org/gufo/blob/360a72a1462a43c08fa9a17caffe5874ece1e629/src/models/nemochonk_nano/hip/nemochonk_head_screen.hip) ersetzt ausgeschlossene Werte durch `-inf`. Der zugehörige [Runner](https://github.com/gufo-org/gufo/blob/360a72a1462a43c08fa9a17caffe5874ece1e629/src/models/nemochonk_nano/nemochonk_runner.cpp) berücksichtigt den Samplingzustand und stellt bei Bedarf vollständige Logits wieder her. Eine solche Wiederherstellung sowie die Gleichheit zur GGML-HIP-Rechenreihenfolge sind hier nicht nachgewiesen. Deshalb erfolgt keine Aktivierung, auch nicht für Greedy. Der Versuch ist eine eigenständige Neuimplementierung. Kein Gufo-Code wurde übernommen. Die Quelle steht unter der [MIT-Lizenz](https://github.com/gufo-org/gufo/blob/360a72a1462a43c08fa9a17caffe5874ece1e629/LICENSE).

## Was der Versuch tatsächlich ausführt

[screen54_probe.hip](../verification/analysis54/screen54_probe.hip) erzeugt synthetische Q8_0-Blöcke mit FP16-Skala und 32 vorzeichenbehafteten Bytes. Pro Zeile bildet er beim Aufbau eine grobe Ganzzahldarstellung und die L2-Norm des Restfehlers. Für einen Eingabevektor liefert Cauchy-Schwarz eine obere Schranke für das vollständige Skalarprodukt. Als Schwelle dient der exakt ausgewertete erste Zeilenwert. Zeilen mit einer erreichbaren Schwelle einschließlich Gleichstand bleiben Kandidaten und werden mit derselben Gerätefunktion wie im vollständigen Vergleich erneut berechnet. Die Reduktion bevorzugt bei Gleichstand die kleinere Zeilennummer. Die Kandidatenmaske hat Platz für alle Zeilen. Eine Kandidatenliste mit Überlauf gibt es nicht.

Der Geräterechenweg verwendet FP64 mit einem konservativen empirischen Rundungsaufschlag. Dies ist **kein Beweis** für eine sichere Schranke bei beliebiger Compiler- oder Hardwarearithmetik und erst recht kein Nachweis der Übereinstimmung mit GGMLs FP32-Ausgabekopf. Unendliche oder unentscheidbare Schranken werden nicht verworfen. Die gemessenen Zeitwerte schließen den einmaligen Aufbau aus. Die grobe Darstellung belegt ein Byte pro Gewicht. Die Auswahl liest Skalen aus den Originalblöcken. Die Implementierung ist ein Korrektheits- und Messprototyp, kein optimierter Kernel und keine Kopie des vier Bit breiten Gufo-Screens.

## Reproduktion und Nachweise

Hostprüfung aus dem Repository-Hauptverzeichnis:

```sh
python3 verification/analysis54/screen54_host.py
```

**PASS:** drei Prüfmethoden mit 500 zufälligen ganzzahligen Fällen, späterem Sieger, Gleichstand, Nullvektor und Schranken-Gleichheit. Die Hostprüfung prüft die mathematische Auswahl mit exakter Ganzzahlarithmetik, nicht den HIP-Code oder FP64-Rundung.

Unabhängiger HIP-Bau, beispielsweise auf dem für Test53 festgeschriebenen Windows/HIP-Toolchain-Stand:

```sh
hipcc -O2 -std=c++17 --offload-arch=gfx1151 verification/analysis54/screen54_probe.hip -o screen54_probe
```

Auf einem passenden Gerät anschließend `screen54_probe 4096 1024 10` ausführen. Der Versuch vergleicht Gewinner-ID und Wert beider Gerätewege bitgenau und prüft Kandidatenzahl sowie einen vollständigen Gleichstand. Die beiden Ereigniszeiten sind synthetische Messwerte pro Iteration. Aufbau, Modellladezeit und End-to-End-Inferenz fehlen. [HIP-Übersetzung PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50767347866), **Gerät NOT_RUN**, **echtes Modell NOT_RUN**, **Schattenpfad auf Gerät NOT_RUN**, **Studio NOT_RUN**.

Vor einer Engine-Freigabe sind mindestens erforderlich: eine nachgewiesene Schranke für den tatsächlich eingesetzten GGML-Kernel und dessen Rundungsmodus, identisches Tie-Breaking und NaN-Verhalten, der Nachweis der tatsächlichen Dispatch-Bedingungen, ein verlässlicher Rückfall auf vollständige Logits bei allen anderen Anforderungen und gezielte Geräte- und Tokenparitätstests. LoRA, mehrere Slots, spekulative Verifikation, Logprobs, Grammatiken, Penalties und sonstige Sampling-Transformationen bleiben bis zu einem eigenen Nachweis ausgeschlossen. Reale Messungen müssen Aufbau- und Speicheraufwand sowie synchronisierte End-to-End-Zeiten gesondert ausweisen.

[Integration und Schalter](TEST54.md) · [Windows-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766448048) · [Aktueller Nachweisstand](STATUS.md)
