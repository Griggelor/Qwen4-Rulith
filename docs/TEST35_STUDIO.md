# Test35 in Unsloth Studio

19. Dezember 2026 · [Windows-ZIP für die Radeon 8060S](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50502375260/artifacts/17315602796) · [Prüfstand und Prüfsummen](TEST35.md) · [Rückweg zu Test34](TEST34_STUDIO.md)

**Zuerst Nano ohne Draft und mit MTP, danach Muse ohne und mit DFlash-2.** Vier Läufe zeigen, ob beide Modelle im selben Backend arbeiten. Die Windows-Tests mit kleinen CPU-Modellen sind bestanden. Das GitHub-Artefakt ist bis 18. Januar 2027 vorgesehen. Die echten GGUFs, der Studio-Start und die Geschwindigkeit auf der 8060S sind noch offen.

## Einrichtung

1. Das GitHub-Archiv und darin `Qwen4-Rulith_Portable_gfx1151_Test35-Studio.zip` in ein neues Verzeichnis entpacken. Die Unterordner `hip`, `.kpack` und `ds41` zusammenlassen. In Studio den Ordner **hip** dieser Version als eigene Engine wählen. Bestehende Engines unverändert behalten.
2. Einen Slot, Standard-Seed und Text ohne Projektor wählen. Kontext, Cachetypen, Sampling und Ausgabelimit für beide Durchgänge eines Modells beibehalten. Nach Änderung der Ladeparameter das Modell neu laden. Jeweils mit einem kurzen Text beginnen, danach eine Anschlussfrage stellen.
3. Für den Leistungsvergleich je Durchgang denselben langen Text mit leerem Prompt-Cache laden. Im Serverlog in der Zeile `Q4R_REQUEST` auf `cached=0` achten. Ein wiederverwendeter Präfix macht den Prefill-Vergleich unbrauchbar. Antwortinhalt einschließlich einer Frage zum Ende des Texts prüfen.

## Die ersten vier Läufe

| Lauf | In Studio einstellen | Woran der Lauf zu erkennen ist |
| --- | --- | --- |
| N0 | Nano MXFP4_MOE, beide Teile im selben Ordner, Q8_0-Zielcache wie bisher, Batch **2.048** und physischer Batch **2.048**, Spekulation aus | `Q4R_GRAPH35 family=nano draft=0`, `drafted=0`. Nach dem Kurztest den bisherigen kalten Prompt mit 25.274 Tokens vergleichen. |
| N3 | Identisches Nano, nur **MTP**, Minimum **0 oder 1**, Maximum **3**. Kein Zusatzmodell, kein N-Gramm-Verfahren | `Q4R_FAMILY33 family=nano matched=1 embedded=1`, Freigabe und tatsächliche Vorschläge wie unten. |
| G0 | Dasselbe Muse Glimmer 1.5 30B GGUF wie unter Vulkan, bisheriges Cacheformat und dieselbe Batchgröße, Spekulation aus | `Q4R_GRAPH35 family=muse draft=0`. Zuerst 2K, dann 8K frische Tokens mit dem Vulkan-Lauf ohne Draft vergleichen. |
| G2 | Dasselbe Muse mit dem zugehörigen **DFlash-2**-GGUF und derselben Begrenzung wie bei Vulkan. Nur DFlash auswählen | `Q4R_MUSE35 version=1 admitted=1`, danach tatsächliche Draft-Runden und `drafted>0`. `Q4R_DFLASH_FEATURE_BATCH` zeigt das gemeinsame Auslesen der fünf Eingaben. |

**Auto-MTP** läuft im Backend, sobald MTP ausgewählt ist und die Prüfungen erfüllt sind. Die Studio-Option „Auto“ kann ein anderes Verfahren wählen. Bei Nano bleibt der Projektor für diese Versuche aus. Ist N3 stabil, zusätzlich Maximum **4** mit denselben Parametern prüfen. Bei drei verfügbaren Positionen soll der kurze Regler weiterhin wählen können. Vier eingestellte Vorschläge garantieren keine vier ausgeführten. Der separate breite Nano-Regler erfordert zusätzliche Bedingungen.

**G2 nur bei nachgewiesenem Drafting werten.** Bei `failed to initialize speculative decoding context` kann der Server die Anfrage trotzdem mit dem Hauptmodell beantworten. Im selben Prozess die Freigabe, eine Zeile mit `Q4R_MUSE35 block_rows=...` und in der passenden `Q4R_REQUEST`-Zeile positive Werte für `drafted` und `verifies` prüfen. Bei einer Fehlermeldung oder fehlendem Nachweis den Lauf als ungeklärt markieren. Die gelernte Blockgröße 16, der tatsächliche Wert `block_rows` und die Anzahl der vom Hauptmodell geprüften Tokens können sich unterscheiden. Für diesen Vergleich die Einstellungen aus dem Vulkan-Lauf beibehalten.

**Muse** verwendet einen externen Assistenten. Ein dokumentiertes Unsloth-Paar ist `Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf` mit `dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf`. Für den Vergleich genau die bisherige [Paarung](HIP_ENGINE_REVIEW.md) verwenden. Der Architekturcheck ersetzt die Prüfung der Modellversion nicht. Falls Studio die Zuordnung für diese Engine nicht anbietet oder der Ladevorgang abbricht, G0 separat sichern. Für G2 reichen dann die Dateinamen ohne Pfade, das gewählte Verfahren und die erste Fehlermeldung. MTP ist für Muse kein Ersatz für DFlash.

## Das Serverlog lesen

| Signal | Aussage |
| --- | --- |
| `Q4R_AUTO35 stage=admission` | `owner=1` bestätigt ein einziges aktives MTP-Verfahren. `eligible=1` gibt den kurzen Regler frei. Bei `reason=wide34` übernimmt der getrennte breite Regler. |
| `Q4R_AUTO28_REQUEST allowed=1` | Die Anfrage erlaubt zeitabhängige Anpassungen. Sampling mit fest vorgegebenem Seed kann diese deaktivieren. |
| `stage=choice` und `stage=execution` | `requested` ist die Vorgabe, `effective` die jeweilige Obergrenze, `chosen` die Wahl und `proposed` die tatsächliche Zahl an Vorschlägen. Das Log enthält Stichproben. |
| `Q4R_CROP35` | Beim Graphaufbau konnten Ausgabezeilen eingespart werden. Allein daraus folgt kein Zeitgewinn. Bei Nano mit MTP kann die Meldung wegen benötigter Zwischenwerte fehlen. |
| `Q4R_MUSE35` | `block_rows`, `offered` und `cap` unterscheiden den Draft-Block vom Angebot und der Grenze für die Prüfung. Zeitangaben sind kumulativ. Nur den letzten Stand je Prozess auswerten. |
| `Q4R_REQUEST` | Für Prefill und Ausgabe zählen die frischen Tokens und die tatsächlichen Zeiten. `drafted`, `accepted`, `verifies` und `restores` zeigen, was pro Anfrage geschah. |

Weitere Einzelheiten zu diesen Signalen stehen in der [Architekturanalyse](TEST35_ARCHITECTURE_AUDIT.md).

## Nur danach

Für **Flash-Next und Qwen4 Q8_0** jeweils nur den passenden MTP-Kopf, Minimum 0 oder 1, Maximum 3 und anschließend 4 prüfen. Zunächst Text ohne Projektor, dann Text mit geladenem Projektor im leeren Chat, danach Bild und Textfolge im selben Chat und zuletzt einen frischen Textchat ohne Modellneustart. Die bestehende Medienlogik bleibt erhalten. Bei einem Bild die tatsächliche Ausführung beobachten. Eine Freigabe beim Laden allein belegt keine sichere Anpassung nach Bildverarbeitung.

Für eine belastbare Messung die entscheidenden Läufe mindestens dreimal in wechselnder Reihenfolge wiederholen. Laufkennung, Engine, Dateinamen, Batchgrößen, Kontextbelegung, Zeit bis zur ersten sichtbaren Antwort, Antwortqualität und bereinigte Serverlogs festhalten. Private Texte, Schlüssel und Pfade weglassen. Die früheren **292,51 / 27,64 tok/s** für Nano stammen aus Test34. **Rund 380 / 30 tok/s** für Muse mit DFlash-2 sind ein Vulkan-Orientierungswert. Beide Vergleiche erfordern identische Aufgaben.

Bei einem Absturz, einer falschen Fortsetzung oder einem HIP-Fehler abbrechen und die erste Fehlermeldung sichern. Bei Nano auf die zuvor funktionierende physische Batchgröße 512, das [revidierte Test34](TEST34_STUDIO.md) oder Stock zurückgehen. Die bekannte 8.192-Konfiguration aus Test33 gehört nicht zum Einstieg. Bei Muse bleibt die funktionierende Vulkan-Engine der Rückweg.
