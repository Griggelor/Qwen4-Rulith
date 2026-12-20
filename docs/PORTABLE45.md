# Aufbau und Kontrolle des Test45-Pakets

Die [Windows-Aktion](../.github/workflows/test45.yml) erstellt ein vollständiges Studio-Paket. Die Installationsanleitung und die Kennungen des geprüften Pakets stehen in [Test45](TEST45.md).

| Herkunft | Aufgabe |
| --- | --- |
| [Test43-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50655402941/artifacts/17378391117) | Starter, Pfadkorrektur, Laufzeit, beide Kernelpakete, Lizenzen und Hinweise |
| [Nativer Test44-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50675455757/artifacts/17387402473) | `ggml`, `ggml-base`, `ggml-cpu`, `ggml-hip` bytegleich |
| [Test45](../research/test45/build.py) | Neu gebaute `llama.dll`, `llama-common.dll`, `mtmd.dll`, `llama-server-impl.dll` |

Der Download der beiden Elternarchive ist über IDs und Prüfsummen im [Eingangsschritt](../research/test45/inputs.py) und im [Paketwerkzeug](../research/test45/portable.py) festgelegt. Die Nachbaubarkeit hängt von der Verfügbarkeit dieser zeitlich befristeten Actions-Artefakte ab. Bei Ablauf sind die Eltern mit den dokumentierten Versionen neu zu erzeugen und separat zu prüfen. Die Werkzeuge akzeptieren keine stillschweigende Ersetzung.

Der Build erzeugt die Importbibliotheken mit dem LLVM-Linker aus den exportierten Symbolen der geprüften GGML-Dateien. Der Ninja-Plan schließt CUDA- und HIP-Neubau aus. Ein geändertes GGML erfordert einen neuen vollständigen Backend-Bau. Das interne native Zwischenarchiv entsteht im selben Job. Sein lokaler Hash schützt den Übergang zum Packen. Das äußere Actions-Archiv hat einen unabhängigen GitHub-Digest.

Vor dem Packen werden alle Quelldateien des Prüfinventars, Build-Kennung, Distribution, Engine und Lizenzdateien der Engine kontrolliert. Der ZIP-Test prüft sichere Pfade, beide Kernelpakete, die x64-Dateien, interne Imports und externe Bibliotheksnamen. Ein erneutes Einlesen kontrolliert die Nutzdaten. Der GPU- und Studio-Status im Manifest bezieht sich auf den Zeitpunkt des Packens. Erst danach starten die Windows-Prüfungen mit dem aus genau diesem Archiv entpackten Server.

Die [separate Downloadprüfung](../verification/analysis45/archive.py) vergleicht jedes übernommene Element mit dem zugehörigen Elternpaket, prüft Manifest und Build-Kennung und schließt die isolierten Testmarker aus. Für die statischen PE-Tabellen nutzt sie denselben Parser. Sie kann verzögerte dynamische Bibliotheksaufrufe und Gerätetests nicht vollständig abdecken. Es gibt keinen Release-Tag.
