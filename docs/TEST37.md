# Test37 · Muse Glimmer 1.5 und Mistral Nano

19. Dezember 2026 · [Studio-Anleitung](TEST37_STUDIO.md) · [Test36](TEST36.md) · [Historische Messungen](TEST35_RESULTS.md) · [Stand](STATUS.md)

**Test37 bündelt die ausstehenden Gerätetests.** Muse behält die Korrektur für `inkling2` und die DFlash-2-Prüfungen aus Test36. Hinzu kommen ein kompakter Rücktransport der Kandidaten und eine kleinere Ausgabeprojektion. Nano kann jetzt auch häufige kurze Fortsetzungen und leicht veränderte Phrasen zur Verifikation anbieten. Ein gemeinsames HIP-Backend bleibt erhalten.

## Paket und Nachweise

| Gegenstand | Geprüfter Stand |
| --- | --- |
| [GitHub-Artefakt](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50528975269/artifacts/17326865356) | `Test37-Studio-gfx1151.zip` · 260005156 Bytes · SHA-256 `7a115a339a62e5279b342cd3db970a4a8d05d769fd391711d5aaead3f9e0ed70` |
| Studio-ZIP im Artefakt | `Qwen4-Rulith_Portable_gfx1151_Test37-Studio.zip` · 260004948 Bytes · SHA-256 `add7e33c9ac15e13fbacdb47e56f9bc98871b757a01e59af7725bed9a74e2990` |
| [Windows-Build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50528975269) | [Quellstand 197ca447](https://github.com/Griggelor/Qwen4-Rulith/commit/197ca4475f4ba46ee83adf79678d4e729ce0eae0) · Artefakt 17326865356, Aufbewahrung bis 18. Januar 2027 vorgesehen |
| [Basis](../source-lock.json) | Windows x64, gfx1151. Rulith-Rezept `d878c07985f02e554767f16305b27e32f7e2035a`, Engine `a789d30647934854d4c35743a88fe3278cea4937`, TheRock / ROCm `10.2.0a20260925` |
| [Eingangsarchiv](../research/test37/build.py) | [Test36](TEST36.md) mit 592 Nutzdateien, SHA-256 des inneren ZIP `d249e5b7eb2513c0f318e313de3e3c3f333837630a1b6d91778d1cb4194f3058`. Für den Wiederaufbau wird dieses Eingangsartefakt benötigt. |
| [Quellprüfung](../research/test37/stage.py) | Der [Workflow](../.github/workflows/test37.yml) rekonstruiert Test36 und prüft das Quellinventar. Der [Patch](../research/test37/engine.patch) ändert acht Dateien. Drei Header kommen hinzu. `licenses/test37-source.json` enthält alle Hashes. |
| Portables Inventar | 594 Nutzdateien und `portable-manifest.json`. Geändert wurden `START_HIER.txt` und im Verzeichnis `hip` die vier Bibliotheken `llama-common.dll`, `llama-server-impl.dll`, `llama.dll` und `mtmd.dll`. Neu sind `licenses/test36-manifest.json` und `licenses/test37-source.json`. Die vorhandenen Laufzeitbibliotheken und Hinweise sowie `.kpack` und `ds41` gehören weiter zum Paket. |

### Prüfumfang

| Prüfung | Ergebnis |
| --- | --- |
| Gestagte Eingaben | PASS. Alle acht bearbeiteten Eingabedateien bytegenau gegen die Test36-Quellhashes abgeglichen. Der Patch und die drei neuen Header wurden lokal erneut angewandt, verglichen und bei abweichenden Eingaben zurückgewiesen. |
| [Hosttests](../verification/test37/replay.py) | PASS. Lernschwelle, Mehrdeutigkeit, Hash-Kollisionen, Begrenzung, Zurücksetzen, Einfügung, Ersetzung, Auslassung, Shadow, getrennte Regler, Wiederaufnahme nach Pause sowie überlappende Speicherbereiche und Nullauffüllung getestet. Lokal auch mit AddressSanitizer und UndefinedBehaviorSanitizer. LeakSanitizer war dafür abgeschaltet. |
| [Windows-Bau](../.github/workflows/test37.yml) | PASS. Native HIP-Kompilierung, Launcher, vorhandene Profile, lokaler DLL-Importtest und Paketprüfung. Der unabhängig heruntergeladene Build besteht die Prüfung beider ZIP-Ebenen, aller 594 Dateihashes, des eingebetteten Test36-Manifests und aller elf geänderten Engine-Dateien. Keine Test-DLL im Paket. |
| Windows-CPU, Nano | PASS. [Synthetische AR-/MTP-Läufe](../verification/test33/smoke.py) und [Paarvergleiche](../verification/test34/verify.py) einschließlich Rollback, F16- und Q8_0-KV. Für die neuen Vorschläge wurden die beteiligten Serverabschnitte, die Übergabe, die Tokenwahl und die Abrechnung separat geprüft. Die kleine CPU-Fixture erfüllt die Gerätefreigabe für Nano nicht. |
| Windows-CPU, Muse | PASS. [Zielmodell](../verification/test35/muse_smoke.py), [Tokenizer und Chat-Template](../verification/test36/inkling.py) und [Ablehnung eines unpassenden Assistenten](../verification/test36/muse_pair.py) auf dem verpackten Server. Identische Greedy-Fortsetzungen und gemischte Annahme mit dem separaten kleinen Testpaar. |
| [DFlash-2-Vergleich](../verification/test37/transport.py) | PASS. Ohne beide Änderungen, nur kompakter Transfer und beide aktiv. Drei identische Greedy-Verläufe einschließlich Folgeantwort. In allen Varianten 12 von 55 Vorschlägen in 19 Runden und 16 von 43 in 15 Runden angenommen. Vier Zeilen mit je 20 statt 64 F32-Werten, ein Abruf mit 320 statt 1.024 Bytes. Bei aktiver Ankeroptimierung drei statt vier Zeilen projiziert. Der Auswerter bestätigt alle sechs Anfragen mit ausgeglichenen Zählern. |
| Offline-Auswertung | PASS. Sechs neue und neun bisherige Auswertertests. Die zusätzlichen Analysen zur Musterabdeckung und zur Tokenwahl laufen lokal auf den gestagten Quellen. Sie ändern das Archiv nicht. |

Im [ersten Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50527574203) verbrauchte das Aufwärmen mit zwei Zeilen den einzigen Diagnoseeintrag zum kompakten Transfer. Die zusätzliche Prüfung auf vier Zeilen scheiterte und das Paket wurde nicht veröffentlicht. Der [zweite Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50528975269) protokolliert den ersten Transfer jeder Breite pro Kontext. Beim Aufwärmen verlangt der Server ein Logit-Ergebnis, daher ist `skipped=0 rows=2 outputs=1` korrekt. Bei der anschließenden DFlash-Runde bestätigt `skipped=1 rows=4 projected=3` die reduzierte Projektion. Die Anforderung an die Vierer-Runde blieb unverändert.

**Gerätestand vom 20. Dezember 2026.** Die [ersten 20 Antworten auf der 8060S](TEST37_RESULTS.md) bestätigen Muse INT4, DFlash-2, Nano MXFP4, Auto-MTP und die neuen Chat-Quellen. Beide Auto-Prozesse liefen mit Maximum drei. N4 ist noch offen. Kontrollierte Vergleichspaare, Parität, Langkontext, Abbruch, Fortsetzung und die Regressionen Flash-Next und Qwen4 Q8_0 bleiben offen. Die neuen Chat-Quellen sind auf Nano beschränkt. Für Muse bleibt DFlash-2 zuständig. DeepSeek bleibt eingefroren.

## Nano · welche Information wiederverwendbar ist

Ein Wort kann aus mehreren Tokens bestehen. Ein gespeicherter einzelner Begriff erlaubt meist viele Fortsetzungen. Test37 zählt deshalb Übergänge zwischen kurzen Tokenfolgen. Der Drafter wertet nur die bestätigte Historie des laufenden Auftrags und das gerade ausgewählte Token aus. Entwurfstoken können eine weitere Position im selben Vorschlag bedingen. In die Lernstatistik gelangen sie erst, wenn sie Teil der bestätigten Historie sind.

### Wenn das Modell den späteren Text schon einmal formuliert hat

Ein lokales Modell kann vor seiner Antwort eine Planung als normale Tokens erzeugen. Soweit diese Tokens im aktiven Serverkontext verbleiben, stehen ihre Muster der Suche bereits während derselben Generierung zur Verfügung. Schon ein wörtlich wiederholter Abschnitt kann so den MTP-Kopf entlasten. Test37 benötigt dafür weder eine separate Aufzeichnung noch Markierungen für Gedankengänge.

Interne Aktivierungen und entfernte Textabschnitte sind für diese Suche unzugänglich. Der KV-Cache enthält positions- und kontextabhängige Zustände. Ein ähnlicher Satz an einer neuen Position gibt keine Erlaubnis, diese Zustände zu übernehmen. Selbst ein identischer Satz kann jetzt anders weitergehen. Deshalb schlägt der Drafter Token-IDs vor und das Zielmodell prüft sie im tatsächlichen neuen Kontext. Das Ziel bleibt für Inhalt und Ende verantwortlich.

### Reihenfolge und Grenzen

1. **Exakte Suche aus Test36.** Zwei Fundstellen pro Schlüssel, mindestens 6 und bis zu 16 übereinstimmende Tokens, höchstens 3 Vorschläge. Ein abgelehnter oder durch den Regler gesperrter exakter Treffer wird nicht durch einen schwächeren Vorschlag umgangen.
2. **[Kleines Online-Modell](../research/test37/lex37.h).** Nur bei fehlendem exaktem Treffer. Vier Tabellen für Kontexte der Längen 2 bis 5 mit je 2.048 Feldern. Pro Schlüssel zwei gezählte Folgetoken, alternde Zähler und vollständiger Schlüsselvergleich. Die Suche beginnt mit der längsten passenden Folge. Der beste Kandidat braucht mindestens drei Beobachtungen, mindestens 75 % Anteil und mindestens den doppelten Zähler des anderen Kandidaten. Höchstens drei Vorschläge pro Runde.
3. **[Phrasensuche](../research/test37/chat37.h).** Falls auch das kleine Modell keinen Kandidaten liefert, sucht die Engine zwei ältere Vorkommen der letzten drei Tokens. Sie verlangt drei bis fünf identische abschließende Tokens und drei weitere vor genau einer Ersetzung, Einfügung oder Auslassung. Beispielhaft kann ein wechselnder Produktname zwischen zwei identischen Satzteilen liegen. Es handelt sich um eine Änderung auf Tokenebene. Bei einer passenden Phrase werden höchstens zwei Folgetoken angeboten.
4. **MTP bleibt verfügbar.** Für jede zusätzliche Quelle werden Breiten und erzielte Ausgaberate separat mit der gemessenen MTP-Referenz verglichen. Unbekannte Breiten erhalten Proberunden. Für bekannte Varianten gilt grundsätzlich eine Schwelle von 3 % über der Referenz, mit gelegentlichen neuen Proben. Nach null angenommenen Tokens pausiert die betroffene Quelle vier Aufrufe ihres Reglers. Beim Wechsel des Kontextbereichs werden die Raten neu geschätzt. Kopierrunden trainieren den MTP-Zeitregler nicht.

Die Tabellen der beiden neuen Quellen belegen im lokalen C++-Test zusammen **295.016 Bytes** zuzüglich der getrennten Verwaltungsdaten. Sie werden bei Bedarf angelegt. Beim ersten Lernaufruf betrachtet das Modell bis zu 2.048 jüngste Folgepositionen, danach bis zu 128 neue Positionen je Aufruf. Der Phrasenindex holt höchstens 4.096 Positionen nach. Das begrenzt die Arbeit bei langen Eingaben, kann aber Treffer weiter vorne verpassen. Die ältere exakte Suche bleibt erhalten.

### Verifikation und Isolation

Die zusätzlichen Quellen folgen dem vorhandenen kurzen Auto-MTP-Pfad für passenden Nano-Kopf, einen Slot, native unterstützte Verifikation, Standard-Seed und verfügbaren Lookup. Projektor, Medieneingabe, echter Wide-Modus, Replay, ungeeigneter Sampler oder gesperrter Lookup schließen die neuen Vorschläge aus. Spezial-, Medien- und Ende-Tokens bilden Grenzen. Limits für Benutzervorgaben, Tabelle, Restbudget und tatsächliche Breite bleiben wirksam. Die Engine setzt keine Sampling-Parameter um.

Die Vorschläge verwenden die bestehende MTP-Schnittstelle mit einer leeren Vorschlagsverteilung je Position. Der native Verifizierer zieht aus der Verteilung des Zielmodells und setzt nur bei Übereinstimmung fort. Die übliche Behandlung von Cache, Ablehnungen und Replay bleibt aktiv. Das ist eine andere Situation als eine probabilistische MTP-Probe mit bekannter Vorschlagsverteilung. Der lexikalische Pfad darf keine Konfidenzwerte als solche Verteilung ausgeben.

Die Tabellen leben im Arbeitsspeicher der Anfrage. Sie werden bei Freigabe und neuer Anfrage verworfen, bei Kontextverschiebung invalidiert und bei erkannter Verkürzung neu aufgebaut. Frühere Chatbeiträge können über den neu übergebenen Verlauf erneut eingehen. Es gibt keine gemeinsame Tabelle für andere Slots, keine Datei mit Text oder Tokenfolgen und keinen Transfer zwischen Unterhaltungen. Der unveränderte normale Modellkontext und explizite Studio-Cachefunktionen haben davon unabhängige Lebenszyklen.

## Muse · zwei getrennt überprüfbare Änderungen

**Selektor.** Ein 16er-Top-K benötigt pro Zeile 16 Token-IDs und 256 Scores. Test36 füllte die 272 F32-Werte im Graphen auf 6.656 auf. Test37 überträgt für das zugelassene Paar den kompakten Block mit einem einzigen asynchronen Lesevorgang in den vorhandenen Ausgabepuffer. Nach Synchronisation erweitert [die interne Funktion](../research/test37/muse37.h) die Zeilen von hinten nach vorn und setzt den Rest auf null. Aufrufer erhalten weiterhin das gepolsterte NextN-Format. Die Wiederverwendung des Graphen beachtet das neue Merkmal.

| Konfigurierte Zeilen inklusive Anker | Bisherige F32-Nutzdaten | Kompakter Abruf | Zeilen der Ausgabeprojektion bei aktivem Ankerpfad |
| ---: | ---: | ---: | ---: |
| 4 | 104 KiB | 4,25 KiB | 3 |
| 8 | 208 KiB | 8,5 KiB | 7 |
| 16 | 416 KiB | 17 KiB | 15 |

Die Tabelle beschreibt das Leseformat. Sie erlaubt keine unmittelbare Aussage über physische Speichertransfers, Gesamtspeicher oder Laufzeit auf der APU. Die CPU erweitert die Zeilen weiterhin für bestehende Leser.

**Anker.** Der erste Übergang verwendet die bekannte ID des Ankers. Das bestehende Verfahren zur Auslassung der ungenutzten LM-Head-Zeile und des zugehörigen Selektor-Gates wurde für das zugelassene Muse-Paar ergänzt. Erst nach dem nichtkausalen Decoderblock wird dessen letzte Projektion verkürzt. Die Zahl der Attention- und KV-Zeilen bleibt gleich. Ohne passenden Treiber, bei angeforderten Rohlogits, zusätzlichem Sampler, unpassendem Layout oder ungeeigneter Blockbreite bleibt die bisherige Projektion erhalten. Die bestehenden Qwen-Sperren werden separat ausgewertet.

## Messungen ohne Modellgewichte

Der [Abdeckungstest](../verification/analysis37/coverage.py) führt die tatsächlich gestagten Suchfunktionen auf fünf reproduzierbaren Folgen von jeweils 12.000 künstlichen Token-IDs aus. Je Folge werden 11.985 Positionen geprüft. Die nachfolgenden Tokens sind beim Vorschlag unbekannt. Die Auswertung zählt jede Position separat, einschließlich überlappender Fenster. Sie simuliert weder mehrere übersprungene Positionen nach einem Treffer noch den Zeitregler. Ein Treffer ist hier eine Übereinstimmung mit der künstlichen Folge.

| Eingabe | Quelle | Vorschläge mit mindestens einem Token | Erstes Token richtig | Übereinstimmende Präfixtoken / vorgeschlagene Token |
| --- | --- | ---: | ---: | ---: |
| Nur neue IDs | Alle | 0 | 0 | 0 / 0 |
| Identische Wiederholung | Bisherige exakte Suche | 11.980 | 11.980 | 35.940 / 35.940 |
| Kurzer Ausdruck mit wechselnder Umgebung | Lexikon | 2.982 | 2.982 | 5.955 / 5.955 |
| Paarweise Wiederholung mit einer Änderung | Phrasensuche | 1.499 | 1.000 | 1.500 / 2.998 |
| Wiederkehrender Beginn, dann Zufallswahl | Lexikon | 2.984 | 2.980 | 5.949 / 5.961 |
| Dieselbe Zufallsfolge nach bereits getroffener Wahl | Exakte Suche | 995 | 0 | 0 / 2.985 |

Die kurzen und veränderten Beispiele liefern für die alte Sechser-Suche keine Angebote. Bei zufälligen Enden kann sogar ein exakt wiederholter Schlüssel zuverlässig zur falschen Fortsetzung führen. Hier ist ein nach Kosten und Erfolg getrennter Regler wichtig. Die künstlichen Trefferquoten sind keine Modell-Akzeptanzraten. Die Auswertung erlaubt keine Hochrechnung auf tok/s.

### Wiederverwendung einer früheren Formulierung

Für einen zweiten Vergleich liest derselbe C++-Test öffentliche deutsche Projektdokumente. In einem Durchlauf sieht er nur den Anfang des auszuwertenden Textes. Im anderen liegen zusätzlich zwei thematisch passende frühere Dokumente im Verlauf. Die Ziele sind die [Test36-Anleitung](TEST36_STUDIO.md) nach den Anleitungen für Test34 und Test35 und der [Test36-Bericht](TEST36.md) nach den [Testergebnissen](TEST35_RESULTS.md) und dem [Plan](TEST36_PLAN.md). Jeder Durchlauf beginnt mit leeren Tabellen. Die Trennzeichen zwischen Dokumenten können keinen Teil eines Schlüssels bilden.

Einheiten sind Wörter und einzelne Satz- oder Sonderzeichen mit Groß- und Kleinschreibung. Markdown-Linkziele werden entfernt. Dieselbe Einheit hat innerhalb beider Varianten dieselbe ID. Das erste Dutzend und die letzten drei Positionen werden jeweils ausgelassen. In den drei Quellspalten steht **erstes Folgesymbol richtig / Vorschläge**. Jede Position zählt höchstens einmal. Der Vergleich benutzt weder private Chatprotokolle noch den Nano-Tokenizer.

| Ziel | Einheiten vorher | Positionen | Exakt | Lexikon | Phrase | Insgesamt erstes Folgesymbol richtig |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Anleitung | 0 | 1.125 | 34 / 40 | 13 / 16 | 6 / 8 | 53 |
| Anleitung | 2.987 | 1.125 | 130 / 152 | 24 / 28 | 19 / 26 | 173 |
| Bericht | 0 | 3.544 | 57 / 72 | 34 / 41 | 4 / 8 | 95 |
| Bericht | 5.182 | 3.544 | 80 / 115 | 43 / 48 | 3 / 7 | 126 |

Bei der Anleitung liefert die ältere Suche mit Verlauf bereits 130 richtige erste Folgesymbole. Das Lexikon und die Phrasensuche erschließen weitere 43 Positionen. Beim Bericht bleiben von sieben Phrasenangeboten nur drei richtig. Deshalb den Phrasenpfad in echten Chats separat nach seiner Gesamtzeit bewerten. Diese Zahlen beschreiben zusätzliche Vorhersagen nach einem Fehlschlag der exakten Suche. MTP könnte dieselben Stellen ebenfalls treffen. Wie viel Rechenzeit das spart, lässt sich nur am Gerät ermitteln.

### Prüfung der Tokenwahl

Der [Verifizierertest](../verification/analysis37/verifier.py) extrahiert die Freigabe und Auswahl der neuen Quellen, die Übergabe an MTP und die Zähler aus dem tatsächlichen Servercode. Slot, Uhr, Vokabular und externe Einstellungen werden dafür nachgebildet. Der Test prüft die drei Quellen bei Obergrenzen zwei und drei, jede mögliche Anzahl angenommener Token sowie elf Ausschlussfälle für die neuen Vorschläge. Dazu zählen gesetzter Seed, Projektor, Medien, anderer Modelltyp, Shadow, Replay und eine nachträglich veränderte Obergrenze.

Die MTP-Übergabe, der Ziehungsalgorithmus und die Auswahllogik stammen ebenfalls direkt aus den gestagten Quellen. In 60.000 künstlichen Runden mit Breiten 1–3, einschließlich Token außerhalb des Zielsupports, stimmten die gezogenen Token und der Fortschritt des Verifikations-Zufallsgenerators mit direkten Zielziehungen überein. Der Draft-Zufallsgenerator blieb unberührt. Jede mögliche Ablehnungsposition und vollständige Annahme kamen vor. Damit ist der Auswahlmechanismus isoliert geprüft. Eine Aussage über die Gleichheit ganzer stochastischer Modellantworten oder der Geräte-KV-Zustände folgt daraus nicht.

## Warum noch kein neuronaler Drafter

Der neue Prädiktor ist ein statistisches Sprachmodell variabler Ordnung. Er aktualisiert Zähler im laufenden Chat. Ein zusätzliches neuronales Modell bräuchte passende Tokenisierung, Speicher und eigene Inferenz. Ein Training während der Generierung konkurriert mit dem Zielmodell um Zeit und Bandbreite. Ein einzelner Chat liefert für seltene Namen, Varianten und Bedeutungen wenig Trainingsmaterial.

Für einen nächsten Versuch ist ein kleiner lernender **Auswahlschritt** über bereits vorhandene Kandidaten günstiger zu prüfen. Merkmale wären Kontextlänge, Häufigkeit, Abstand des letzten Vorkommens, Mehrdeutigkeit, zuletzt verifizierte Präfixlänge und tatsächliche Kosten je Quelle. Zuerst nur protokollieren, welche Quelle gewonnen hätte, und mit den gemessenen Ergebnissen vergleichen. Ein zusätzlicher neuronaler Drafter lohnt einen eigenen Versuch, wenn die verbleibenden Fehlschläge oft semantisch vorhersehbar sind, ein kompatibler kleiner Tokenizer verfügbar ist und ein gemessener Zeitvorteil realistisch bleibt. Für Online-Training keine Inhalte über Sitzungen hinweg sammeln.

### Externe Arbeiten und Übertragbarkeit

- [Prompt Lookup Decoding](https://github.com/apoorvumang/prompt-lookup-decoding) beschreibt das Kopieren von Fortsetzungen bereits vorhandener Tokenmuster. Dazu passen Wiederholungen in Dokumentfragen, Code und Dialogen.
- [llama.cpp · Speculative Decoding](https://github.com/ggml-org/llama.cpp/blob/master/docs/speculative.md) beschreibt mehrere Suchverfahren mit Schlüsseln, konkurrierenden Nachfolgern und unterschiedlichen Draftlängen. Unsere Zähler sind je Anfrage getrennt.
- [Leviathan et al., ICML 2023](https://proceedings.mlr.press/v202/leviathan23a.html) erklären die Verifikation von Entwürfen durch das Zielmodell. Der leere Vorschlagsvektor in diesem Backend wird durch den oben beschriebenen direkten Test abgesichert.
- [Online Speculative Decoding](https://arxiv.org/abs/2310.07177) untersucht eine laufende Anpassung von Draftmodellen an die Verteilung von Nutzeranfragen durch Wissensdestillation. Ein einzelner Chat auf einer Windows-APU ist ein anderer Einsatzfall. Die dort gemessenen Gewinne werden nicht übernommen.
- [SuffixDecoding](https://arxiv.org/abs/2411.04975) untersucht dynamisch aktualisierte Suffixbäume für schon erzeugte Ausgaben. Für Test37 haben wir die Suche auf kleine Tabellen und jeweils eine Kandidatenfolge begrenzt.
- [DraftBridge, Vorabveröffentlichung vom 15. Dezember 2026](https://arxiv.org/abs/2612.23924) verwendet Teile eines neuronalen Entwurfs als Suchschlüssel für den Prompt und bestätigte Ausgaben. Die Arbeit enthält auch Versuche mit DFlash auf anderen Zielmodellen.

### Nächster Versuch für Muse und Nano

Bei einem neuen Satzanfang kann die exakte Suche zunächst scheitern, obwohl ab dem nächsten Wort eine bekannte Phrase folgt. Als nächsten Schritt die ersten ein oder zwei Draft-Token als provisorische Verlängerung des Suchschlüssels verwenden und die Trefferrate separat zählen. Diese Tokens dürfen bis zur Bestätigung weder den Verlauf noch die Tabellen verändern. Den Versuch mit dem bereits erzeugten Draft vergleichen, damit ein Treffer, den MTP oder DFlash ohnehin richtig vorhergesagt hätte, keinen künstlichen Zusatznutzen erhält.

Die Offline-Analyse misst dazu eine erste Vorbedingung. Nach einer Position ohne jedes Angebot prüft sie rückblickend, ob die exakte Suche eine oder zwei Positionen später wieder einsetzt. Sie zählt nur den jeweils ersten Wiedereinstieg und lässt die letzten beiden Testpositionen als Start aus. Die dazwischenliegenden Wörter gelten optimistisch als korrekt und bereits bestätigt. Die Anleitung mit Verlauf weist 917 Lücken auf. Bei einem Zwischenschritt stimmt das erste Folgesymbol 9 von 11 Mal, bei zwei Schritten weitere 9 von 11 Mal. Im Bericht mit Verlauf sind es bei 3.372 Lücken 14 von 20 und 10 von 17. Die Fenster überlappen. Das sind 18 beziehungsweise 24 mögliche Startpositionen. Die Methode simuliert weder MTP noch DraftBridge und misst keinen zusätzlichen Gewinn gegenüber einer bereits korrekten MTP-Fortsetzung. In diesen beiden Beispielen hat die direkte Suche Vorrang.

Am Gerät zuerst nur die zusätzliche Abdeckung messen. Bei belastbarem Vorteil eine einzelne lineare Kandidatenfolge innerhalb derselben Verifikationsgrenze ausprobieren. Die bei DraftBridge untersuchte Baumverifikation erfordert eigene Masken, Auswahl des korrekten KV-Zweigs und Tests jeder Ablehnungsposition. Gerade bei Muse wird der DFlash-Kopf pro nichtkausalem Block ausgeführt. Eine nachträgliche Änderung seiner Ausgabe spart den bereits berechneten Block nicht. Ein vorzeitiges Überspringen würde eine separate Prüfung der fünf Zielschichten und der Cache-Nachführung erfordern. Beides bleibt außerhalb von Test37.

## Reproduktion für die Entwicklung

Für den normalen Einsatz in Studio genügt das ZIP. Die separaten Auswertungen setzen einen Checkout dieses Zweigs voraus. Für die letzten beiden Befehle muss der Engine-Quellbaum wie im Windows-Workflow bis einschließlich Test37 vorbereitet sein. `ENGINE` steht für dessen Verzeichnis. Ein C++17-Compiler genügt für diese beiden Offline-Tests.

```sh
python -m unittest discover -s verification/analysis36
python -m unittest discover -s verification/analysis37
python verification/analysis37/coverage.py "$ENGINE" g++
python verification/analysis37/verifier.py "$ENGINE" g++
```

Der Abdeckungstest liest pro Zeile von links nach rechts die exakte Suche, das Lexikon und die Phrasensuche. Die vier Werte je Quelle stehen für Angebote, richtige erste Tokens, vorgeschlagene Tokens und übereinstimmende Präfixtoken. Bei den Textproben sind das die oben beschriebenen Wörter und Satzzeichen.

## Diagnose und nächste Entscheidung

Beim normalen Studio-Test die Standardwerte behalten. Für die Entwicklung kann `Q4R_NANO_LEX37=0` den Zähler-Prädiktor abschalten, `Q4R_NANO_PHRASE37=0` den Vergleich mit einer Änderung. Beide aus lassen die exakte Suche aktiv. Der alte Lookup-Schalter bleibt übergeordnet. `Q4R_SHADOW32=1` prüft Kandidaten ohne Übergabe an die Verifikation. `Q4R_MUSE_PACK37=0` deaktiviert beide Muse-Ergänzungen. Mit aktivem Packen und `Q4R_MUSE_ANCHOR37=0` bleibt nur die kompakte Übertragung. Prozess vor einer Gegenprobe neu starten.

Der [Protokollauswerter](../verification/analysis37/evidence37.py) ist für die Entwicklung bestimmt. Ein kompletter Einzelprozess pro Eingabe. Er prüft für `lexicon` und `phrase` die Rundensummen gegen `Q4R_CHAT37`, trennt die Muse-Freigabe vom tatsächlichen Abruf, speichert je Blockbreite die kompakten Transfers, die ausgelassenen Ankerprojektionen und die Rückfälle getrennt und liest ausschließlich bekannte Zähler und Kategorien aus. Die [Tests](../verification/analysis37/test_evidence37.py) decken Widersprüche, Teilfenster, falsche Breiten, Shadow und neue Anfragen ab. Die kumulativen `Q4R_PROGRESS36`-Zeilen enthalten weiterhin nur MTP und die alte exakte Suche in ihren getrennten Feldern. Für die beiden zusätzlichen Quellen den Antwortabschluss auswerten.

Für weitere Messungen die [Studio-Anleitung](TEST37_STUDIO.md) und die [offenen Vergleiche](TEST37_RESULTS.md) heranziehen. Maßgeblich sind korrekte Fortsetzung, Zeit je ausgegebenem Token und gesamte Antwortzeit einschließlich der Suche. Für einen fairen Vergleich bei gleichem Prompt, KV, physischem Batch und Gerätezustand mindestens drei abwechselnde Paare messen. Bei schlechten Treffern mit hoher Suchzeit die Schwellen oder die maximale Breite je Quelle ändern. Falls die Zeit weiterhin überwiegend im Zielmodell liegt, den [Nano-Plan für MXFP4, GDP und Sparse Attention](TEST36_PLAN.md) mit einem Geräteprofil priorisieren. Die [übrigen Kandidaten](TEST35_CANDIDATES.md) bleiben offen.
