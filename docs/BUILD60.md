# Test60 für Unsloth Studio

**Windows x64 · Radeon 8060S · gfx1151** · [Download und Prüfsummen](PORTABLE.md) · [Prüfstatus](STATUS.md) · [Roadmap](ROADMAP.md) · [Messverfahren](BENCHMARK_PROTOCOL.md)

**Befund nach der Auslieferung.** Beide [Nano-Feldstarts](FIELD60.md) melden `Q4R_NANO60 active=0` trotz aktivem MTP. Der [Parser-Nachtest](TOOLS61.md) zeigt unvollständige Funktionsaufrufe mit positivem Abschlussstatus. Bei Schreibzugriffen Rückmeldung und gespeicherten Zustand prüfen. Die optionale Fortsetzung für eingehende Nachrichten behebt diesen Ausgabefehler nicht.

## Erstversuch

Das GitHub-Archiv und das darin liegende `Qwen4-Rulith_Portable_gfx1151_Test60-Studio.zip` in einen neuen Ordner entpacken. In Unsloth Studio den Unterordner `hip` wählen. `.kpack` bleibt direkt daneben. Frühere Installationen unverändert lassen. Modelle, Projektoren und Drafter kommen weiter aus der vorhandenen Installation. Der Standardlauf braucht keine Skripte oder zusätzlichen Einstellungen.

Im letzten gestarteten Serverprozess auf `Q4R_TEST60 build=50b2b7cdaf1ca51e83328af2f5f8dbbb7cb31d1e experimental=1 enabled=1` achten. Darunter erscheinen weiter Versionsmeldungen der älteren Schichten. Sie dokumentieren die übernommenen Funktionen. Der automatische Wiederanlauf nach einem Ladefehler kann eine andere Kombination laden.

| Reihe | Aufgaben in gleicher Reihenfolge wie bei Test59 | Woran man die Änderung erkennt |
| --- | --- | --- |
| Flash Next mit einem Slot | Reinen Text frisch und mit gleichem Anfang ausführen. Danach den zurückgespulten Bildverlauf, ein neues Bild und wieder einen reinen Textchat laden. | `Q4R_LOAD56 mode=dual` und passende `Q4R_PLACEMENT59` zeigen das geladene Paar. `Q4R_FLASH60_TOTAL` zeigt seine Arbeit. Bei Bildern auf `Q4R_VISION57`, `Q4R_VISION60` und den späteren Moduswechsel achten. |
| Nano mit Projektor | Kurzer Text, einzelnes Bild, langer Bildverlauf und ein langer Werkzeuglauf mit Folgeantwort. Auf gleiche Position, neue Eingabemenge und vollständige Ausgabe achten. | `Q4R_NANO60 active=1` meldet die Zulassung. `Q4R_NANO60_CHOICE` zeigt Auswahlblöcke und Messungen. `Q4R_NANO60_LOOKUP` unterscheidet Projektor und Medien. `Q4R_REPEAT58` bleibt relevant. |
| Muse Glimmer 1.5 | Echten Dateiausschnitt überarbeiten, danach neue Logik, strukturierte Antwort und freie Prosa prüfen. Modellfamilie im letzten Prozess verifizieren. | `Q4R_MUSE60`, `Q4R_MATCH49` und `Q4R_POSITION55` zusammen auswerten. `Q4R_MUSE60_SHADOW` zählt längere mögliche Treffer. Für Prefill gelten weiter die Muse-57-Zeitmessungen. |

Beide Archive getrennt aufbewahren. Für einen vollständigen Rückvergleich Studio wieder auf den bisherigen Test59-Ordner stellen. Innerhalb des neuen Pakets deaktiviert `Q4R_TEST60=0` die neuen Eingriffe. Die älteren Regler, der Test60-Baunachweis und die kompilierten Varianten bleiben vorhanden. Nur `0` und `1` als binäre Schalter verwenden. Nach jeder Änderung den Serverprozess neu starten.

## Was automatisch arbeitet

**Flash Next, reiner Text.** Der [Feldversuch](FIELD59.md) ergab in den ausgewählten Runden 36,49 t/s für MTP, 28,42 für den direkten Zielschritt und 19,98 für DFlash2. Diese Teilmengen unterscheiden sich. Sie motivieren den Start mit MTP-Breite eins, liefern aber keine Prognose für die Gesamtzeit. Test60 prüft nach jeweils 16 abgeschlossenen Modellrunden eine zulässige Alternative. Bei durchgehend verfügbaren Breiten bis drei und ohne Kopien kommt die erste direkte Probe in Runde 17 und die erste DFlash2-Probe in Runde 33. Kurze Antworten können ohne DFlash2-Vorschlag enden.

Der Regler vergleicht geglättete Gesamtdauer geteilt durch geglättete Zahl der ausgegebenen Tokens. Mindestens drei Beobachtungen und mehr als sechs Prozent Vorteil sind für einen Wechsel nötig. Bei Speicherdruck bleiben DFlash2-Proben gesperrt. Die [Test59-Speicherprüfung](VRAM59.md) und die Kontrolle der tatsächlichen Platzierung bleiben wirksam. Kopien trainieren den Modellvergleich nicht. Nach einem Aufgabenwechsel oder Wechsel des Kontextbereichs beginnt die Auswahl neu.

`Q4R_FLASH60_TOTAL` schlüsselt den Decode nach `owner=0` (Zielmodell), `1` (MTP), `2` (DFlash2) und `3` (Kopien) auf. `us` enthält bereits die in dieser Runde ausgeführte Nachführung. `catchup_us` niemals addieren. Die Nachführung kann durch frühere Arbeit verursacht worden sein. Die Dauer enthält weder Modellstart noch den gesamten Prefill. Unvollständige Antworten getrennt aufführen.

**Flash Next, Bilder.** Der bestehende MTP-Pfad arbeitet mit geparktem DFlash2 weiter. Der Regler beginnt bei Breite eins und prüft zunächst direkte Schritte und Breite zwei. Explizite Test58-Breiten und die Laufzeitgrenze haben Vorrang. Ein geladener zweiter Drafter kann weiterhin Speicher belegen. Erst eine bestätigte Rückkehr in den Paarbetrieb zeigt den vollständigen Moduswechsel.

**Nano.** Der [lange Werkzeuglauf](AGENT59.md) war eine Nano-Serie. Der eingebettete MTP-Kopf darf mit geladenem Projektor und unterstütztem probabilistischem Sampling messen. Die Automatik prüft Breiten bis drei innerhalb der effektiven Grenzen. Sie vergleicht Zeit je ausgegebenem Token in Blöcken von acht Entscheidungen, sammelt mindestens vier verwertbare Beobachtungen je Breite und verlangt fünf Prozent Kostenvorteil. Ältere Werte werden erneut geprüft. Kopien und unvollständige Runden bilden keine eigenen MTP-Erfolge. Ein fester Seed ist kein Beleg für die adaptive Auswahl. Direkte Zielausgabe bleibt eine separate Kontrolle. Die exakte Textsuche bei geladenem Projektor verlangt zwei geprüfte reine Textverläufe. Bei Bildern bleibt der zusätzliche Zugriff gesperrt.

**Muse.** Bei exakten Treffern werden Kosten und bedingte Annahme bis Position sieben gegen den modellbasierten Pfad gestellt. Bisherige Grenzen und explizite Einstellungen wie `Q4R_MATCH49=0` gelten weiter. Die Zähler für Positionen acht bis 15 beschreiben verfügbare Fortsetzungen. Sie belegen weder akzeptierte Tokens noch eine GPU-Verifikation mit 16 Zeilen.

## Gezielte Gegenproben

Alle Optionen sind Prozessvariablen für getrennte Versuche. Den ersten Studio-Durchgang ohne zusätzliche Variablen ausführen.

| Option | Wirkung und Abgrenzung |
| --- | --- |
| `Q4R_FLASH60=0` | Alter Paarregler bei gleichem geladenem Paar. `Q4R_DUAL56=0` dient separat zur Kontrolle mit nur MTP bei automatischer Auswahl. Tatsächlichen Besitzer prüfen. |
| `Q4R_FLASH_VISION60=0` | Bisherige Medienwahl. `Q4R_WIDTH58_FIXED=0/1/2/3` bezeichnet vier getrennte Versuche im kompatiblen Einzelpfad. |
| `Q4R_NANO60_WIDTH=1/2/3` | Eine der drei Breiten wählen. Die reale Kapazität begrenzt sie. `Q4R_LOOKUP32=0` isoliert den Modellpfad. Der bestehende Schalter `Q4R_NANO_LEARN36=0` sperrt auch die Test60-Lernfreigabe. |
| `Q4R_MUSE60_COST=0` und `Q4R_MUSE60_SHADOW=0` | Kostenbewertung und Beobachtung langer Treffer einzeln abschalten. `Q4R_MUSE57_TRACE=1` mit `Q4R_MUSE57_FENCE=1` nur für separate synchronisierte Diagnose verwenden. |
| `Q4R_TOOL60=1` | Optionale Suche in der letzten vollständig nummerierten Werkzeugausgabe eines Chat-Aufrufs. Grenzen von 64 KiB und 16.384 Tokens. Exakter Rückweg von Text zu Tokens und zurück, keine Steuerzeichen-Tokens, vollständige Präfix-Tokens, fortlaufende Zeilennummern. Nach 24 Tokens neu erzeugtem, übereinstimmendem Text höchstens drei im Original zusammenhängende Vorschläge. Der normale Prüfer entscheidet. Nur im zulässigen erweiterten Echtzeitpfad für Muse oder Nano. |
| `Q4R_TEST60_RECOVER=1` | Nur wählen, wenn ein leerer letzter Assistent ausdrücklich die Fortsetzung des vorigen Textes bedeuten soll. Die enge Ausnahme ist unten beschrieben. |
| `Q4R_NANO_PREFILL60=1` | Versuch mit langen F16-KV-Eingaben. `Q4R_NANO60_TRACE=1` protokolliert Planung, Graph, Dispatch oder Rückfall. Die Diagnose beeinflusst die Zeit. |
| `Q4R_NANO_PAIR54=1` und `Q4R_NANO_W1_60=1` | Versuch für die erste MXFP4-Expertenprojektion mit 512 Experten. Nur mit dem gleichen Paarpfad ohne W1-Schalter vergleichen. Bestehende Layout- und Kachelbeschränkungen bleiben wirksam. |

## Assistentenrollen nach Werkzeugen

Die neun [früheren HTTP-400-Antworten](AGENT59.md) enthalten keine vollständigen Nachrichtenfolgen. Test60 protokolliert den untersuchten Ablehnungsgrund ohne Nachrichtentexte und IDs. `Q4R_TEST60 action=reject reason=consecutive_assistant` kennzeichnet den Fall mit aufeinanderfolgenden Assistenten beim impliziten Prefill.

Die optionale Fortsetzung erfordert einen letzten Assistenten mit exakt leerem String, direkt davor einen Assistenten mit reinem, nicht leerem Text und davor einen zusammenhängenden Block mit eindeutig zugeordneten Werkzeugergebnissen. Beide letzten Nachrichten dürfen keine weiteren Felder enthalten. Explizite API-Flags, fehlende Ergebnisse und doppelte IDs schließen die Ausnahme aus. Nur der leere Platzhalter entfällt. Es werden weder Werkzeuge aufgerufen noch Anfragen wiederholt. `action=continue_prior_text` bestätigt die Ausnahme. Für eine andere Bedeutung des leeren Assistenten bleibt die Funktion aus.

## Grenzen und Übernahme

Die [Referenzprojekte](STRIX60.md) liefern Hypothesen und Prüfkriterien. Test60 übernimmt weder deren Messwerte als eigene Ergebnisse noch fremde Modellgewichte. Gufo #2273, #2274 und #2277 bleiben zurückgestellt. Es gibt keine Änderung an Quantisierung, Samplingvorgaben, Kontextlimit oder am direkten Modellladen. Die [technischen Prüfungen](../verification/analysis60/README.md) und die [nächsten Gerätevergleiche](ROADMAP.md) bleiben getrennt. Das Paket ist experimentell.
