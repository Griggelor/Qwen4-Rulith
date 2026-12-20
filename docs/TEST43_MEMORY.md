# Test43 · Batch- und Hostspeicherbegrenzung

Für kausale Muse-Glimmer- und Nemochonk/Nano-Kontexte mit einer Sequenz und ohne Embedding-Ausgabe begrenzt Test43 standardmäßig sowohl den logischen Batch als auch den physischen Microbatch auf höchstens 2048 Tokens. Niedrigere angeforderte Werte bleiben erhalten. Die Kontextlänge, Tokenreihenfolge, KV-Typen und Quantisierung werden nicht verändert. Der Server verarbeitet längere Prompts in aufeinanderfolgenden Batches und übernimmt die effektiven Größen für die Initialisierung des Draft-Kontexts. Ein expliziter Draft-Microbatch von 64 bleibt unverändert. Größen über 2048 werden bei aktivem Profil begrenzt. Flash-Next wird nicht berührt.

Die Grenze gilt auch für direkte Nutzer der llama-Kontext-API. Anwendungen müssen die effektive `llama_n_batch()`-Grenze abfragen und größere Eingaben selbst aufteilen. Ein einzelner größerer `llama_decode`-Aufruf wird dadurch nicht automatisch aufgeteilt. Nichtkausale, Embedding- und Mehrsequenz-Kontexte werden nicht begrenzt. Nichtteilbare Multimodal- und Embedding-Anfragen benötigen gesonderte Prüfung.

`Q4R_MEMORY43=0` oder `Q4R_PROFILE=0` schaltet die Begrenzung ab. `Q4R_MEMORY43=8` bis `2048` wählt eine niedrigere Grenze. Kleinere oder ungültige Zahlen außer 0 führen zur Standardgrenze 2048. Die Grenze wird bei Bedarf auf mindestens Rollback-Breite plus eins angehoben. Eine bereits kleinere Nutzervorgabe wird nicht erhöht.

`Q4R_MEMORY43` protokolliert Modellfamilie, Profilstatus, angefragte und effektive Größen und Kontextlänge. `Q4R_MEMORY43_SERVER` zeigt die für den Server und Draft übernommenen Werte. `Q4R_MEMORY43_HOST` berichtet bei tatsächlicher Allokation angeforderte und tatsächlich allokierte Bytezahlen sowie Anteile für NextN und Layer-Taps. Die fünf Muse-Taps skalieren mit dem logischen Batch. Bei gleichen Dimensionen sinkt deren angeforderter Speicher für 8192 auf 2048 Tokens rechnerisch auf ein Viertel. Das ist keine Messung des gesamten RAM-Verbrauchs.

Bei fünf Taps mit 6.656 FP32-Werten je Zeile ergeben sich rechnerisch 520 MiB bei 4.096 und 260 MiB bei 2.048 Tokens. Der [Cache und die Prozesszähler](TEST43.md#speicher-und-io) erfassen andere Speicheranteile. Den größten Arbeitssatz zwischen zwei Messpunkten erfasst die Stichprobe unter Umständen nicht.

## Prüfstand

Der lokale Test kompiliert den tatsächlich eingefügten C++-Bedingungsblock. Er prüft kleine und große Vorgaben, Abschaltung, Kontext und Modellfamilien. Siehe [Paket und Windows-Tests](TEST43.md) für den integrierten Stand.

In [Test40](TEST42_RESULTS.md#nano-und-der-absturz-bei-8192) trat der Nano-Fehler bei 7.359 Eingabetokens in rocBLAS mit und ohne MTP auf. 2.048 ist eine vorsichtige Arbeitsgrenze. Um die Wirkung auf der Radeon zu prüfen, denselben Prompt mit aktivem Limit wiederholen und die gesamte Tokenbilanz einschließlich Cache prüfen. Die Fehlerursache im HIP-Pfad bleibt offen.
