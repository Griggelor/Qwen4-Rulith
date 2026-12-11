# Projekt- und Implementierungsreview, 11. Dezember 2026

**Stand: offen.** Geprüfter Projektstand: [`39b07dc`](https://github.com/Griggelor/Qwen4-Rulith/commit/39b07dc15b81bddc83a49db35d15287c0b37ff6d) auf `test16-topk-ties`. Der dazugehörige Test17-Engine-Build stammt aus `cb960b1`, die portable Qualifikation aus `76c41a6`.

## Prüfumfang und Belege

1. Build-, Quell- und Paketprovenienz sowie Reproduzierbarkeit älterer Kandidaten.
2. Tatsächlicher Studio/CLI-Einstieg, interner MTP-Head, QSA-Graph- und Kernel-Dispatch.
3. Benchmark- und Logauswertung. Vergleichbarkeit, Aussagekraft und Abdeckung.
4. Architektur- und Optimierungsentscheidungen für Qwen4 Q8_0 auf gfx1151. Abgleich mit Flash-Next-Kompatibilität und den Grenzen der bisherigen Messungen.
5. Zusammenfassung nach Auswirkung und Reihenfolge der Korrekturen.

Jeder Befund nennt Quelle, prüfbare Beobachtung, Auswirkung und vorgeschlagene Korrektur. Offene Hypothesen und nicht ausgeführte GPU-Tests werden als solche gekennzeichnet. Die Review-Commits sichern das Protokoll fortlaufend. Privat bereitgestellte Logs, Pfade, Prompts und Modellartefakte werden nicht übernommen.

## Protokoll

- Review begonnen. Aktiver Entwicklungskopf, Quell- und Paket-Commits identifiziert. [Test17 Native CI](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48784860141) und [portable CI](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48789152371) sind abgeschlossene Build-/Paketprüfungen. Für Test17 steht die physische GPU-Qualifikation aus.
