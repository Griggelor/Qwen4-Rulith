# P3 · Offline-Planer

`planner63.py` verteilt ausschließlich die letzten beiden Stücke eines gegebenen zusammenhängenden Textsegments neu. Segmentgrenzen bleiben fest; Lücken können Medien darstellen. Vorherige Stücke, Reihenfolge, Gesamtumfang und Stückzahl bleiben erhalten. Die Obergrenze ist standardmäßig 2.048. Bei gesperrtem Segment (z. B. verweigerter Checkpoint oder später gekürzter Pass), fehlenden Messkosten oder Gleichstand bleibt der Ausgangsplan bestehen. Ungültige Eingaben werden abgewiesen.

Die Kosten müssen als gemessene, vergleichbare Zeit je exakter Stückbreite übergeben werden. Unbekannte Breiten sind keine Kandidaten; es gibt keine Extrapolation. Dieselbe Kostentabelle gilt für alle übergebenen Segmente. Unterschiedliche Positionen, Geräte, Eingaben oder Cachezustände nur gemeinsam planen, wenn die Kalibrierung dafür nachgewiesen ist; sonst getrennt aufrufen. Testdaten sind synthetisch und keine Gerätemessung.

`python t63/verification/test63/prefill/test_planner63.py` prüft die angeforderten Längen, Abdeckung, feste Bildgrenze, gesperrte Checkpoints und Kürzungen, fehlende Kosten und ungültige Pläne. **PASS:** 5 CPU-Tests. **NOT_RUN:** Integration, reale Kalibrierung, Ausgaben und Folgezustände auf GPU. Der Planer wird nicht automatisch angewendet.
