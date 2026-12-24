# Test67 auf der Radeon · Studio und gfx1151

[Prüfsummen](PORTABLE.md) · [Vergleich der 49 Arbeitspakete](COVERAGE67.md) · [Acht Arbeitsbereiche](TEST67.md) · [Kerneldetails](../verification/test67/DEVICE67.md)

Das ursprüngliche [Test67 Nano Complete](START_HERE.md) hat die neuen Kernel in der HIP-DLL. Es behält die bisherigen Rechenwege bei, bis Ergebnisgleichheit und Laufzeiten auf der Radeon gemessen sind. Der bisherige Schalter `Q4R_TRIAL67=check` fordert beim separaten Nano-Stamm Zusatzrechnungen mit abgeschalteten Graphen an. Diese Kosten würden einen Geschwindigkeitsvergleich verfälschen.

## Direkt in Studio

Jedes ZIP genügt für sich. Studio und alten Server vollständig beenden. Jeweils in einen eigenen Ordner entpacken und in Unsloth Studio dessen `hip` wählen. `.kpack` daneben lassen. Keine Dateien zwischen Varianten kopieren. Alte Testvariablen im Startprozess entfernen, insbesondere `Q4R_TRIAL67`, `Q4R_RADEON67` und `GGML_CUDA_DISABLE_GRAPHS`. Auch der Wert 0 des letzten Schalters kann Graphen verhindern. Keine persistenten Systemeinstellungen nötig.

| Vollständiges ZIP | Was der Starter bei Nano anfordert | Zweck |
|---|---|---|
| [Test67-Radeon-Check.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343/artifacts/17756786921) | P1/P2, kurze Experten, GDP, vollständiger Kopf und Index im Prüfmodus, Graphen aus | Vergleich mit der Referenz. Zeitwerte sind Diagnosewerte. |
| [Test67-Radeon-Control.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343/artifacts/17757850252) | PAIR54 und W1_60 | Vergleich für den Prefill. |
| [Test67-Radeon-Prefill.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343/artifacts/17756861804) | Control plus gemeinsame QKV-Berechnung P1 und getrennte W2-Warteschlangen P2 | Gemeinsamer Effekt der beiden Prefill-Kernel. |
| [Test67-Radeon-Fast.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343/artifacts/17757895009) | Prefill plus E1/E2, serielles GDP, vollständiger Entwurfskopf und I2/I3, Graphen zulässig | Kombinierter Versuch ohne Referenzrechnung. |

Nano UD-Q4_K_XL mit dem bisherigen separaten Q8_0-MTP-Kopf, GPU-Offload und einem Slot laden. BF16 mit FP32-Akkumulation für Bilder, Wörterbuch und Mischketten bleiben erhalten. Für die Textmessung identische Einstellungen, Batch und Microbatch jeweils 2.048. Keine wiederhergestellten Slots, keine Präfixübernahme. Bei Warnung, Abbruch, falschen Ausgaben oder ausbleibender Folgeantwort zum getrennten Originalordner zurückkehren. Nur Tests ohne produktive Schreibaktionen.

1. **Check** mit einem kurzen Text und dann einem neuen Text mit z. B. 4.096–8.192 tatsächlich verarbeiteten Promptpositionen laufen lassen. Die Referenz bleibt maßgeblich. Den vollständigen Prozessabschluss, Vergleichsmarker, nächste Antwort und Abbruch prüfen. Auch mit 512 und 1.024 Zeilen pro Block prüfen. Bilder und Werkzeugverläufe gesondert testen.
2. **Control gegen Prefill** mit identischem Text und fester Ausgabezahl abwechseln. Beide halten die gekoppelte W1/W2-Verarbeitung mit `Q4R_NANO_PAIR54=1` und `Q4R_NANO_W1_60=1` konstant. Das ermöglicht die Kachelbreite 64 auch bei 512 und 1.024 Zeilen. Nur Prefill fügt P1 und P2 hinzu. Für Einzelmessungen in Prefill jeweils genau einen Schalter auf 0 setzen, `Q4R_NANO_P1_67` oder `Q4R_NANO_P2_67`. Diese absichtlichen Abweichungen separat auswerten.
3. **Fast gegen Nano Complete** nach bestandenen Prüfungen mit dem gleichen Verlauf vergleichen. Neben dem gesamten Prefill zählen die anschließende Generierung, Akzeptanz von MTP und Wörterbuch sowie die Antwortqualität. Dieser Vergleich enthält auch die veränderte W1/W2-Einstellung.
4. **Langlauf** gemäß [Messprotokoll](BENCHMARK_PROTOCOL.md) mit 262.144 Slotkapazität, 131.072 frischen Textpositionen und mindestens 512 Ausgabetokens im selben Lauf. Ziel 2.000 Promptpositionen/s und 50, später 70 Ausgabetokens/s. Für I2 zusätzlich über 131.072 belegte KV-Spalten gehen. Mindestens drei abwechselnde Paare je Vergleich. Kalt und warm trennen. Den bisherigen Bildlauf mit neun Bildern und einem nachgereichten Bild separat wiederholen.

## Was das Serverlog belegt

`Q4R_RADEON67 profile=Fast requested=1` bestätigt die Einstellung im Kindprozess. Bei Check sind 13, bei Control 2, bei Prefill 4 und bei Fast ohne Kostentabelle 11 Profilwerte angefordert. `Q4R_RADEON67_SKIP` bedeutet, dass die bisherigen Regeln gelten. Der Starter prüft das lokale GGUF anhand der Nano-Metadaten. Bei unbekannten, beschädigten oder zu großen Metadaten bleibt die Basiskonfiguration. Die eigentliche Zulassung erfolgt anschließend an der jeweiligen Rechenoperation.

| Marker | Erforderliche Situation |
|---|---|
| `Q4R_P1_67` | Gemeinsames Q8_0-QKV-Raster, genau 512, 1.024 oder 2.048 Zeilen. Maßgeblich ist die einzelne Matrix. |
| `Q4R_P2_67` | Gekoppelte MXFP4-Experten, zehn Routen, 17–2.048 Zeilen und passende Kachelbreite. |
| `Q4R_E67 route=w1` bzw. `w2` | Kurze Expertenprodukte mit zwei bis vier Zeilen. |
| `Q4R_GDP67` | Passende Gruppe von Projektionen, eine bis vier Zeilen. In Check auf `checked=1` achten. |
| `Q4R_HEAD67` | Vollständiger Q8_0-Entwurfskopf mit 262.144 Zeilen, eindeutige MTP-Herkunft. Modus 1 in Fast, 2 in Check. |
| `Q4R_INDEX67` | Ab 65.536 KV-Spalten Filterversuch, über 131.072 bis 262.144 zweiteilige Auswahl. Entscheidend ist `cols`. |

`enqueue=1` bzw. `enqueued=1` zeigt den gewählten Aufrufpfad. Meldungen sind teils auf die erste Form einer Klasse beschränkt und können bei Graphaufzeichnung entstehen. Sie liefern keine Zahl abgeschlossener GPU-Aufrufe. In Check für P1/P2 zusätzlich `Q4R_CHECK67 route=qkv` und `route=paired` mit `equal=1` und passender Zeilenzahl verlangen. Für E1/E2 entsprechend `w1` und `w2`. Beim Kopf auf `mismatches=0`, beim Index auf `checked=1` achten. Fehlende Klassen bleiben offen. Eine gleiche Indexmenge ersetzt keine Kontrolle der Logits und Folgetokens.

`Q4R_OVERRIDE67` nennt abweichende Vorgaben. Check stoppt bei einem direkten Konflikt. `Q4R_INHERITED67` meldet mögliche Wechselwirkungen ohne Werte. Beispielsweise kann LLAMA_MMB die QKV-Fusion und Q4R_N5_ROUTE_REUSE die W2-Route verdrängen. STRIX_MMVQ_I8 und STRIX_MMVQ_I8_CHECK sperren GDP bereits durch ihre Anwesenheit. Ältere Screen-Experimente können den Kopf verdrängen.

Die elf Vorgaben von Fast sind `Q4R_NANO_PAIR54=1`, `Q4R_NANO_W1_60=1`, `Q4R_NANO_P1_67=1`, `Q4R_NANO_P2_67=1`, `Q4R_NANO_E1_67=1`, `Q4R_NANO_E2_67=1`, `Q4R_GDP67=1`, `Q4R_HEAD67=exact`, `Q4R_NANO_TOPK62=1`, `Q4R_I2_67=1` und `Q4R_I3_67=1`. Wer nur das ursprüngliche Nano Complete verwendet, kann diese Einstellungen vor dem Studiostart in dessen Prozessumgebung setzen. Die Radeon-ZIPs ergänzen die automatische Modellprüfung im Starter und die Profilmeldung.

## Weitere Versuche mit nur einem ZIP

Alle vier Starter verstehen dieselbe prozesslokale Profilwahl. Für den Wechsel Studio vollständig beenden, den gewünschten Wert in PowerShell setzen und Studio aus genau dieser Sitzung starten. Bei Dateiauswahl in Studio bleibt das bereits entpackte Radeon-Paket ausgewählt. Im selben Fenster lässt sich die Vorgabe anschließend entfernen.

```powershell
$env:Q4R_RADEON67 = 'Prefill'
```

```powershell
Remove-Item Env:Q4R_RADEON67 -ErrorAction SilentlyContinue
```

- Zur Wahl stehen `Control`, `Prefill`, `Fast` und `Check`. Der Wert `0` unterdrückt die zusätzliche Profilauswahl. `Q4R_TEST67=0` sperrt auch Test67-Funktionen im Backend. Der Starter überschreibt keine expliziten Benutzervorgaben.
- `Parallel` fordert zusätzlich zum Fast-Profil GDP über zwei Streams an und deaktiviert Graphen. Zuvor für einen Referenzvergleich im Check-Profil `Q4R_GDP_PARALLEL67=1` setzen. Für die serielle Zeitkontrolle im Profil Parallel explizit `Q4R_GDP_PARALLEL67=0` vorgeben. Die Graphen bleiben aus. Diese absichtliche Abweichung erzeugt `requested=0` und wird außerhalb des automatischen Paarvergleichs ausgewertet.
- `Shadow` prüft die Vorauswahl am Entwurfskopf. `Shortlist` verändert die Vorschlagsverteilung, indem nur 2.048 nachgerechnete Kandidaten angeboten werden. Beide brauchen abgeschaltete Graphen und ersetzen den vollständigen Entwurfskopf. Erst nach Shadow und getrennter Qualitätskontrolle ausprobieren. Die Zielverteilung bleibt vollständig. `Q4R_HEAD67_BITS` wählt 1 oder 2 Bit, Vorgabe 2.
- Für P3 braucht Fast eine lokal gemessene `Q4R_PP_COST67`-Tabelle. Ohne Messwerte bleibt die Aufteilung erhalten. Check beobachtet mögliche Pläne. Kalibrierung mit `Q4R_PP_TIME67=1` nur separat nach [Anleitung](../verification/test67/DEVICE67.md). Den Timer im Messlauf entfernen. Der Planer braucht sowohl gemessene Zwischenblöcke als auch Endblöcke und kann bei aktiver Medienverarbeitung gesperrt sein.
- G2-Frühstart, kompakte Hostübertragung D2 und Live-DFlash-2 sind keine einschaltbaren GPU-Pfade dieses Builds.

## Optionale lokale Auswertung für die Entwicklung

Für Studio ist kein Skript erforderlich. Pro Log nur einen frischen Serverprozess erfassen. Der [Auswerter](../verification/test67/radeon/field_gpu.py) gibt feste Bezeichner und numerische Summen aus. Er trennt Anforderung, Aufruf, Vergleich und Rückfall. Die Rate für die Generierung zählt Schritte nach dem ersten aus dem Prompt gezogenen Token. Die Auswertung von Zeitwerten setzt vollständige, zur Anfrage passende Servermeldungen voraus.

```sh
python verification/test67/radeon/field_gpu.py check.log
python verification/test67/radeon/compare.py c1.log p1.log p2.log c2.log c3.log p3.log
```

Der [Paarvergleich](../verification/test67/radeon/compare.py) verlangt pro Log genau eine abgeschlossene Anfrage, gleiche verarbeitete Positionen und Generierungslängen sowie beide 2.048er-Aufrufmarker in Prefill. Er meldet Median und Spannweite der relativen PP-Ratenänderung. Auf identische Inhalte, Cachezustand, Sampling, Modellauswahl und Ausgabe muss separat geprüft werden. Keine privaten Rohlogs im Repository speichern.

[Starter](../verification/test67/radeon/select.hpp) · [Reproduzierbarer Paketbau](../verification/test67/radeon/build.py) · [Artefaktbelege](../verification/test67/radeon/artifacts.json) · [Windows und Scanner](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343) · [CPU und Logtests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559851321)
