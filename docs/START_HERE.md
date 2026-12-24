# Test67 · Studio auf Strix Halo

**[Radeon direkt testen](RADEON67.md)** · [Test67-Radeon-Check.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343/artifacts/17756786921) · [Test67-Radeon-Control.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343/artifacts/17757850252) · [Test67-Radeon-Prefill.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343/artifacts/17756861804) · [Test67-Radeon-Fast.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343/artifacts/17757895009)

Zuerst Check. Für den Prefill Control und Prefill bei gleicher Eingabe abwechseln. Fast fordert die kompatiblen Versuche zusammen an. Die Profile sind jeweils komplett.

## Nano Complete als Ausgangswert

[Test67-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51554473956/artifacts/17754397980) · [SHA-256](PORTABLE.md) · [Prüfprotokoll](TEST67.md)

1. Den alten Server beenden und das vollständige ZIP frisch entpacken. In Unsloth Studio den neuen Ordner `hip` wählen. `.kpack` bleibt daneben. Bei einer Sicherheitswarnung abbrechen.
2. NemoChonk Nano UD-Q4_K_XL mit dem bisherigen separaten Q8_0-MTP-Kopf und Bildprojektor laden. Kontext, Batch und Sampling beibehalten. Für die Mischsuche einen Slot und den Standard-Seed verwenden. Keine Zusatzschalter für diesen ersten Lauf.
3. Ohne importierte Slots zuerst den kurzen Chat mit der vorformulierten Antwort wiederholen. Danach denselben Werkzeugverlauf ohne produktive Schreibvorgänge prüfen. Den Bildlauf mit neun Bildern und einem separat nachgereichten Bild wiederholen. Bei einer Schleife abbrechen.

Der Server meldet `fa64ccd9`. `Q4R_ADMIT66 dict=1` bestätigt die Zulassung. `Q4R_DICT66` beschreibt die direkten Angebote und Annahmen. Bei `Q4R_MIX67` zählen `mixed` für gestartete Ketten, `reached` für erreichte Wörterbuchenden und `kept` für tatsächlich übernommene Wörterbuch-Tokens. Ein Treffer allein spart noch keinen Token. `Q4R_CHAIN67` zeigt im Trace die Einzelrunden.

Nur beim ursprünglichen Nano Complete ist für den getrennten Prüfmodus `Q4R_TRIAL67=check` nötig. Mit den neuen Radeon-Paketen diese Variable entfernen. Die Zusatzvergleiche kosten Zeit. Die Ergebnisse dieses Laufs nicht als Durchsatzwerte verwenden.

Das vollständige Serverlog vom Start bis zum Abschluss aufbewahren. Vor jeder Weitergabe private Inhalte prüfen. Bei Problemen den neuen Prozess beenden und den bisherigen [Test66-Ordner](PORTABLE.md) auswählen. Test63 R2 bleibt gesperrt.

[Status](STATUS.md) · [Roadmap](ROADMAP.md)
