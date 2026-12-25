# Test74 · Start in Unsloth Studio

**[Test74-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51687582258/artifacts/17808504388)** · [Prüfsumme](PORTABLE.md) · [Ausführung und Vergleich](TEST74.md) · [Test73](https://github.com/Griggelor/Qwen4-Rulith/tree/test73-strix)

**[Erster Fast-Lauf ausgewertet](FIELD74.md).** Als nächste Kontrolle Base gegen Fast mit gleicher Last vergleichen. Das bisherige Paket getrennt behalten. Bei einer Sicherheitswarnung abbrechen.

1. Alten Server beenden, frisch entpacken und in Studio den neuen Ordner `hip` wählen. `.kpack` daneben lassen. Für den Vergleich mit einem frischen Slot und ohne geerbte Testoptionen starten. Gespeicherte Sitzungen behalten.
2. Nano UD-Q4_K_XL mit separatem Q8_0-MTP-Kopf und bisherigem Bildprojektor laden. GPU-Offload, ein Slot, maximal drei MTP-Tokens, positives Temperatursampling und automatischer Seed. Batch und Microbatch jeweils 2.048.
3. Im Log auf `Q4R_TEST74 profile=Fast requested=1 base=0 active=1 query=1 metrics=0` achten. Die Serverkennung `8929bf9a` bleibt absichtlich gleich. Einträge mit `Q4R_REPLAY74 phase=2` und steigendem `ready` oder `busy` belegen die Abfrage. Ein beschäftigter Stream ist normal.
4. Eine bekannte Passage wiederholen, dann verändern. Bei unauffälligem Verlauf den langen Werkzeuglauf mit neun Bildern, Anschlussfrage und zwei weiteren Bildern testen. Nur isolierte Aufgaben verwenden. Werkzeugwirkungen durch Rücklesen prüfen. Bei Bildfehlern, Schleifen oder doppelter Ausführung abbrechen.
5. Zusammenhängendes Serverlog ab Start sichern. Vor Weitergabe private Inhalte prüfen. Für den ersten Vergleich den Server beenden, den übergeordneten Ordner in `Test74-Base` umbenennen, `hip` neu wählen und dieselbe Aufgabe mit gleichem Ausgangszustand wiederholen.

Bei Fehlern den Prozess beenden und die vorherige Installation wieder wählen. Fehlende Replay-Meldungen sind ein Diagnosebefund. Keine Graphen erzwingen.

[Planung für Test75](CRUCIBLE75.md) · [Nächste Entscheidungen](ROADMAP.md#nächste-entscheidungen). Das Test74-Paket bleibt unverändert. Für den ersten Lauf keine zusätzlichen Queue- oder Testoptionen setzen.

[Status](STATUS.md) · [Roadmap](ROADMAP.md) · [Letzte Feldmessung](FIELD74.md)
