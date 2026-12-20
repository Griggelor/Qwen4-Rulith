# Test45 reproduzieren

Der [Windows-Workflow](../../.github/workflows/test45.yml) prüft den Vorgänger und die Quellstände, installiert das festgelegte SDK, verlinkt den Server und prüft die entpackte Auslieferung. Der [CPU-Workflow](../../.github/workflows/test45-cpu.yml) baut getrennt, lässt die unveränderten Zulassungsregeln in der Referenz aktiv und ändert die kleinen Muse- und Nano-Geometrien ausschließlich in wegwerfbaren Testkopien. Der zusätzliche Flash-Lader prüft ohne Zielmodell beide öffentlichen Q8_0-Köpfe. Dafür werden temporär Gewichte heruntergeladen. Sie verlassen den Runner nicht als Artefakt.

## Lokale Host-Prüfungen

Nach `verification/test44/prepare.ps1` und `python research/test45/stage.py work` steht der geprüfte Engine-Baum bereit. Die folgenden Befehle verwenden Python 3, g++ mit C++17 und UBSan. Sie laufen auch mit einem separat rekonstruierten, bytegleichen Quellbaum.

```sh
ENGINE=work/rulith/src/llama.cpp
python3 verification/analysis45/host.py "$ENGINE"
python3 verification/test45/flash_contract.py "$ENGINE"
Q4R_DUAL_SOURCE="$ENGINE" python3 verification/test45/dual_contract.py
python3 verification/test44/dictionary.py "$ENGINE" g++
python3 verification/analysis45/test_report.py
```

Der [Archivaudit](archive.py) benötigt das äußere Test45-Archiv, den GitHub-Digest ohne Präfix, den 40-stelligen Bau-Commit, den geprüften Quellbaum, das äußere Test43-Archiv und das native Test44-Archiv. Die Herkunft der Eingaben ist in [PORTABLE45](../../docs/PORTABLE45.md) festgehalten.

```sh
python3 verification/analysis45/archive.py Test45.zip "$DIGEST" "$BUILD_COMMIT" "$ENGINE" test43.zip native44.zip
```

## Einzelne Messläufe auswerten

`python3 verification/analysis45/report.py server.log` liest aus einer unveränderten UTF-8-Serverdatei nur numerische Test45-Meldungen. Pro Profil und Testfall eine getrennte Eingabe verwenden. Keine gemischten CI-Ausgaben oder wiederholten Logauszüge verwenden. Für ein öffentliches Ergebnis reichen die aggregierten Zahlen. Prompts, Dateipfade und Rohlogs bleiben lokal.

- `by_source_width` trennt die Quellen und angeforderten Breiten. `round_share` ist der Anteil an gemessenen Runden, `accepted_fraction` der Anteil angenommener Vorschläge. Eine Quelle ohne Angebote erhält keine künstliche Quote.
- `us_per_output_token` ist die Summe der erfassten Rundenzeiten geteilt durch die Summe der für diese Runden gezählten Ausgabetokens. Suchzeit steckt bereits in den Runden. Das Ergebnis enthält weder die gesamte Anfragezeit noch den Prefill. Start, letzte Runde, Abbruch und Wiederholungen können die Zählung gegenüber Client-Tokens verändern.
- `exact_copy_distance` betrachtet die Quellposition tatsächlich geprüfter exakter Kopien. Die Werte messen weder die Aufmerksamkeit des Modells noch die Akzeptanz von DFlash selbst. Eine Kopie in einem getrennten Lauf mit und ohne Wörterbuch vergleichen.
- `search` enthält Suchaufrufe und Mikrosekunden, verworfene oder nur beobachtete Kandidaten, Treffer der drei Zusatzverfahren und Wiederherstellungen. Für den Nettogewinn immer die Gesamtantwort bei sonst identischen Einstellungen heranziehen.
