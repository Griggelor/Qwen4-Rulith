# Test56 · Flash Next mit automatischem Drafterwechsel

[Studio-Paket und Prüfsummen](PORTABLE.md) · [Prüfstatus](STATUS.md) · [Reproduktion](../verification/analysis56/README.md) · [Änderung gegenüber Test55](https://github.com/Griggelor/Qwen4-Rulith/compare/test55-auto-media-replay...test56-automatic-dual-vision)

## So startest du in Studio

1. Beide ZIP-Dateien nacheinander in einen neuen Ordner entpacken. In Unsloth Studio den Unterordner `hip` wählen. `.kpack` bleibt auf derselben Ebene wie `hip`. Den bisherigen Test55-Ordner aufbewahren.
2. Flash Next mit einem Slot und dem vorhandenen Vision-Projektor laden. Temperatur **0,6** kann bleiben. Entferne für die automatische Suche die beiden alten Modellpfade samt Typen, also `-md …`, `--spec-draft-model …` und beide `--spec-type …`. Ein expliziter Einzelkopf hat Vorrang. Alte `Q4R_DMTP_*`-Versuchseinstellungen entfernen.
3. Im Verzeichnis der ersten GGUF-Zieldatei je einen kompatiblen MTP-Kopf und einen [freigegebenen DFlash2-Q8_0-Kopf](../verification/test45/sidecars.py) belassen. Die bekannten Namen `mtp-Qwen3.8-Flash-Next-lr512-ownhead.gguf` und `Qwen3.8-Flash-Next-DFlash2-Q8_0.gguf` passen zum Suchfilter. Der Server lädt nichts herunter. Die übrigen GPU-, KV-, Kontext- und Direct-Read-Einstellungen bleiben im Studio-Profil. Der Paarbetrieb schränkt einzelne Cachefunktionen ein.
4. Im Serverlog nach `Q4R_LOAD56 mode=dual` und danach `Q4R_MODE56` suchen. Ein neuer Studio-Start nach einem Fehler kann andere Argumente haben. Immer den letzten Prozess prüfen.

Alternativ akzeptiert der Parser die bekannte Doppelangabe mit beiden Typen und beiden eindeutig zugeordneten Dateien. Zum gezielten Test eines einzelnen Kopfes nur dessen Typ und Datei angeben. `--spec-type none` ohne Draft-Pfad erzwingt die reine Zielrechnung. Ein einzelner MTP-Kopf bleibt ein Einzelkopf, auch wenn daneben DFlash2 liegt und MTP ausdrücklich ausgewählt wurde.

## Was automatisch wechselt

| Eingabe | Aktiver Pfad bei zugelassenem Paar | Erkennbar im Log |
| --- | --- | --- |
| Reiner Text mit oder ohne geladenen Projektor | Das Zielmodell prüft je Block Vorschläge von MTP, DFlash2 oder Wörterbuch. Es kann direkt weiterrechnen. | `mode=dual image=0 audio=0` in den jeweiligen Feldern |
| Bild oder weiterhin übermittelte Bildhistorie | MTP erhält den Slot. Die Bildverarbeitung übernimmt der Projektor mit dem Zielmodell. DFlash2 und der Textindex bleiben außen vor. | `mode=mtp image=1` |
| Audio, Audiostream oder unklarer Medienblock | Der medienfähige Einzelpfad erhält den Slot, soweit die Modellkombination den Eingang unterstützt. | `mode=mtp` mit `audio=1` oder `unknown=1` |
| Folgender reiner Text ohne Medienhistorie | Das Paar übernimmt wieder. | `mode=dual changed=1` |
| Anfrage mit Logprobs, Backend-Sampling oder unpassenden Paareinstellungen | Übergabe an den bisherigen Einzelpfad mit dessen Funktionsgrenzen. | `mode=mtp` |
| Knappes Speicherbudget nach dem Laden | DFlash2-Proben pausieren. Bleibt der Druck an der nächsten Anfragegrenze bestehen, übernimmt MTP. | `pressure=1` |

Ein Projektor allein zählt nicht als Bild. Auch ein Satz über ein Bild ist Text. Entscheidend sind die MTMD-Blöcke einschließlich gespeicherter Platzhalter. MTP und DFlash2 bleiben im Paar geladen. Beim Wechsel der Anfrageart gibt der Server nur den MTP-Treiber an den bewährten Einzelpfad ab und nimmt ihn später wieder zurück. Er wechselt nur bei freiem Slot, verwirft dabei alle drei Präfixzustände und baut die neue Anfrage sauber auf. Die erste Antwort nach einem solchen Wechsel kann deshalb mehr Prefill benötigen. Es gibt keine automatische Modellinstallation und kein Entladen der Gewichte zur Laufzeit.

## Voraussetzungen und Rückfall

Die automatische Paarwahl gilt für lokale Windows-Starts mit Flash Next, GPU-Offload, genau einem Slot, ohne LoRA, Control Vector, abweichende Metadaten oder Idle-Sleep. Der Parser ignoriert Projektor-, Teil-, Ziel- und Linkdateien bei der Suche. Für MTP prüft er die Flash-Geometrie und genau eine NextN-Schicht. DFlash2 muss einem von zwei SHA-256-Werten entsprechen. Beim Laden prüft der Server die Datei erneut und kontrolliert unter anderem Modellfamilie, Kontext, Vokabular, Schichtabgriffe, Blockgröße, Fenster und Rücknahmefähigkeit. Die reguläre Paarwahl verlangt Draft-Minimum 0 oder 1, Maximum 1 bis 7, mindestens acht Zeilen Batch und effektiven Microbatch sowie eine endliche, nicht negative Temperatur. Das separate probabilistische Draft-Verfahren und synthetische Akzeptanz sind ausgenommen.

Bei genau einem MTP und mehreren passenden DFlash2-Dateien bleibt MTP aktiv. Ohne MTP kann ein eindeutig passender DFlash2 allein arbeiten. Bei mehrdeutigem MTP erzwingt die Suche keine Wahl. Die explizite Doppelangabe benötigt zwei verschiedene Pfade und einen eindeutig erkannten MTP. Unverträgliche Pfadkombinationen können den Start verweigern.

Nach Ziel- und Projektorinitialisierung vergleicht der Server freien Speicher und geschätzten Bedarf. Er addiert Geräte- und Systemspeicher bei gemeinsam genutztem RAM nicht. Die Reserve beträgt mindestens 2 GiB und mindestens 15 Prozent des betrachteten Pools. Zum Bedarf zählen beide Dateien, pro Kontexttoken mindestens 64 KiB, Logits, Arbeitsraum und ein zusätzlicher GiB. Das ist eine Heuristik. Bei fehlender Zulassung oder abfangbarem Fehler während der Paarinitialisierung versucht der Server den einzelnen MTP-Kopf. Diese Entscheidung bleibt bis zum nächsten Modellstart bestehen. Während der Generierung prüft er den freien Speicher alle 32 Paarzyklen und vor jeder Anfrage. Unter 2 GiB pausieren DFlash2-Proben, ab 4 GiB dürfen sie zurückkehren. Ein beschädigter laufender Kontext wird gesperrt und benötigt einen Neustart.

Im Paarbetrieb bleiben das exakte residente Präfix und der gemeinsame Wiederherstellungspunkt verfügbar. Die Einzelkopf-Serializer für RAM, externe Slotdateien und gewöhnliche Kontext-Checkpoints können die drei zusammengehörigen Zustände nicht abbilden. Für den Paarbetrieb sind diese Funktionen sowie Context Shift und das freie Versetzen von KV-Abschnitten abgeschaltet. Das gilt auch während einer vorübergehenden MTP-Übergabe. Ein expliziter MTP-Einzelstart behält die bisherigen Grenzen und Einstellungen. Muse und Nano behalten die [Test55-Pfade](BUILD55.md).

## Entscheidung je Textblock

Das Zielmodell zieht mit den eingestellten Samplern genau bis zur ersten Abweichung oder bis zum Endtoken. Bei einem vollständig passenden Block folgt ein Bonus-Token. Die Köpfe schlagen deterministisch vor. Temperatur, Seed und Grammatik des Zielmodells bleiben erhalten. Die Samples stimmen bei identischen Ziel-Logits und identischem Samplerzustand mit der direkten Ziehung überein. Unterschiedliche Batchgrößen können auf echter Hardware Rundungsabweichungen erzeugen. Der medienfähige MTP-Einzelpfad verwendet weiterhin sein vorhandenes Sampling.

Die Steuerung beginnt mit einer Direktmessung und bewertet die vollständige Zeit je ausgegebenem Token. Sie berücksichtigt Vorschlag, Zielprüfung, Rücknahme und in diesem Zyklus ausgeführte Nacharbeit. Die gleitende Kostenschätzung gewichtet neue Beobachtungen mit 25 Prozent. Ein Wechsel braucht rund sechs Prozent Kostenvorteil. Versuchsblöcke sind auf höchstens einen pro vier abgeschlossenen Messblöcken begrenzt. Varianten mit mehr als 25 Prozent Mehrkosten gegenüber der direkten Ausgabe pausieren für 32 geeignete Gelegenheiten. Kontextbereiche wechseln bei 16.384, 65.536, 131.072 und 200.000 Tokens. Eine neue Anfrage beginnt mit frischen Messwerten. Kurze Antworten können enden, bevor beide Köpfe an der Reihe waren.

Die bisherigen Flash-Grenzen bleiben erhalten. Neuronale Vorschläge reichen bis drei Tokens, Wörterbuchvorschläge abhängig von konfigurierten und tatsächlich reservierten Kapazitäten bis sieben. DFlash2 rechnet seinen trainierten Achterblock. Nur das jeweils erlaubte Präfix gelangt zur Zielprüfung. Ein Wörterbuchtreffer erhält eigene Rückmeldung und belastet die Messwerte des verdrängten Kopfes nicht.

Während DFlash2 pausiert, kann der Server die bestätigten Eingaben seiner fünf Zielschichten puffern. Die Grenze liegt bei 32 Zeilen und 16 MiB. Vor DFlash2, Checkpoints, Präfixfortsetzung und bei Erreichen der Kapazität holt der Server die Zeilen positionsgenau nach. Bei ungeeigneter Geometrie bleibt die sofortige Verarbeitung aktiv. Zeit für das Nachholen erscheint in dem Zyklus, in dem sie tatsächlich anfällt. Das kann einzelne Probezeiten beeinflussen.

## Nachweis im Log

| Eintrag | Aussage |
| --- | --- |
| `Q4R_SPEC56 candidate=1` | Zwei Kandidaten gefunden. Die ältere Meldung `selected=mtp` beschreibt den primären Kopf. |
| `Q4R_MEMORY56` und `Q4R_LOAD56` | Zulassungsbudget und tatsächliche Auswahl. `fallback=budget`, `metadata`, `driver` oder `exception` erklären eine Ablehnung. |
| `Q4R_ENGINE55 owner=dual` | Beide Treiber wurden initialisiert. |
| `Q4R_MODE56` und `Q4R_MEDIA55` | Modus, Wechsel, Medien und Sampling je Anfrage. `sampled=1` bedeutet positive Temperatur. |
| `Q4R_DUAL_READY` und `Q4R_DUAL_PREFIX` | Betriebsbereitschaft nach Prefill und Zahl wiederverwendeter Tokens. |
| `Q4R_DUAL_CYCLE` | Begrenzte Beispiele abgeschlossener Zyklen. 0 steht für direkte Ausgabe, 1 für MTP, 2 für DFlash2, 3 für Wörterbuch. Erst `proposed>0` belegt Vorschläge, `accepted>0` ihre Übernahme. |
| `Q4R_DEFER56` und `Q4R_DUAL56` | Nachführmodus, kumulativ erfasste und nachgeholte Zeilen, ausstehende Zeilen, Spitzenwert und Zeit. Ein verworfenes Präfix leert den Puffer. |
| `Q4R_END55`, `Q4R_ROUTE45` und `Q4R_ROUTE55` | Abschluss und verfügbare Gesamtzähler. Die begrenzten Zyklusbeispiele eignen sich nicht für eine Gesamtquote. |

Zum Vergleichen startet `Q4R_DUAL56=0` ohne neues Paar. `Q4R_DEFER56=0` behält das Paar mit unmittelbarer DFlash2-Nachführung. `Q4R_TEST56=0` stellt die Auswahl aus Test55 einschließlich des expliziten Greedy-Experiments wieder her. Die bisherigen Vetos für Profil, Test53, Test55, Automatik und Medien gelten weiter. Schalter nur für gezielte Vergleiche setzen. Der Normalbetrieb braucht keine neue Variable.
