# Test69 · Nano auf der Radeon 8060S

[Start in Studio](START_HERE.md) · [Paket und Prüfsumme](PORTABLE.md) · [Gufo und JIT-Paper](GUFO69.md) · [Roadmap](ROADMAP.md) · [Stand aller 49 Aufgaben](COVERAGE69.md)

**[Erster Feldlauf ausgewertet](FIELD69.md)** · Der bisherige Ablauf ist dokumentiert, die [Gesamtroadmap](ROADMAP.md) setzt die Prioritäten für Test70. Die Vorwahl im Starter allein bescheinigt keinen gestarteten Kernel. Im probabilistischen Feldprofil blieb D2 gesperrt, der JIT-Beobachter war aus.

## Ablauf des ersten Tests

**Einmal Fast und ein durchgehendes Serverlog reichen für die erste Diagnose.** Den Server frisch starten, dieselbe Modell-, Sampling- und Bildkonfiguration wie beim gelungenen Lauf beibehalten. Die automatische Zulassung für das Wörterbuch braucht einen Slot, den separaten Q8_0-Kopf, spekulatives Sampling mit positiver Temperatur und den Standard-Seed. Batch und Microbatch je 2.048. Keine alten Slots oder Testvariablen übernehmen. Alte Cache-Dateien können liegen bleiben.

1. Den kurzen Chat mit der bereits vorformulierten Antwort wiederholen. Wenn möglich mindestens 128 Tokens generieren. Eine weitere kurze Nachricht prüft Wiederverwendung und Rücknahme.
2. Den langen Werkzeugverlauf ohne produktive Schreibaktionen prüfen. Für die Rate zählen die tatsächlich übernommenen Tokens aller Vorschlagsarten. Fehlende Angebote, frühe Abbrüche und abgelehnte Vorschläge sind getrennte Befunde.
3. Einen frischen Text über 4.096 Tokens und eine Fortsetzung senden. Bei einem ohnehin geplanten Langlauf die Länge von 131.072 neuen Positionen und mindestens 512 Ausgaben gesondert bewerten. Der Vergleich mit Gufos pp2048/tg128 bei gecachtem Präfix ist ein anderer Test.
4. Neun Bilder laden und ein weiteres Bild in der Folgerunde nachreichen. Inhalt, Reihenfolge und Antwort kontrollieren. Bei einer Warnung, einer Schleife, falscher Zuordnung, ungültigen Werten oder einem abweichenden Vergleich abbrechen. Die bisherige Installation bleibt als Rückweg verfügbar.

## Was die neuen Zeilen aussagen

| Zeile | Worauf achten |
| --- | --- |
| `Q4R_TEST69` | `profile=Fast requested=1 base=0 pack=1 stripe=1 d2=1`. Das ist die Vorwahl. `embedding=1 shadow=1` verlangt einen passenden Embedding-Eintrag im GGUF-Katalog. Fehlt der Nachweis, pausiert die automatische Online-Probe. |
| `Q4R_PACK69` | Zeilen, Raster, 32-Bit-Wörter und Prüfmodus der neuen P2-Liste. Mit `Q4R_P2_67`, `Q4R_TILE68` und ggf. `Q4R_CHECK67 route=paired` derselben Größe abgleichen. |
| `Q4R_STRIPE69` | E2 mit zwei Abschnitten und 2–4 Tokenzeilen. Mit `Q4R_E67 route=w2` und ggf. `Q4R_CHECK67 route=w2` abgleichen. |
| `Q4R_D269` | `compact` nutzt zehn bereits gelieferte Logits und IDs, `raw` prüft die volle Zeile, `fallback` nennt den Grund. Frühe Sperren wie probabilistisches Drafting können schon vor diesem Marker greifen. Bei `check=0` bedeutet `equal=0` ungeprüft. Ein Vergleichsfehler bei `check=1` bricht ab. |
| `Q4R_JIT69` | Pro geeigneter Textanfrage Anzahl fester IDs, Lernpaare, Lücken, Abdeckung, Treffer, Überschneidung, Zusatztreffer, Mikrosekunden und Stoppgrund. Der Beobachter wählt keine Ausgabetokens. |
| `Q4R_GATE68`, `Q4R_ADMIT66` | Erst Modellzulassung und Anfrage prüfen. Bei festem Seed kann die Wörterbuchsuche gesperrt sein. Die Wörterbuch-Schattenprüfung ist ein anderer Modus als die Online-Prognose. |
| `Q4R_DICT66`, `Q4R_DICT68`, `Q4R_MIX67` | Direkt übernommene Tokens und den übernommenen Wörterbuchteil gemischter Runden addieren. Die Dreiersuche aus DICT68 gehört bereits zum direkten Anteil. Das MTP-Präfix gehört zum Entwurf. |
| `Q4R_ROUND68`, `Q4R_END68`, `Q4R_END55` | Zeit und Annahme je Quelle und Breite mit den vollständigen Anfragezeiten abgleichen. Cache, Bilder, Werkzeuge, kalte Eingaben und Kalibrierung getrennt führen. |

Die GPU-Zeilen werden je Form oder Gruppe begrenzt ausgegeben. Ein Eintrag kann bereits beim Aufzeichnen eines HIP-Graphen entstehen. Weder Markerhäufigkeit noch fehlende Meldungen belegen die Ausführungshäufigkeit auf dem Gerät. Für einen numerischen Vergleich zählt das Ergebnis der Referenzrechnung. Die Zeit der Beobachtung ist in der Antwortdauer enthalten. Sie wird wegen möglicher Überlappungen nicht pauschal abgezogen.

Der [Auswerter](../verification/test69/field69.py) dient der Entwicklung. Für Studio muss nichts installiert werden. Aus dem Repository kann man pro Serverprozess `python verification/test69/field69.py LOG` ausführen. Die Ausgabe enthält zusammengefasste Zähler und anonymisierte Anfragezeilen. `INCOMPLETE` markiert unvollständige Protokolle, `INVALID` widersprüchliche Daten. `OBSERVED` bescheinigt die Auswertbarkeit. Für eine Leistungsentscheidung zusätzlich Profil, Abdeckung und Hinweise prüfen. Logs vor Weitergabe auf private Inhalte prüfen und nie ins öffentliche Repository übernehmen.

## Was eingebaut ist

**P2 im Prefill.** Der [HIP-Generator](../verification/test69/hip69.py) erzeugt die Arbeitsliste wie bisher über Wave32-Präfixsummen. In einem Wort stehen Experte, erste Route und Anzahl gültiger Zeilen minus eins. Beide Matrizen verwenden denselben Eintrag ohne indirektes Nachlesen der zwei Grenzen. W1 und W2 synchronisieren vor erneuter Nutzung des gemeinsamen Speichers, der letzte Durchlauf benötigt diese Barriere nicht. Die 15 Bit für die erste Route reichen für 2.048 × 10 Zuordnungen. Die Listen bleiben bei 2.048 Zeilen und aktivem Paarpfad im normalen Lauf 833 Wörter groß.

**E2 im Decode.** Im Abwärtsprodukt mit MXFP4-Gewichten werden die Rohwerte und Skalen zweier aufeinanderfolgender Abschnitte einer Lane vorab gelesen. Aktivierungen, Nullgruppen, Summenreihenfolge und Reduktion bleiben erhalten. Die mögliche Überlappung von Speicherzugriff und Rechnung muss gegen zusätzlichen Registerbedarf gemessen werden.

**D2 am Entwurfskopf.** Der [Samplerpfad](../verification/test69/d2/README.md) nutzt eine bereits kompakte Übergabe oder findet die zehn größten Einträge in der vollständigen, endlichen Zeile. Gleichstände im kritischen Bereich, Masken und nicht unterstützte Konfigurationen bleiben beim bisherigen Verhalten. Ein beendeter Draft kann den synchronen Abruf des letzten Hidden-Vektors vermeiden. Der allgemeine Ziel-Sampler, das Verifikationsverfahren und die Bildprojektion bleiben erhalten.

**JIT als Beobachter.** [Herleitung und Referenz](../verification/test69/jit/README.md) · [Einbau](../verification/test69/shadow69.inc). Jede geeignete Anfrage besitzt eigene Daten. Der Prädiktor kombiniert den vorherigen NextN-Zustand und das Embedding des bestätigten Tokens. Er lernt aus den rohen Zielwerten zu höchstens 64 festen, kürzlich beobachteten Text-IDs. Als zusätzliche Trainingszeile ist die erste verworfene Alternative mit gültigem Elternzustand zulässig. Keine verworfene ID gelangt dadurch ins Wörterbuch. Die aktuelle Prognose entsteht vor dem Vergleich mit dem Ergebnis.

Nach acht Paaren kann die erste Prognose erfolgen. Bis zu 32 Paare, höchstens 16 bestätigte, FP64-Updates, höchstens 48 begonnene Runden. Das Zeitbudget von 35 ms ist weich und wird vor dem Beginn einer Runde geprüft. Der letzte Schritt darf es überschreiten. `tested` zählt tatsächliche Vergleiche, `covered` die passenden Ziel-IDs in der Auswahl. `hits = both + extra`. `existing` misst den ersten vorhandenen Vorschlag. Fehlende Abdeckung ist von einer falschen Rangfolge zu unterscheiden. Stoppcodes 0 bis 5 stehen für reguläres Ende einschließlich Budget, Form, leere Auswahl, Embedding, Rechenproblem und Ausnahme. Die Host-Beobachtung kann Arbeit kosten, auch wenn sie keine einzige Auswahl ändert.

## Vergleich mit demselben Paket

Standardmäßig Fast verwenden. Bei einer Auffälligkeit zuerst den Server beenden und den äußeren Ordner exakt `Test69-Check` nennen. Danach dessen `hip` erneut wählen. Check fordert die bitweisen GPU-Vergleiche an, deaktiviert Graphen und vergleicht geeignete MTP-Ziehungen anhand einer Kopie der Kette. Die frühe D2-Sperre im probabilistischen Modus bleibt auch in Check bestehen. Keine Zeitwertung. `Test69-Base` wählt die bisherigen Fast-Pfade bei unveränderter Test69-Installation. Das ist eine Verhaltenskontrolle, kein bytegleicher Test68-Bau. `Test69-Control` ist die ältere, weiter reduzierte Kontrolle. Prozessvariablen wie `Q4R_RADEON67` haben Vorrang. Ein separater Download ist nicht erforderlich.

Für isolierte Entwicklungstests kann jeweils eine der Variablen `Q4R_PACK69`, `Q4R_STRIPE69`, `Q4R_D269` oder `Q4R_JIT69` vor dem Prozessstart auf 0 gesetzt werden. `Q4R_TEST69=0` sperrt die neuen Versuche. Eine fremde Konfiguration erscheint in den Startmarkern. Ein manueller Eingriff in die Embedding-Prüfung ist nicht vorgesehen.

## Prüfnachweise

| Prüfung | Ergebnis |
| --- | --- |
| [Windows-Server und CPU-Referenzen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51576772165) | PASS. Die D2-Tests prüfen 2.048 synthetische Zeilen einschließlich der vollen Vokabulargröße. 820 Vergleiche der Online-Aktualisierung mit vollständiger Neuberechnung. |
| [Isolierte Windows-HTTP-Probe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51576772224) | PASS. 152 Anfragen in zwölf Prozessen. Die kleine CPU-Modellform wird nur in der nicht exportierten Probe zugelassen. [Ergebnis](../verification/test69/synthetic.json) und [Prüfer](../verification/test69/field_fixture.py). |
| [Starter](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51577015685) | PASS. 23 bisherige und 27 zusätzliche Profilfälle mit unverändertem Kontroll-Backend. Dieselben Proben im Gesamtbau wiederholt. |
| [HIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51575943060) | PASS für Bau und [statische Prüfung](../verification/test69/hip69_isa.json) der Windows-Bibliothek. |
| [Gesamtpaket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51581827107) | PASS für CPU-Prüfungen, synthetische Bildserie, Überlauf, Vorlagen, Sampling, Cache, Rücknahme, Kontrollvergleich und beide Scanner. [Archivbeleg](../verification/test69/complete.json). |
| Nano-Modell in Studio auf gfx1151 | PASS für acht abgeschlossene Antworten und zehn GPU-Bildbatches. [Beobachtete Zeiten und Grenzen](FIELD69.md). |
| Parität auf dem Gerät und kontrollierte Tempomessung | NOT_RUN. Bildqualität und Antworttreue durch die Zähler nicht verifiziert. |

### Statische Prüfung des ausgelieferten Codes

[Auswerter für gfx1151](../verification/test69/hip69_isa.py). Jeweils bisherige und neue Funktion in derselben DLL. Die Größen und Registerzahlen stammen aus den ELF-Objekten. Die Zahl der ausgeführten Instruktionen, die tatsächliche Belegung und die Geschwindigkeit sind daraus nicht abzulesen.

| Funktion | Code in Byte | VGPR | SGPR |
| --- | ---: | ---: | ---: |
| decode_2 | 2320 → 4052 | 24 → 26 | 20 → 20 |
| decode_4 | 4136 → 6104 | 32 → 34 | 27 → 27 |
| list | 1020 → 1192 | 14 → 17 | 14 → 14 |
| w1_long | 27040 → 26872 | 172 → 172 | 51 → 45 |
| w1_short | 16576 → 16440 | 152 → 152 | 48 → 42 |
| w2_long | 12844 → 12728 | 173 → 173 | 40 → 38 |
| w2_short | 9848 → 9740 | 151 → 151 | 40 → 38 |

In den sieben Paaren melden die Metadaten keine ausgelagerten Register und keinen privaten Speicherbedarf pro Thread. Die vier W1/W2-Varianten brauchen jeweils zwei bis sechs skalare Register weniger. Die beiden Decode-Varianten brauchen je zwei zusätzliche Vektorregister und mehr Programmcode. Die zweifache Entrollung lässt die Zahl statischer Dot-Produkt-Stellen steigen. Ob die frühere Verfügbarkeit der Gewichte die zusätzlichen Kosten ausgleicht, ist eine Messfrage.

Beim Linken der Common-Bibliothek haben zwei lokale Diagnoseflags in der Draft-Methode andere generierte Bereichsnummern erhalten. Der [Paketprüfer](../verification/test69/package.py) erlaubt nur die beiden konkreten Namenspaare für `observed` und `used30`. Die bisherigen Namen sind in keinem anderen Bestandteil des Basispakets und in keiner neuen Binärdatei referenziert. Weitere verlorene Exporte führen zum Abbruch. Die statischen Importverweise sind vollständig aufgelöst. Die Aussage gilt für die enthaltenen Komponenten, fremde Plugins wurden nicht geprüft.

Die [Listensimulation](../verification/test69/test_hip69.py) prüft 2.049 Lastfälle und die Reihenfolge der E2-Zugriffe auf der CPU. Der [Beobachtertest](../verification/test69/test_shadow.py) verwendet vorgegebene Zeilen und prüft unter anderem die Trennung von Lernen und Vorhersage. Der [Logtest](../verification/test69/test_field69.py) trennt mehrdeutige Zuordnungen und Ein-Kandidaten-Fälle von messbarer Auswahl. Die [breiteren Blöcke](../verification/test69/test_wide69.py) sind nur im Offline-Modell enthalten.
