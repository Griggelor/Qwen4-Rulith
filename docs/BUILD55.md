# Test55 · Flash Next, Muse und Nano im Studio

[Download und Prüfsummen](PORTABLE.md) · [Prüfstatus](STATUS.md) · [Entwicklungsplan](TEST55.md) · [Befunde Test54](FIELD54.md) · [Reproduktion](../verification/analysis55/README.md)

Dieser experimentelle Windows-Bau für gfx1151 ist für die Erprobung auf dem Zielgerät bestimmt. Den bisherigen Test54-Ordner als Rückfall behalten. Die neuen Auswahlregeln betreffen den Serverstart und einzelne Anfragen. Sie schreiben weder Studio-Einstellungen noch Dateien im Modellordner um.

## So startet Flash Next ohne manuelle Drafterwahl

1. Beide alten Paare aus Modellpfad und Typ entfernen. Das betrifft sowohl `-md … --spec-type draft-mtp` als auch `--spec-type draft-dflash2 --spec-draft-model …`. Übrige Einstellungen für GPU, Kontext, KV, Checkpoints, Direct Read und Sampling können bleiben. Einen Slot und den gewohnten Projektor beibehalten. Für die neuen Vorgaben ist keine Änderung der Start-BAT erforderlich.
2. Zielmodell und vorhandene GGUF-Köpfe im selben Verzeichnis belassen. Der Windows-Server durchsucht nur dieses Verzeichnis. Er prüft Dateiart, Namen mit MTP oder DFlash, Geometrie bei MTP und die [zwei bekannten SHA-256-Werte](../verification/test45/sidecars.py) bei DFlash2. Er ignoriert Hauptdatei, Links, Projektoren und geteilte Köpfe. Die Suche lädt nichts aus dem Netz. Die Hashprüfung kann beim Laden Zeit kosten.
3. Bei genau einem MTP-Kandidaten hat dieser Vorrang, auch wenn ein gültiger DFlash2 daneben liegt. Das erhält die bisherige Vergleichsbasis. Bei null MTP-Kandidaten und einem gültigen DFlash2 wird dieser ausgewählt. Bei uneindeutiger Auswahl bleibt der Start ohne neu hinzugefügten Kopf. Die Modellprüfung beim Laden bleibt maßgeblich. Fehler bei der nachgelagerten Validierung können einen Start weiter verhindern.
4. Über `Q4R_ENGINE55 owner=…` die tatsächlich initialisierte Betriebsart ablesen. Ein Studio-Retry ist ein eigener Prozess. Ein reines `ngram-mod` aus einem solchen Start darf die lokale Automatik ergänzen. Wer nur n-Gramm testen will, setzt `Q4R_AUTODRAFT55=0`. Für die reine Zielrechnung alle Draft-Pfade entfernen und `--spec-type none` angeben.

Für einen gezielten **DFlash2-Einzelvergleich** genügt bei unveränderten übrigen Ladeparametern genau eine Angabe.

```text
--spec-type draft-dflash2 --spec-draft-model "…/Qwen3.8-Flash-Next-DFlash2-Q8_0.gguf"
```

Der Pfad steht stellvertretend für die lokale Datei. Die [Modellzulassung](FLASH45.md) prüft unter anderem die fünf Abgriffe, Stream-Mittel, Vokabular, Blockgröße 8, Selector 16 und Fenster 2.048. Ein Dateitreffer, eine erfolgreiche Aufnahme und tatsächlich verifizierte Vorschläge sind drei getrennte Befunde.

### Was bei Bildern und Audio geschieht

Der Projektor bleibt für den gesamten Prozess geladen. **Der Server entscheidet pro Anfrage.** Er betrachtet die durch MTMD aufbereiteten Medienblöcke einschließlich Position null, Medien im wiederverwendeten Präfix und Audiostreams. Ein Text, der ein Bild nur erwähnt, ist kein Bild. Auch ein späterer reiner Textturn kann in einer Unterhaltung mit Bild noch Medien im Prompt haben. Nach dem Begrenzen des Präfixes gibt es eine weitere Kontrolle vor der Textsuche.

| Situation bei einem Flash-Slot | Wirkung | In der Anfrage sichtbar |
| --- | --- | --- |
| Text, auch mit Projektor | Text-Routing, falls Kopf, Sampler und Slot geeignet sind | `text=1`, `mode=text_routing` oder `standard` |
| Bild oder Audio mit MTP | Vorhandener medienfähiger MTP-Pfad mit seinen Mediengrenzen | `mode=legacy_media` |
| Bild oder Audio mit DFlash2 oder reinem Lookup | Vorschläge für diesen Auftrag aussetzen. Die bisherige Kontextnachführung bleibt erhalten | `mode=target_media` |
| Kein spekulativer Kontext | Nur das Zielmodell | `mode=target` |
| Neuer unabhängiger Textchat | Die Entscheidung erfolgt erneut. Alte, verworfene Medien blockieren den Textpfad nicht | `image=0 audio=0 reused_mask=0` |

`Q4R_MEDIA55` meldet den Modus. In der Präfixmaske steht 1 für Bild, 2 für Audio und 4 für einen unbekannten Eintrag. Ein Wechsel zwischen Text und Bild lädt keinen zweiten Drafter. Ohne geladenen Projektor kann der Server keine Bilddaten interpretieren. Die automatische Entscheidung gilt für das erkannte Flash-Profil mit einem Slot. Ein fester Seed bei Sampling, ungeeignete Samplingverfahren und bestimmte Slot- oder Anfragetypen können die erweiterte Echtzeitauswahl begrenzen. Dann kann der normale Einzelpfad weiterhin arbeiten.

### Umgang mit der alten Doppelangabe

Beide Pfad-Aliasse werden vor dem Überschreiben erfasst. Eine eindeutige MTP/DFlash2-Deklaration kann die beiden Pfade getrennt zuordnen. Ein erkennbarer MTP-Kopf bleibt bei geladenem Projektor oder positiver Starttemperatur der Einzelpfad. `Q4R_SPEC55 explicit_pair=1 … dual=0` macht diese Entscheidung sichtbar. Mehrdeutige Pfade ohne eindeutiges MTP oder ein Konflikt zwischen Einzelangaben führen zu einer Fehlermeldung. Die automatische Auswahl lädt grundsätzlich einen Einzelkopf.

Der [Dualversuch](DUAL45.md) ist gesondert eingeschränkt. Nur explizit, zugelassene Datei, genau ein Textslot ohne Projektor, Greedy, keine synthetische oder probabilistische Variante, passende Kapazität und erfolgreiche Paarprüfung. Eine Anfrage, die später auf Sampling wechselt, ist für einen bereits gestarteten Dualbetrieb weiterhin unzulässig. Der Server ändert dafür weder Temperatur noch Seed. Für übliche Studio-Chats mit Temperatur 0,6 empfiehlt sich die automatische Einzelwahl.

## Änderungen und Rückfall

### 55a · Ausgabeende, Checkpoint und Abbruch

Der [Test54-Vergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50801971765) löste mit einem erzeugten Modell, Dreierangebot, Grammatik, Temperatur 0,6 und vollständiger Rücknahme einen Timeout aus. Mehrere Fenster hatten jeweils 64 Durchläufe, 192 Zeilen und keine neue Draftzeit. Dieses Muster passt zum Feldbefund. Das damalige Protokoll enthält keinen direkten Nachweis des auslösenden Endtokens.

Im neuen Sampler beendet ein Endtoken die Prüfung auch an der letzten Vorschlagsposition. Ein Replay mit Endtoken verbraucht für diesen Abschluss keine zusätzliche Bonuszeile und keinen Bonuszug. Das fortsetzbare Präfix endet vor dem Endtoken. Normale, nichtterminale Replays behalten ihren Bonus. Eine weitere erforderliche vollständige Wiederherstellung innerhalb desselben Replays ist ein Fehler. Der Server verwirft den unsicheren Slotzustand und beendet die Anfrage. Es gibt keinen zeitbasierten Abbruch langsamer Prefills und keine Wiederholung bereits gesendeter Ausgabe.

`Q4R_REPLAY55 phase=restore` zeigt ausgewählte Rücknahmen mit Länge, Checkpoint und Fortschritt. `phase=terminal rows=… bonus=0` zeigt den Abschluss. `Q4R_END55` meldet Generierung, Angebote, Annahmen, Verifikationen, Restores, Replay, übergebene Textbytes und Stopgrund auch bei Slotfreigabe. `stream_events` zählt übergebene Teilantworten und `stream_through` die erreichte Generierungsposition. Bei unvollständigem UTF-8 können mehrere Tokens zu einem Ereignis gehören. Das meldet die Übergabe an die Warteschlange, keine Empfangsbestätigung des Clients. `cancelled` markiert eine Stornierung. Textbytes sind kein Tokenzähler. Die unveränderten Serverfenster messen Rechenzeilen. [Lokale Auswertung](../verification/analysis55/report.py) fasst die Entscheidungen zusammen, ohne Rohtext oder Pfade zu übernehmen.

### 55b und 55c · Nano und Profilvorrang

Der Nano-Graph prüft die kleinen HC-Lese-, Schreib- und Mischgewichte bei Attention, FFN, MoE und Ausgabekopf. Für die jeweilige Rolle müssen Typ, Form und Speicheranordnung passen. F16 und BF16 werden vor Transposition und Broadcast in F32 materialisiert. Vorhandenes F32 bleibt erhalten. Unbekannte Typen oder Layouts werden ausdrücklich abgewiesen. Die F32-Anforderung des Operators bleibt bestehen. Debugausgaben unter `NemoChonk HC layer` zeigen Typ, Form, Strides, Zeilen und Graphvariante. Der konkrete Typ der privaten Nano-Datei ist noch offen. Das asymmetrische F32-Prüfmodell zeigt beim Wechsel von Flash Attention an zu aus unterschiedliche Greedy-Tokens. Speicherformate deshalb bei gleicher Attention-Einstellung vergleichen. Test55 schaltet Flash Attention im Vergleich nicht um.

Für lokale Flash-EXL3-Header kann der optionale Dateityp fehlen, wenn qwen4exp, 48 Stammschichten, Breite 2.560, 24/2 Köpfe und 512/10 Experten übereinstimmen. Ein falsch typisierter Eintrag wird abgelehnt. Die gesonderte Qwen4-Q8-Regel benötigt unverändert Typ 7. Der spätere Modellabgleich bleibt bestehen.

Das experimentelle Nano-Profil fordert die acht [Test54-Wege](TEST54.md) bei erkanntem Einzelmodell ohne Projektor automatisch an. Dazu gehören MTP-Norm, leere MXFP4-Gruppen, Router-Rangfolge, GDP-Ausgang, direkte Attention, Indexermaske, Expertenpaar und GDP-Prefill. `Q4R_OPTIONS55` meldet die Herkunft der Batch- und Routingauswahl. `Q4R_FEATURE55` weist bei Nano den Profilwunsch und den wirksamen Wert pro Schalter aus. `source=environment` hat Vorrang. Die jeweilige Form- und Backendprüfung entscheidet über die tatsächliche Ausführung. Parallelprojektionen, Schattenkopf und der langsame Host-Gather bleiben gesonderte Versuche. Kein automatisch aktivierter Weg hat damit bereits einen Geschwindigkeitsnachweis.

### 55d bis 55f · Speicher, Geräte und Wörterbuch

Der Server meldet über `Q4R_PROFILE55` die frühe Entscheidung, über `Q4R_PREFILL55` die Werte vor der Speicherreservierung und über `Q4R_ENGINE55` die effektive Konfiguration. Die konkrete Modellgeometrie, der Kontext und der Rücknahmebedarf bleiben relevant.

- Muse mit passender Geometrie und einem Textslot begrenzt große Standardpaare vor dem Reservieren auf 2.048 Einträge für Batch und Microbatch, soweit die Rücknahme das erlaubt. Das zielt auf den Speicherbedarf. Kontext und KV-Format bleiben gleich.
- Flash Next und Nano verkleinern bei den Standardpaaren nur den Microbatch, nur bei vollständiger Auslagerung auf eine GPU, einer gemeldeten freien Reserve über null und bis einschließlich 2 GiB und einem kleineren sicheren Planwert. Der frühere Flash-Lauf mit großer freier Reserve wäre durch diesen Mechanismus allein nicht schneller geworden.
- Die [NPU-Qualifizierung aus Test53](NPU53.md) bleibt aktiv. Nur ein vertrauenswürdig konfigurierter echter Anbieter und eine geeignete Projektion kommen infrage. Nach drei bitgleichen Prüfungen für die konkrete Konfiguration kann der Split die volle Gegenrechnung aussetzen. Periodische Prüfung, erneute Qualifizierung bei Wechsel und GPU-Rückfall bleiben erhalten. Rotierte EXL3-Pfade bleiben ausgenommen. Es wird keine neue Runtime installiert.
- Wörterbuchquellen lernen im jeweiligen Kontextbereich aus bestätigter Ausgabe und Zeit. Bei mindestens 16 Runden und 32 Angeboten, unter 20 Prozent Annahme und unter 90 Prozent der Referenzrate wird nur jede 32. Gelegenheit erneut getestet. Erholung benötigt über 35 Prozent Annahme oder über 105 Prozent der Referenzrate. Verkürzen erfordert genügend Messungen und mehr als fünf Prozent Vorteil. Bestätigte exakte Fortsetzungen haben Vorrang. Der Zahlenpfad berücksichtigt Vorzeichen, konstante Schritte, getrennte oder gemeinsame Zifferntokens und führende Nullen. Er rekonstruiert Vorschläge aus beobachteten Tokenstücken. Das Ziel verifiziert alle Vorschläge.

Für die Bilanz liefern `Q4R_ROUTE45` die Kosten und Ausbeute, `Q4R_ROUTE55` Suchzeit und Gelegenheiten, `Q4R_SOURCE55` Treffer und Auswahl sowie `Q4R_POSITION55` Angebot und Annahme pro Position. Quellen 0 bis 8 sind Ziel, MTP, DFlash, exakt, Lexikon, Phrase, Skipgram, Zahlen und Konsens. Separates n-Gramm behält die bisherigen Serverstatistiken. Für Vergleiche zählen bestätigte Ausgabe und Gesamtzeit einschließlich erfolgloser Suche und Rücknahme.

## Manuelle Vergleiche

| Vorgabe vor dem Start | Wirkung |
| --- | --- |
| `Q4R_TEST55=0` | Neue automatische Test55-Entscheidungen zurücknehmen. Die Fehlerkorrekturen für Replay und HC bleiben wirksam. |
| `Q4R_AUTODRAFT55=0` | Lokale Drafterwahl und die neue Behandlung der Doppelangabe abschalten. |
| `Q4R_MEDIA55=0` | Frühere, projektorabhängige Auswahl zum Vergleich. |
| `Q4R_ROUTE55=0` | Vorherige Wörterbuchentscheidung und Tiefenregel verwenden. |
| `Q4R_TEST54=0` | Automatische Gruppe der acht Nano-Wege ausschalten. Explizite Einzelwerte bleiben erhalten. |
| `Q4R_PREFILL55_DEFAULTS=0` | Das eingegebene Paar gegenüber der neuen Speicherregel festsetzen. |
| `Q4R_MEMORY43=0` | Bisherige Speichersteuerung und ihre neue automatische Übernahme unterbinden. |
| `Q4R_PERF_AUTO=0`, `Q4R_PROFILE=0`, `Q4R_COMPAT45=1` | Übergeordnete Abschaltungen und Kompatibilitätsregeln des jeweiligen Profils. |

**Wichtig für feste Messwerte.** Studio und manuelle Eingaben sind in der aufgelösten Kommandozeile bei 4.096/4.096 und 8.192/8.192 nicht unterscheidbar. Test55 behandelt diese symmetrischen Paare standardmäßig als Obergrenzen, auch bei expliziter Angabe. Für einen exakten Vergleich `Q4R_PREFILL55_DEFAULTS=0` setzen. Abweichende Paare bleiben von der neuen Begrenzung unberührt. Bisherige explizite Einstellungen wie `Q4R_PREFILL33` separat kontrollieren.

## 55g · Stand der Freigabe

[Prüfergebnisse](STATUS.md) und [Reproduktion](../verification/analysis55/README.md) unterscheiden Host, Windows-CPU, Paket und Gerät. Die Abnahme auf einem realen gfx1151-System einschließlich Bildanfragen, Dualbetrieb, langer Kontexte und NPU ist offen. Erst dort lassen sich Nettoleistung, Peak-RAM und Qualität mit den konkreten Modellgewichten bewerten.
