# GPU-Stichproben für Test73

Pro Aufruf ein vollständiges lokales Prozesslog mit einem Slot und unverändertem Startblock verwenden. Die aggregierte Ausgabe enthält keine Prompts, Pfade oder Aufgaben-IDs. Rohlogs lokal behalten.

```sh
python verification/test73/gpu73.py prozess.log
cd verification/test73
python -B -m unittest -v test_gpu73
```

Der Exitcode ist nur bei `OBSERVED` null. Dafür müssen beide Startmarker vorliegen, der Build zum lokalen `server.json` passen und mindestens eine GPU-Stichprobe eindeutig zugeordnet sein. `INCOMPLETE` zeigt fehlende Evidenz, `INVALID` widersprüchliche oder beschädigte Daten. Bei beiden sind die Zähler rein diagnostisch. Die Unit-Tests ersetzen den Buildpin durch einen synthetischen Wert.

| Auswahl bei regulärem Start | Erwarteter GDP-Pfad bei 2–4 geeigneten Zeilen |
| --- | --- |
| Fast, Check, Copy72, MTP72, Grid, NoDict und MTP1–3 | `gdp73` |
| Test73-Base und Test73-QKV72 | `gdp72` |
| Test72-Base | `gdp` aus Test70 |

`activation` zeigt die Startschalter und die daraus abgeleitete GDP-Stufe. Sie garantiert keinen Treffer. Control kann ganz ohne GDP und GPU-Stichproben bleiben. Explizite Vorgaben, Hostprofil und Vergleichbarkeit separat mit `field73.py` prüfen.

- `enqueue` zählt sporadische Hostmeldungen bei Zweierpotenzen je Form. Eine Aufnahme belegt kein Replay. Die Anzahl dieser Meldungen ist keine Aufrufzahl.
- `checks` zählt erfolgreiche Vergleichsmeldungen. Check verlangt für jede gemeldete GDP-Prüfform einen passenden Enqueue ohne Aufnahme. Bei GDP73 müssen Ergebnis, GDP72 und GDP70 mit den drei unabhängigen Projektionen übereinstimmen. Zeilen 2, 3 und 4 einzeln prüfen. Eine fehlende Form bleibt ungeprüft. Check enthält zusätzliche Referenzarbeit.
- `path_coverage` trennt beobachtete und zugeordnete Intervalle. `path_subsets_us` trennt direct, capture und replay. Die Zeiten sind Teilmengen von `groups_us`. Sie können weitere Arbeit im selben Messintervall enthalten. Jede Knotennummer trägt höchstens eine Markierung, mehrere Pfade am selben Knoten ergeben mixed.
- Die Zuordnung verlangt ein eindeutiges Hostfenster am Graphzeitpunkt und eine abgeschlossene Anfrage. Zeilenzahl allein identifiziert kein Fenster. Die Gruppe beschreibt die Hostrunde, nicht die interne Matrixform. Überlappungen, ungültige Samples, Abbrüche und wiederhergestellte Anfragen bleiben ausgeschlossen.

`OBSERVED` kann auch ohne GDP73-Treffer entstehen. Für Replay den konkreten Eintrag unter `…/replay/gdp73` prüfen. Gerätetests für numerische Parität, vollständige Ausgaben und vergleichbare Gesamtlaufzeit bleiben separat erforderlich. `speed_qualified` bleibt falsch.
