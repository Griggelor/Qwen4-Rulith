# Test53 · Modellprofile und Vorrang

Der Windows-Server liest beim Start den Header eines lokalen GPU-Ziels. Die neuen Modellvorgaben erfordern einen Slot ohne Projektor, Embedding-Modus, Metadatenüberschreibungen, LoRA und Steuervektoren. Der Prozess behält jede explizite Einstellung bei, auch eine Null. Andere Modellfamilien erhalten keine neuen Vorgaben. Die Anwendung der Schalter ist durch den eigentlichen Anfrage-, Modell- und Graphpfad begrenzt.

| Modell | Standard im Test53-Paket |
| --- | --- |
| Alle drei | `Q4R_MATCH49=1` für die Auswahl nach Trefferklasse, `Q4R_DEPTH47=1` für bestätigte exakte Kopien und `Q4R_PREFIX48=1` für den residenten Präfixindex. |
| Flash Next | Bei explizit gewähltem Dualversuch zusätzlich `Q4R_DUAL52=1`. Bis zu sieben exakte Kopien bei passender Kapazität und bestätigter Fortsetzung. Die Modellarme bleiben bei höchstens drei. |
| Muse Glimmer | `Q4R_MUSE39_ADAPT=1` und `Q4R_PAUSE43=1` für die zugelassene adaptive Tiefe und Pause. |
| Mistral Nano | `Q4R_PAUSE43=1`, `Q4R_NANO46=1`, `Q4R_NANO_MASK49=1` und `Q4R_NANO_Q849=1`. Die kompakte Zeilenauswahl greift nur bei passendem Q8_0-KV. Es wird kein Cache umquantisiert. |

[Die Kopiertiefe](DEPTH47.md) hängt von der jeweiligen Verifikationsroute ab. Insbesondere gibt es keine pauschale Siebenerfreigabe für Muse. [Der residente Index](PREFIX48.md) setzt unter anderem Text, Prompt-Cache und fehlende spekulative Decodierung voraus. [Die begrenzte Zweigprüfung](BRANCH53.md) hat eigene Laufzeitsperren. Der [NPU-Versuch](NPU53.md) benötigt eine freigegebene lokale Bibliothek.

`Q4R_TEST53=0` stellt die Vorgaben vor Test53 wieder her. `Q4R_PROFILE=0`, `Q4R_PERF_AUTO=0` und `Q4R_COMPAT45=1` verhindern die neuen Modellvorgaben. Der exakte Binärvergleich verwendet das unveränderte Test52-Archiv. `Q4R_TEST53 build` nennt den Quellstand. `Q4R_PROFILE53` gibt die Zulassung und wirksame Umgebung aus. `-1` bedeutet hier nicht gesetzt. Eine Eins belegt noch keine Ausführung.

Der Server wählt weder neue Modellgewichte noch einen Drafter. Der [DFlash-Gather](GATHER48.md) war in der Hostmessung langsamer. Er bleibt manuell, ebenso Eingriffe in die Modellarithmetik und der positionsabhängige experimentelle MTP-Fit. [Persistente Zustände](DISK52.md) können vertrauliche Eingaben enthalten und erfordern weiterhin einen ausdrücklich festgelegten privaten Speicherort und die Freigabe. Frühere Versuche bleiben im Code erhalten.
