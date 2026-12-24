# Test70 · D2 mit probabilistischem MTP

[Einbau](d270.py) · [Laufzeitprüfung](d270.inc) · [Tests](test_d270.py) · [Vorheriger D2-Pfad](../../test69/d2/README.md) · [Test69-Feldbefund](../../../docs/FIELD69.md)

## Warum der bisherige Pfad ausfiel

Die bisherige Zulassung schloss die globale Einstellung `draft.probabilistic` aus. Im Studio-Feldlauf mit separatem Q8_0-Kopf war diese Einstellung aktiv. Die pro Runde zuständige Auswahl der Vorschlagsverteilung hängt außerdem von zwei unterschiedlichen Aufrufwegen ab.

| Besitzer der Vorschlagsverteilung | Vorbedingung | Weiterverarbeitung |
|---|---|---|
| `strix` | `dp.sample` mit eigener Verteilung und eigenem Zufallszustand, kein `dp.result_q`, kein vorheriges `spec_retune` | Die ursprüngliche Zehnerkette läuft einmal. Der bisherige Aufrufer berücksichtigt danach gegebenenfalls Präsenzkorrektur, Top-k, Top-p, Min-p, Temperatur und Skala. `common_sampler_spec_draw_q` zieht aus der Verteilung, die der Verifikation übergeben wird. |
| `retune` | `dp.result_q` ohne `dp.sample`, initialisierte `spec_retune`-Konfiguration | Die Zehnerkette enthält zusätzlich die Temperatur. Ihre gezogene ID und alle Kandidaten mit genau diesen Wahrscheinlichkeiten gehen an den bestehenden Rejection-Pfad. Ein Temperaturschritt ohne Wirkung bei 1,0 ist erlaubt. |
| `other` | Kein eindeutiger Besitzer, Kettenwechsel mit verbliebener Temperaturkonfiguration, ungeeignete Breite oder Anfrage | Vollständiges bisheriges Verhalten. |

In beiden Fällen bleibt die Modellzulassung auf einen Slot mit separatem Nano-Kopf, 3.072 Spalten, 262.144 Vokabeleinträgen, Q8_0 und 1–3 MTP-Tokens begrenzt. Die direkte Wörterbuchkopie behält ihren eigenen Weg. Das Zielmodell, sein Sampler mit etwaigen Strafen oder Grammatik, die Ablehnungskorrektur, die Rücknahme und die Mixed-Kette bleiben unverändert. Die Änderungen liegen im Inneren von `common/speculative.cpp`. Der Generator prüft den vollständigen SHA-256 des Test69-Ergebnisses vor dem Einbau. Für die isolierte CPU-Probe gilt eine gesonderte Eingabeprüfsumme.

## Beschleunigter Teil

- Bei zehn bereits vom Backend bereitgestellten Logits und zehn gültigen verschiedenen IDs verarbeitet die CPU die kleine Liste direkt in Originalreihenfolge. Die gesamte ursprüngliche Kette einschließlich einer eventuellen Sperrliste wird auf diese Liste angewandt. Die vorhandenen Prüfungen auf ungültige Zeilen bleiben in Kraft.
- Bei einer vollen dichten Zeile kombiniert der [Test69-Auswahlcode](../../test69/d2/d269.inc) die Suche mit der Prüfung auf endliche Werte. Nur ein eindeutig bestimmtes Top-10 ohne vorgeschaltete Verzerrung darf diesen Weg nehmen. Nach der Auswahl werden sämtliche verbleibenden Operationen in der ursprünglichen Reihenfolge ausgeführt. Bei Masken, Gleichständen an relevanten Rängen, unbekannten Samplern oder anderen nicht belegten Bedingungen greift vor der ersten Ziehung der normale Pfad.
- Zusätzliche synchronisierende Zugriffe auf die Zeile und der sofortige Abruf des Hidden-Vektors werden vermieden. Nur wenn der Entwurf weiterläuft, wird die Hidden-Zeile am vorhandenen Fortsetzungspunkt abgeholt. Der vollständige Kopf kann weiter auf dem Gerät rechnen. Die sichtbare Größe der Kandidatenliste misst weder Gerätetransfer noch eingesparte GPU-Zeit.

## Log und Kontrolllauf

`Q4R_D270=1` fordert den Versuch an, `check` den Vergleich. Die bestehenden Sperren aus Test69 gelten weiterhin, einschließlich `Q4R_D269=0`. Bei deaktivierter probabilistischer Konfiguration bleibt der Test69-Zweig erhalten. Alle Zähler sind inhaltsfrei.

- `Q4R_GATE70D` meldet die anfängliche Zulassung. Aktive Modi sind 1 für den Versuch und 2 für den Vergleich. `backend` ist die Konfigurationsanforderung. Erst `path=compact` belegt die Zehnereinträge am Host.
- `Q4R_D270` erscheint beim ersten Auftreten eines Pfades und Grundes je Besitzer. `raw` steht für die Auswahl aus der vollen Zeile, `fallback` für den unveränderten Sampler. `equal` ist nur bei `check=1` aussagekräftig.
- `Q4R_DIST70` enthält kumulative Zähler je Besitzer, Pfad und Drafter-Instanz. Bei neuen Antworten und regulärem Abbau werden geänderte Zähler nachgereicht. Im laufenden Prozess können die letzten Schritte noch fehlen. Momentaufnahmen derselben Instanz niemals addieren. `rows` zählt Kandidatenzeilen, `q` tatsächlich gespeicherte MTP-Verteilungen, `checked` bestätigte Vergleiche der Verteilung. Ein früher Stopp an der Konfidenzgrenze kann `rows` über `q` anheben. `deferred` zählt verschobene Hidden-Abrufe, `continued` tatsächlich nachgeholte. Die Differenz ist bei einer abgeschlossenen Serie die Zahl entfallener Abrufe.
- Im Kontrolllauf bleibt der Originalpfad in Führung. Eine unabhängige Kopie des Draft-Samplers muss dieselbe ID und bitweise identische Kandidaten, Logits und Wahrscheinlichkeiten ergeben. Für `strix` wird die endgültige Ziehung einschließlich der Präsenzkorrektur mit kopiertem Zufallszustand erneut ausgeführt und der Folgezustand verglichen. Für `retune` werden die an die Verifikation übergebenen Werte mit der kopierten Kette verglichen. Eine Abweichung bricht den Kontrolllauf ab. Dieser Modus gehört nicht in eine Zeitmessung.

## Nachweise

`python verification/test70/d2/test_d270.py` kompiliert die Kandidatenprüfung und die neuen Helfer mit einer synthetischen C++17-Samplerkette unter UBSan. Mit `--engine PFAD` liest der Test zusätzlich die über SHA-256 geprüften originalen Routinen für Präsenzkorrektur, Verteilung, Ziehung und Rejection aus dem vorbereiteten Quellbaum.

**PASS auf Linux** für 3.096 verglichene Zeilen, davon 3.072 kompakte und 24 volle Zeilen, einschließlich Temperatur, Bias, Gleichständen, Metadaten- und Profilkontrollen. 1.032 Strix-Vorschläge zusätzlich mit den eingebundenen Originalroutinen geprüft. Die synthetische Zielverteilung erzielte 131 Annahmen und 901 Ablehnungen bei jeweils gleichem Ergebnis und Zufallszustand. Diese Aufteilung beschreibt die Testfälle. Sie ist keine Schätzung der Modellqualität. Der Radeon-Vergleich am echten Modell steht aus.
