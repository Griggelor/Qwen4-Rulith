# Test35 auf der Radeon 8060S · Muse und Nano

19. Dezember 2026 · [Paket und Prüfsummen](TEST35.md) · [Studio](TEST35_STUDIO.md) · [Plan für Test36](TEST36_PLAN.md)

**Muse G0 scheitert am Pre-Tokenizer `inkling2`.** Original-INT4 behalten. Die Gewichte und DFlash-2 konnten wir noch nicht testen. **Nano läuft ohne Draft mit 28,95 tok/s.** Die schnellste Antwort mit Auto-MTP erreicht 35,37 tok/s. Am Ende dieser Antwort werden besonders viele Vorschläge angenommen. Den größten Teil der Zeit beansprucht der Aufruf des Zielmodells.

## Was belegt ist

Vier vom Betreiber Test35 zugeordnete Serverlogs, ein Muse-Start und drei Nano-Prozesse mit vier abgeschlossenen Antworten. Die Kürzel bezeichnen hier Läufe, die gleich nummerierten Einträge im [Versuchsregister](TEST35_CANDIDATES.md) bezeichnen Entwicklungsideen. Die Nano-Prozesse enthalten Test35-Marker. Muse meldet den Basiskern `b1-a789d30` und bricht vor diesen Graphmarkern ab. Die Logs belegen keine vollständigen ZIP- oder Modelldigests. Private Texte, Rohlogs, IDs und lokale Pfade verbleiben außerhalb des Repositories.

| Prüfung | Status | Reichweite |
| --- | --- | --- |
| Muse INT4, Zielmodell allein (G0) | FAIL | GGUF-Metadaten gelesen, Vokabular abgewiesen, Exit 1 |
| Muse DFlash-2 (G2) | BLOCKED | Kein G2-Log. G0 muss zuerst laden und korrekt fortsetzen. |
| Nano MXFP4 MoE, Text ohne Draft (N0) | PASS | Zwei Antworten, darunter eine mit wiederverwendetem Präfix |
| Nano mit eingebautem MTP-Kopf (N3 und N4) | PASS | Zwei Antworten mit adaptiven Vorschlägen und Verifikation |
| Tatsächliche Tiefe 4, kontrollierter Geschwindigkeitsgewinn, quantisierte Parität, 200K | NOT_RUN | Kein entsprechender Vergleich in diesen Daten |

Bei Nano enden die Anfragen mit abschließenden Zählern und Slot-Freigabe. Die späteren Prozessmeldungen `reason=killed exit_code=1` sind gesondert zu behandeln. Die Ursache des Beendens bleibt offen. In den vier Antworten ist kein HIP-Abbruch zu sehen.

## Muse · erster Fehler und Lücke im Test

Nach rund **0,47 s** meldet der Loader `error loading model vocabulary: unknown pre-tokenizer type: 'inkling2'`. Zu diesem Zeitpunkt sind MTP und DFlash aus. Eine belastbare Aussage über die Ausführung der INT4-Matrizen, VRAM-Bedarf, Prefill oder Drafting ist noch nicht möglich.

| Feld | Aus dem fehlgeschlagenen Start |
| --- | --- |
| Ziel | `Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`, GGUF V3, `muse-glimmer`, 14,60 GiB, 4,50 BPW, 313 F32 und 418 Q4_K |
| Modell | 52 Blöcke, Breite 6.656, FFN 19.968, 32 Query- und 2 KV-Köpfe, K/V 128, lokales Fenster 2.048 |
| Vokabular | `tokenizer.ggml.model=gpt2`, `tokenizer.ggml.pre=inkling2`, 202.048 Token, 439.802 Merge-Einträge |
| Sondertoken | BOS 200000, EOS 200001, EOT 200008, PAD 200018. BOS hinzufügen, EOS und SEP nicht automatisch hinzufügen. |

Die [Veröffentlichung von Meta](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF) beschreibt das trainierte INT4-Modell im GGUF als Q4_K. Der Dateiname und die Metadaten passen dazu. Für diesen Fehler gibt es keinen Anlass, auf BF16 zu wechseln, Gewichte neu zu laden oder den GGUF-Header umzuschreiben.

Der [eingebundene Vokabularloader](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/llama-vocab.cpp#L2722) kennt diesen BPE-Zweig auch nach den lokalen Änderungen nicht. Der bisherige [synthetische CPU-Test](../verification/test35/muse_smoke.py#L41) lädt vier kleine F32-Blöcke mit `tokenizer.ggml.model=llama`. Er prüft den Graphen, überspringt damit aber den fraglichen BPE-Zweig. Der erfolgreiche Test und der Startfehler sind vereinbar.

[llama.cpp am geprüften Stand](https://github.com/ggml-org/llama.cpp/blob/f863e4313525bee97d44bd79749cb347f129d511/src/llama-vocab.cpp#L3017-L3021) verwendet für `inkling2` die GPT4O-Vorzerlegung, initial keinen vorgegebenen BOS, `clean_spaces=false` und `ignore_merges=true`. Letzteres bevorzugt einen bereits existierenden vollständigen Token vor dem üblichen Zusammenführen. Anschließend gelten die [expliziten Sondertoken aus dem GGUF](https://github.com/ggml-org/llama.cpp/blob/f863e4313525bee97d44bd79749cb347f129d511/src/llama-vocab.cpp#L3293). Ein bloßer GPT4O-Alias würde diese Semantik ebenso verfehlen wie ein global abgeschaltetes BOS. Die Regex-Implementierungen der beiden Quellstände unterscheiden sich. Der Nachweis erfordert gleiche Token-IDs mit der Referenz.

## Nano · vollständige Antworten

Ein Slot, Text ohne Projektor, 42/42 Schichten auf der GPU, Flash Attention, eingestelltes Fenster 262.144, K und V jeweils F16 für Ziel und vorhandenen Draft. Sampling mit Temperatur 0,6, Top-k 20, Top-p 0,95, Min-p 0 und Präsenzstrafe 1,5. Die belegte Länge liegt nur bei rund 9–11K.

| Lauf | Batch / physisch | ctx am Ende | Cache / frisch | Prefill s | Prefill tok/s | Ausgabe / zeitbewertet | Decode s | Decode tok/s | Differenz zu N0 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| N0 kalt | 2.048 / 2.048 | 9.311 | 0 / 9.183 | 30,018 | 305,92 | 129 / 128 | 4,439 | 28,84 | — |
| N0 Anschluss | 2.048 / 2.048 | 10.125 | 9.311 / 21 | 0,214 | — | 794 / 793 | 27,370 | 28,97 | — |
| N3 Auto, Max. 3 | 2.048 / 2.048 | 10.235 | 0 / 9.332 | 28,554 | 326,82 | 904 / 903 | 25,531 | **35,37** | +22,2 % |
| N4 Auto, Max. 4 | 2.048 / 512 | 10.872 | 0 / 9.332 | 31,192 | 299,18 | 1.541 / 1.540 | 48,964 | **31,45** | +8,6 % |

Aus den finalen `Q4R_REQUEST`-Zeilen folgen Prefill = `1000 × pp / pp_ms` und Decode = `1000 × (gen − 1) / gen_ms`. Der erste Ausgabetoken fällt in die Promptphase. N0 gewichtet ergibt 921 / 31,808591 s = **28,9544 tok/s**. N3 spart rechnerisch 6,26 ms, N4 2,74 ms je zeitbewertetem Token gegenüber N0. Die Summen aus Prefill und Decode betragen in Tabellenreihenfolge 34,457 / 27,584 / 54,085 / 80,156 s. Die Zeit bis zur ersten sichtbaren Ausgabe im Client wurde nicht gemessen.

**Das sind Einzelbeobachtungen.** Anfragen, erzeugte Inhalte, Antwortlängen und der physische Batch variieren. Gleiche Promptlänge beweist keine identische Aufgabe. Der [frühere Test34](TEST34_AUTO_ANALYSIS.md) nutzte für den langen Vergleich 25.274 frische Tokens und Q8_0-Zielcache. Daraus lässt sich weder ein Versionsgewinn noch ein Vorteil von F16 ableiten.

## Warum der MTP-Gewinn schwankt

| Aus den Abschlusszählern | N3 | N4 |
| --- | ---: | ---: |
| Vorschläge / angenommen | 723 / 420 | 1.150 / 617 |
| Annahmequote | 58,09 % | 53,65 % |
| Verifikationen | 483 | 923 |
| Vorschläge je Runde | 1,497 | 1,246 |
| Zeitbewertete Tokens je Runde | **1,870** | **1,668** |
| Mittlere Rundendauer | **52,86 ms** | **53,05 ms** |
| Sampler-Kopien behalten / gespart | 0 / 483 | 923 / 0 |
| Wiederherstellungen | 0 | 0 |

In beiden Fällen gilt exakt `gen − 1 = verifies + accepted`. Die mittlere Rundendauer unterscheidet sich um nur 0,19 ms. Der beobachtete Durchsatzunterschied entsteht rechnerisch fast vollständig durch mehr ausgegebene Tokens je Runde. Bei 53 ms pro Runde muss das Verfahren im Mittel rund **1,53 Tokens** liefern, um 28,95 tok/s zu erreichen. Für 40 tok/s wären bei gleicher Dauer 2,12 nötig. Das ist eine Rechengrenze, keine Prognose.

### Auto-MTP arbeitet in beiden Läufen

- `Q4R_AUTO35` zeigt `owner=1 leading_none=1 methods=2 eligible=1 effective=3 wide=0`. `Q4R_AUTO28_REQUEST` meldet `allowed=1 native=1 fixed=0`. Der Eintrag NONE vor MTP verhindert den kurzen Regler nicht mehr. Die ältere Profilanzeige allein wäre irreführend. In N0 bestätigen null Vorschläge und Verifikationen den Betrieb ohne Draft.
- Bei N3 und N4 sind 3 bzw. 4 initialisiert und für Rollback reserviert (10 bzw. 13 GDP-Ebenen). Beide verwenden den kurzen Regler mit höchstens drei Positionen. Der erste Wert `capacity=2` ist keine globale Begrenzung. In den ersten 32 protokollierten Ausführungen gibt es bei N3 für MTP-Breite 1/2/3 genau 5/14/9 Runden plus viermal Lookup mit Breite 3. N4 zeigt 9/14/9 MTP-Runden. Die Stichprobe ist kein Histogramm der ganzen Antwort.
- Die jeweils ersten acht Messungen je Tiefe melden für 1/2/3 bei N3 **35,04 / 40,30 / 26,80**, bei N4 **29,26 / 34,10 / 18,69 tok/s**. Tiefe 2 ist ein naheliegender Kontrolllauf. Ein festes Optimum lässt sich aus frühen, nacheinander gemessenen Abschnitten nicht ableiten.

### Bereits vorhandene Wiederverwendung

Der Server sucht in der bestätigten Tokenhistorie nach mindestens sechs identischen Tokens am Ende, vergleicht bis zu 16 und schlägt bis zu drei folgende Tokens vor. Das Zielmodell prüft sie. Der Index wird je Anfrage neu angelegt. Frühere Chatteile können über den mitgesendeten Kontext einfließen. Ein dauerhaftes Wörterbuch existiert hier nicht.

| N3, Herkunft | Runden | Vorgeschlagen | Angenommen | Quote |
| --- | ---: | ---: | ---: | ---: |
| Lookup laut `Q4R_RESULT32` | 90 | 183 | 173 | **94,54 %** |
| Rest nach Abzug, eingebauter MTP-Kopf | 393 | 540 | 247 | 45,74 % |

483 Suchen ergeben 94 Treffer und 90 geprüfte Angebote. **18,63 % der Runden liefern 41,19 % der angenommenen Vorschläge.** Die Suche selbst summiert sich auf 428 µs. Die kumulierten 4,591 s bis zur Annahme enthalten weitere Arbeit. Aus der Differenz zur Gesamtdauer folgt keine isolierte MTP-Geschwindigkeit. Kopierte Runden sind im Code vom Training des MTP-Schätzers getrennt.

Die neun N0-Fortschrittsfenster liegen bei 28,8–29,2 tok/s. N3 schwankt in acht Fenstern zwischen 26,8 und 55,4, N4 in 16 Fenstern zwischen 27,7 und 36,3. Nach 660 von 904 Ausgabetokens liegt N3 laut Server im Mittel bei **31,13 tok/s**. Zu diesem Zeitpunkt sind in 398 Runden 261 von 556 Vorschlägen angenommen (46,94 %). In den letzten 85 Runden sind es **159 von 167 (95,21 %)**. Der schnelle Schlussabschnitt hebt den Mittelwert erst auf 35,37 tok/s. Für diese Aufteilung wurden die kumulativen Zähler voneinander abgezogen. Wo genau in der Antwort Lookup den Ausschlag gab, lässt sich mit den vorhandenen Summen nicht beweisen.

### Wieso Maximum 4 weitere Funktionen ändert

Im rekonstruierten Test35-Stand greifen in `tools/server/server-context.cpp` mehrere Bedingungen. Sie lassen sich über [Quellstand](../source-lock.json), [Aufbau](../research/test35/stage.py) und [Patch](../research/test35/engine.patch) reproduzieren. Zeilen beziehen sich auf die fertig aufgebaute Datei.

1. Um Z. 2234–2293 akzeptiert der kurze Regler die Folge NONE, MTP. Der breite Nano-Regler fordert genau einen Listeneintrag MTP. Gleichzeitig verlangt `eligible29` eine **initialisierte** Obergrenze von höchstens drei. In N4 bleibt damit der kurze Regler aktiv, mehrere zusätzliche Optimierungen sind aus.
2. Um Z. 4517–4531 verlangt die zeitbasierte Bewertung `q4r_proposal29`. Davon hängt Lookup ab. N3 meldet `history=1 proposal=1 flash_clone_guard=1 rate=1 lookup=1`, N4 jeweils 0. Das zusätzliche Anpassen der Verteilung ist in beiden Fällen aus (`fit=0`).
3. Um Z. 6818–6840 kann Lookup die MTP-Wahl ersetzen. Die Absicherung von Sampler-Kopien und Wiederherstellungen folgt eigenen Prüfungen um Z. 8541–8643. Null Wiederherstellungen in diesen Logs rechtfertigen kein globales Abschalten. Der Zeitanteil der Kopien ist noch unbekannt.

### Wo sich Profiling lohnt

Summen der `Q4R_SERVER_WINDOW`-Fenster mit `draft_us>0`. Damit entfallen die großen reinen Promptfenster. Die Fenster decken 456 von 483 bzw. 912 von 923 Runden ab.

| Lauf | Fenster | Wandzeit s | Zielaufruf s | Draft s | Nachführung s | Sampling s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| N3 | 8 | 24,186 | 19,820 (81,95 %) | 2,955 (12,22 %) | 0,346 | 0,651 |
| N4 | 16 | 48,412 | 38,242 (78,99 %) | 6,462 (13,35 %) | 0,661 | 1,092 |

Die Host-Zeiten enthalten Wartezeiten und asynchrone Arbeit. Sie priorisieren die Prüfung des Zielmodells bei zwei bis vier Zeilen. Eine Zuordnung zu einzelnen HIP-Kernels erfordert weitere Messungen. Alle 123 `Q4R_GRAPH35`-Stichproben (19/32/72) zeigen für die erfassten Operationen `cpu=0 other=0 fenced=0`. Das schließt Synchronisation außerhalb dieser Marker nicht aus.

Beim kalten Prefill sehen wir vier volle Batches plus 991 bzw. 1.140 Zeilen für N0 und N3 und 18 volle Batches plus 116 für N4. Die Reduktion der letzten 991 Zeilen auf eine ist bei N0 protokolliert. Bei N3 und N4 zeigen die frühen `Q4R_CROP35`-Meldungen nur die Graphplanung mit 2.048 → 4 bzw. 512 → 5. Der tatsächliche Zeitgewinn bleibt offen. [Test36](TEST36_PLAN.md) trennt diese Messung von der Verifikation und vom Lookup.
