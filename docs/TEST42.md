# Test42 für Muse, Flash Next und Nano

Experiment für Unsloth Studio unter Windows x64 auf gfx1151. Windows-Bau und Downloadprüfung stehen aus. [Test41](TEST41.md) bleibt zum Vergleich erhalten.

## Was automatisch läuft

- Muse Glimmer 1.5 mit INT4 und passendem DFlash-2 kann die Eingabe für Gate und Up bei der Verifikation einmal gemeinsam quantisieren. Bei geeigneten Restblöcken im Prefill greift jetzt ebenfalls die bisherige gemeinsame Quantisierung.
- Der [neue Muse-Regler](TEST42_DRAFT.md) vergleicht bestätigte Ausgabetoken pro Zeit. Kurze Wechselproben prüfen, ob eine andere Tiefe sich lohnt. Wörterbuchrunden gehen separat in die Auswertung ein.
- Bei geeigneten Anfragen prüft die Engine längere exakte Treffer sowie Fortsetzungen. Die maximale Länge bleibt durch Studio, Modell, Batch, verfügbare Rücksetzpositionen und Restbudget begrenzt. Bis zu sieben Positionen bei Muse und Flash Next, bis zu fünf bei Nano. Text um Bilder bleibt bei Flash durch Sperrpositionen getrennt. Das Zielmodell verifiziert jeden Vorschlag.
- Q4R_COPY42=0 schaltet die Erweiterung ab. Q4R_DRAFT42=0 wählt den bisherigen Muse-Regler. Q4R_MUSE42_VERIFY=0 und Q4R_MUSE42_TAIL=0 schalten die neuen automatischen HIP-Pfade ab. Die Experimente Q4R_MUSE42_VERIFY=2, Q4R_MUSE42_VERIFY=3 und Q4R_MUSE42_PREFILL=1 sind separat zuschaltbar und noch ohne Gerätenachweis.

## Zusätzliche Wiederverwendung

Modus 3 berechnet die beiden ganzzahligen Teilsummen der Eingabe pro Lane direkt beim Packen. Das spart die wiederholte Bildung derselben Korrektursummen in Gate und Up für jede Ausgabezeile. Die CPU-Prüfung mit 29.120 Summen hat bestanden. Die zusätzliche Last durch einen größeren Eingabepuffer und die Geräteparität sind separat zu messen.

## Evidenz

Der Aufbau beginnt beim geprüften [Test41-Stand](https://github.com/Griggelor/Qwen4-Rulith/commit/ddc44ab962ce7ec043c3e90be7af1a2e6fc7821e). Die 84 Eingabedateien werden einzeln geprüft. Die lokale CPU-Prüfung mit UBSan bestand 13.026 zufällige Textspannen, die beiden Übergaben, Reglerfälle, 116.480 Argumentvergleiche für die Skalarprodukte und 14.336 simulierte Threadabläufe des Prefill-Kernels. Reale Modelltests, GPU-Parität und Laufzeit stehen aus. Die [Test40-Messungen](TEST40_RESULTS.md) sind die letzte Gerätebasis.
