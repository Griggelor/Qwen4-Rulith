# Test67 · Nano DFlash2 offline prüfen

Dieser CPU-Test deckt Teile von [F0 bis F2](../../../docs/NANO_BACKLOG63.md) ab. Die Live-Pfade für Nano, MTP, Bilder und andere Modelle bleiben unverändert. Die Referenz benötigt Python ab 3.11 und die drei vorhandenen Dateien `metadata.json`, `check.py` und `state_r6.py` aus [Test63](../../test63/f0/README.md). Sie lädt nichts aus dem Netz.

Vom Repository-Stamm aus starten.

```sh
python3 verification/test67/f0_67/preflight.py
python3 verification/test67/f0_67/test_f0_67.py
```

Wer die privaten Dateien bereits lokal hat, kann die optionalen Prüfungen getrennt oder gemeinsam ergänzen.

```sh
python3 verification/test67/f0_67/preflight.py config.json model.safetensors
python3 verification/test67/f0_67/preflight.py --tokenizers ziel/tokenizer.json draft/tokenizer.json
```

## Was geprüft wird

- **F0.** Die festgeschriebene TensorFold-Revision enthält 81 BF16-Tensoren mit 921.720.064 Parametern. Die Prüfung umfasst das vollständige Metadatenobjekt, Konfiguration, ID-Vorgaben, Lizenzvermerk und lückenlose Bytebereiche. Mit lokalen Dateien prüft das Programm beide SHA-256-Werte und den tatsächlichen Header. Es liest erste und letzte Zeilen aller Tensoren und vergleicht ein dichtes FC-Produkt mit direkt gelesenen Spalten. Safetensors speichert [Ausgang, Eingang] zeilenweise. Bei GGML läuft die Eingangsachse am schnellsten. Die Bytes werden für diesen Vergleich in derselben Reihenfolge gelesen.
- **F1.** `collect` ordnet eintreffende Zeilen anhand von Slot, Generation, absoluter Position und Quelle. Die vier normalisierten Mixer-Eingänge 1/11/20/30 entsprechen den Blöcken 0/10/19/29. Der abschließende Readout liefert Block 39. Fehlende, doppelte, veraltete oder gekürzte Zeilen scheitern auch an Teilbatch- und Bildgrenzen. Pro Position gehen 15.360 Werte in die Projektion auf 3.072 mit anschließender RMS-Norm. Der Cache behält nur die projizierten K/V-Paare.
- **F2.** Ein Anker und 15 Masken mit ID 999 durchlaufen alle fünf Schichten. Die Referenz berechnet K/V-Injektion, Q/K-Norm, RoPE in Schichten 0–3, gruppierte kausale Faltungen auf beiden Seiten von Attention und MLP, bidirektionale Attention mit 24 Q- und 8 KV-Köpfen à 128, Residuen und SwiGLU. Erst danach wird die Länge der Ausgabe gewählt. Der Test kontrolliert die 32 IDs und 1.024 Übergangswerte jeder Selektorzeile sowie den Greedy-Pfad. Position 1 liest den Anker als Vorgänger.
- **Zustand.** Nur bestätigte Präfixe gelangen in die Historie. Tests umfassen alle Annahmelängen 0–16, Restore, Fehler während eines Blocks, erneuten Aufbau und die Grenzwerte 4.095/4.096/4.097 sowie 16.383/16.384/16.385. Geht beim Zurücksetzen benötigte Historie verloren, verlangt das Modell der Zustandsverwaltung einen Replay.

## Was die Ergebnisse bedeuten

Bei 16.385 historischen Schlüsseln verliert der frühere 16k-Ring Position 0. Bei gleichmäßiger Attention und nur einem von null verschiedenen Wert an dieser Position liefert die volle fünfte Schicht im Test 1, der Ring 0. Damit ist eine allgemeine Gleichwertigkeit widerlegt. Vier 4k-Ringe und eine volle fünfte Schicht mit 131.072 Positionen benötigen rechnerisch 576 MiB BF16-KV vor Padding und Arbeitsbereichen. Der Langtest teilt wiederholte Testwerte im Arbeitsspeicher.

Die 16 Tests verwenden Python-Gleitkommawerte, synthetische dünn besetzte Matrizen in Originaldimensionen und vorbereitete Bildmerkmale. Beim lokalen Fenster zählt die Abfrage selbst mit, alle späteren Blockzeilen bleiben sichtbar. RoPE koppelt die beiden Kopfhälften. Diese Annahmen, die tatsächlichen Abgriffe und die numerische Parität mit TensorFold und HIP müssen am echten Modell geprüft werden. Der optionale Tokenizer-Vergleich bescheinigt nur identische JSON-Exporte mit vollständiger eindeutiger ID-Belegung. Er kann abweichende oder aufgefüllte Formate ablehnen. Die Übereinstimmung mit dem laufenden Zielmodell bleibt offen.

Ohne private Eingaben bleiben Gewichte und Tokenizer ungeprüft. Der Lizenzvermerk lautet „other“. Gewichtsweitergabe und aktiver Loader bleiben gesperrt. Es gibt keine automatische Zuschaltung, Geschwindigkeitsmessung oder stochastische Verkettung mit MTP.
