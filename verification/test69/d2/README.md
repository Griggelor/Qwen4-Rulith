# Test69 · D2 beim separaten Entwurfskopf

[Einbau](d269.py) · [Kandidatenprüfung](d269.inc) · [CPU-Prüfung](test_d269.py) · [Test68-Quellstand](../../test68/server.json) · [Gufo #2455](https://github.com/gufo-org/gufo/pull/2455)

## Abgrenzung

Gufo zieht Kandidaten aus einer Liste auf dem Gerät und fällt bei unzureichendem Nachweis auf die volle Zeile zurück. Für Rulith müssen drei Größen getrennt werden.

1. Der Test67-HIP-Kopf schreibt bei voller Projektion 262.144 FP32-Werte. Das sind 1 MiB Gerätespeicher je Ausgabezeile.
2. Im MTP-Entwurf gibt es bereits einen optionalen Backend-Sampler mit Top-10. Die Einstellung im Quelldefault für `common_params_speculative_draft` ist aktiv. Eine konkrete Zeile kann zehn Logits und zehn IDs an den CPU-Sampler liefern. Das sind 80 Byte an sichtbaren Nutzdaten. Der Marker erfasst die Sicht am Host. Er misst weder Transfers über einen Bus noch die Anzahl der vom Treiber übertragenen Bytes.
3. Der Zielpfad und die Verifikation benötigen eigene Nachweise für ihre Verteilung, Masken, Strafen und Rücknahme. Ihre kompakte Übertragung bleibt offen. Test69 ändert weder diesen Pfad noch die GPU-Projektion über den D2-Einbau.

## Test69

`Q4R_D269=1` gilt bei einem Slot, echtem Nano-MTP mit separatem Q8_0-Kopf, 3.072 Dimensionen, höchstens drei Entwurfstokens und der ursprünglichen, unveränderten Samplerkette. Explizite Test- und Samplingvorgaben können den Versuch sperren. Der native Pfad für probabilistische Entwürfe mit eigenem result_q, zusätzliche Sampler, bereits ausgewählte Backend-Tokens und Wahrscheinlichkeitslisten bleiben beim bisherigen Verhalten.

- `path=compact` verlangt zehn Backend-Logits und zehn zugehörige IDs. Originalreihenfolge und Gleichstände bleiben erhalten. Die vollständige CPU-Kette einschließlich möglicher unterdrückter Tokens läuft einmal auf den zehn Einträgen. Das vermeidet die erneuten Abfragen der bereits validierten Logits und ihrer Länge sowie den erneuten Aufbau des Kandidatenvektors durch den allgemeinen Sampler.
- `path=raw` verlangt eine volle, unverzerrte Zeile. Der frühere Sampler hat bereits eine beschleunigte Top-k-Suche. Jetzt können die Prüfung auf nichtendliche Werte und die Suche in einem Durchgang erfolgen. Für jeden übersprungenen SSE2-Block müssen alle Zahlen endlich und höchstens gleich dem elften laufenden Wert sein. Der Schwellenwert kann nur steigen. Bei streng absteigenden ersten elf Werten sind Rangfolge und Auswahl der zehn größten eindeutig. Die ursprüngliche Verteilungsziehung läuft einmal auf diesen Werten. Bereits ein Gleichstand unter den ersten elf oder ein nichtendlicher Wert führt zurück zum ursprünglichen Prüfer und Sampler. Maskiertes −∞ bleibt dort zulässig, fehlerhafte Ausgaben behalten die bisherige Pause und Präfixbehandlung.
- `path=fallback` belässt die vorhandene Kette und die ursprünglichen Prüfer. `reason=chain` markiert unpassende Sampler, `metadata` unpassende Kandidatenangaben, `values` eine nicht belegbare volle Zeile und `disabled` eine ungeeignete Anfrage. Bei ungeeigneter Anfrage gibt `count=0` keine Auskunft über die Zeilengröße.
- Bei aktiver Beschleunigung wird der synchronisierende Zugriff auf den nächsten Hidden-Vektor bis zum tatsächlichen Fortsetzen des Entwurfs aufgeschoben. Für einen beendeten Entwurf entfällt dieser Zugriff. Die Nachführung im Modell und die Speicherung der Hidden-Vektoren bleiben unverändert.

Der Code bleibt innerhalb von `common/speculative.cpp`. Die Kandidatenliste lebt genau einen Schritt. Der spätere Aufruf von `common_sampler_spec_draw_q`, dessen Zufallsgenerator, die protokollierte Verteilung q, die Wörterbuchfortsetzung, der Akzeptanztest und die Rücknahme bleiben im Originalcode. Die zusätzliche lokale Kandidatenbildung umgeht die Messung der allgemeinen Samplerzeit. Für Leistungsentscheidungen deshalb vollständige Rundendauer und Generierungszeit vergleichen.

## Prüfung und Log

`Q4R_D269=check` zieht zur Diagnose aus einer Kopie der Kette. Die echte Auswahl verbleibt beim ursprünglichen Sampler. Jeder passende Schritt vergleicht die ausgewählte ID sowie die Kandidaten-IDs, Logits und Wahrscheinlichkeiten bitweise. Ein Unterschied löst einen Diagnoseabbruch aus. Die Logzeile `Q4R_D269` erscheint einmal je beobachteter Kombination aus Pfad und Grund sowie bei jeder Abweichung. Sie enthält keine Token-IDs. Nur `check=1` macht `equal` aussagekräftig. `deferred=1` zeigt den aktiven Aufschub, keinen gemessenen Transfergewinn. Schalterwechsel benötigen einen neuen Prozess.

`python3 verification/test69/d2/test_d269.py` prüft unter Linux mit C++17 und UBSan den tatsächlichen Auswahlcode mit einer synthetischen Sampler-Schnittstelle. Die Referenz verwendet unabhängige Teilsortierung. Getestet werden 2.048 synthetische Zeilen, vollständige Vokabulargröße, ungerade Längen, unsortierte und monotone Daten, Gleichstände einschließlich ±0, NaN und ±∞, Sperren, Reihenfolge und Fortschritt eines Test-Zufallsgenerators. Das ist keine Messung des realen Samplers. Die isolierte CPU-Probe darf für die kleine Modellform ihre Dimensions- und Dateitypprüfung ersetzen. Diese Sonderform ist vom Paket ausgeschlossen. Ausführung und Kosten des echten Modells auf der Radeon bleiben offen.
