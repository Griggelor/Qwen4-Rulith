# R6 · Kandidaten aus bestätigtem Text

[CPU-Referenz](../verification/test63/replay/candidates_r6.py) · [Regressionen](../verification/test63/replay/test_candidates_r6.py)

Eine Instanz gehört zu einem Slot. Der Aufrufer muss Grenzen zwischen Rollen, Werkzeugen, Denkabschnitten und Medien sowie Rewind und Reset explizit melden. Jede Grenze verwirft den 16.384 Tokens langen Verlauf, gespeicherte Kandidaten und vorbereitete Treffer. Diese Trennung ist vor einem Engine-Einsatz am echten Template zu belegen.

- L1 sucht zuerst das längste passende Suffix von 8 bis 32 Tokens. Treffer und Fortsetzung dürfen die Anfrage nicht überlappen.
- R1 prüft trotz Hashkollision den gesamten Schlüssel. Die 4.096 Plätze halten je bis zu vier IDs mit getrennten Bestätigungs- und Ablehnungszählern. Mehrfache IDs im selben Angebot zählen einmal.
- R2 behält die Verteilung der ersten ein oder zwei MTP-Angebote. Eine deterministische Textfortsetzung hat Punktmasse eins. Die Kette endet spätestens nach drei Angeboten.
- R3 zählt Wiederholungen und Formatzyklen nur in ausdrücklich bestätigtem Text. Zahlenfolgen brauchen zusätzlich eine bestätigte Tokenisierung.
- M0 bereitet zwei mögliche Enden vor. Erst nach Bestätigung von Präfix, Version und Epoche ist ein Treffer einmalig nutzbar. Es gibt keine zusätzliche Ziehung.

Die synthetischen Kontrollen decken unter anderem Kollision, Rollengrenze, Ablehnungen, mehrere Slots und veraltete Vorarbeit ab. Reale Zielannahme, MTP-Nachführung nach Textschritten, Werkzeugergebnis und Gesamtzeit sind offen. Keine Aktivierung im Server.
