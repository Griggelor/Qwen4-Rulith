# Zwei geladene Drafter für Flash Next

Die Engine behält MTP und DFlash2 gleichzeitig im Speicher. Pro Runde wählt sie eine Quelle. Die Alternativen sind ein Schritt des Zielmodells, MTP, DFlash2 oder ein Wörterbuchtreffer. Nur das Ziel entscheidet über die Ausgabe. Die Zusatzkosten für Modellgewichte, KV-Cache und Sicherungen gehören in den Gerätevergleich.

## Aktivierung

Den Server mit einem lokalen Flash-Next-Ziel, dem passenden lokalen MTP-Kopf, `--spec-type draft-mtp`, einem Slot und Temperatur 0 starten. Für den ersten Vergleich `--spec-draft-n-min 1 --spec-draft-n-max 3` verwenden. Vor dem Start `Q4R_DMTP_EXPERIMENT=1` und `Q4R_DMTP_DFLASH_MODEL` auf den vollständigen lokalen Dateipfad des zusätzlichen DFlash2-Kopfs setzen. Die Engine lädt keine Datei aus dem Netz. Die einfache Auswahl eines einzelnen MTP- oder DFlash2-Kopfs bleibt ohne diese Schalter verfügbar.

| Zugelassener zusätzlicher Kopf | SHA-256 der Datei |
| --- | --- |
| [Inco Q8_0](https://huggingface.co/incoai/Qwen3.8-Flash-Next-DFlash2-GGUF/blob/main/Qwen3.8-Flash-Next-DFlash2-Q8_0.gguf) | `541f4d6ee230747a34d4a2c6890e6e08cc8b19c461226dc1829701a544e46e8a` |
| [skeggsguy Q8_0](https://huggingface.co/skeggsguy/Qwen3.8-Flash-Next-DFlash2-GGUF) | `65d12cda9c658a7cb6f63abf0bc73ade5c33b4f8511161a8a203dabfa5bf8f8c` |

Die [unabhängige GGUF-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50682497600) ermittelte 652.101.024 bzw. 652.100.992 Bytes. Die Dateien enthalten dieselben 248.320 Tokenstrings, dieselben fünf Schichtpositionen und jeweils fünf lokale 2.048er-Fenster. Nur die zweite meldet explizit `rope.dimension_sections=[64,0,0,0]`. Zur Laufzeit werden die Modell- und Vokabularverträge zusätzlich geprüft. Die ursprüngliche Qwen4-Q8-Kombination hat eine eigene Zulassung.

## Grenzen und Übernahme

Nur Text, Greedy, keine LoRA, Projektoren, Kontrollvektoren, synthetischen oder probabilistischen Vorschläge, kein Schlafmodus. Beide Köpfe nutzen voneinander getrennte Kontexte. Die Auswahl erprobt zuerst die zulässigen Tiefen bis maximal drei, wiederholt später selten genutzte Varianten und wechselt regulär erst bei einem gemessenen Vorteil von mehr als drei Prozent. Ein konfiguriertes Minimum größer als eins wird für den Flash-Dualversuch abgewiesen. Das vollständige nichtkausale DFlash-Netz berechnet acht Zeilen. Der Verifizierer liest den erlaubten Präfix.

Wörterbuchvorschläge durchlaufen ebenfalls die Zielprüfung. Ihre Kosten bleiben aus den beiden Modellstatistiken heraus. Der übernommene Präfix wird für beide Kontexte nachgeführt. Ein fehlgeschlagener Zustandsabgleich beendet die experimentelle Generierung. Die für den kausalen Kopf entwickelte Verkürzung beim kalten Prefill bleibt für Flash gesperrt. `Q4R_DUAL_CYCLE` protokolliert Stichproben mit 0 für das Ziel, 1 für MTP, 2 für DFlash2 und 3 für Wörterbuch. Die vollständigen Quellzähler stehen in `Q4R_ROUTE45`.

Die [Host-Prüfung](../verification/analysis45/host.py) testet die originale Auswahl bei Kostenwechsel, verbrauchten Ausgabebudgets, verworfenen Entscheidungen und unvollständiger Rücknahme. Sie ersetzt keinen Lauf des realen Modelltrios. Vor Gerätefreigabe sind Ablehnung, Teilannahme, Abbruch, bearbeitete Präfixe und Fortsetzung über die PLE-, QSA- und Fenstergrenzen zu vergleichen.
