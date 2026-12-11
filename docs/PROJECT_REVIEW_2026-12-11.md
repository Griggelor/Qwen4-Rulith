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

### 1. Build- und Paketprovenienz

**R01 · Hoch · bestätigt — Die Test16-Neupaketierung vom aktuellen Branchkopf scheitert an der mitgewachsenen Review-Policy.** Der Test16-Workflow checkt seinen Ausführungsstand aus und pinnt das Engine-Artefakt, liest aber die Review-Policy aus dem aktuellen Checkout. Der Export bettet die vollständige Policy ein und der Paketierer prüft auf exakte Gleichheit. Die Policy am erfolgreichen Test16-Paketiercommit `b396f41` enthält 42 Patches. Am Review-Stand sind es 44, mit den zwei QSA-Logging-Patches von Test17. Ein neuer Test16-Aufruf vom heutigen Kopf verwirft den historischen Export an dieser Prüfung, selbst bei korrekter Engine-ID und korrektem ZIP-Hash. Der alte erfolgreiche Lauf und das bereits veröffentlichte ZIP sind davon unabhängig. Test17 verwendet dieselbe mutable Referenz und hat bei künftigen Änderungen denselben Fehlermodus. Beleg ist die Mutation der Policy plus der deterministische Gleichheitscheck, nicht ein absichtlich gestarteter Fehlbuild. **Korrektur:** pro Test die Review-Policy aus dem exakt gepinnten Engine-/Paketierstand laden und separat auf ihren Hash prüfen. [Test16-Workflow](https://github.com/Griggelor/Qwen4-Rulith/blob/39b07dc15b81bddc83a49db35d15287c0b37ff6d/.github/workflows/windows-test16-portable.yml#L61-L78) · [Test17-Workflow](https://github.com/Griggelor/Qwen4-Rulith/blob/39b07dc15b81bddc83a49db35d15287c0b37ff6d/.github/workflows/windows-test17-portable.yml#L61-L78) · [Gleichheitsprüfung](https://github.com/Griggelor/Qwen4-Rulith/blob/39b07dc15b81bddc83a49db35d15287c0b37ff6d/portable/candidate_policy.py#L86-L99) · [eingebettete Policy](https://github.com/Griggelor/Qwen4-Rulith/blob/39b07dc15b81bddc83a49db35d15287c0b37ff6d/scripts/export_engine_test.py#L95) · [Test16-Policy](https://github.com/Griggelor/Qwen4-Rulith/blob/b396f417bfd34f26996d9944d109a79cdce15d14/docs/engine-only-test-policy.json)

**R02 · Mittel · bestätigt — Beide portablen Workflows hängen zur Wiederherstellung an einem früher ablaufenden Actions-Artefakt.** Der gemeinsame PathFix-Launcher wird über Artefakt `16293656468` geladen. Sein dokumentierter Ablauf ist am 16. Dezember, vor dem Test17-Engine-Export und vor dem vollständigen Test17-ZIP. Die SHA-/PE-Prüfungen sind sinnvoll und bleiben wirksam. Die Reproduzierbarkeit aus Git plus Engine-Pin allein endet an der Quelle des Launchers. Die fertigen ZIPs bleiben bis zu ihrem jeweiligen Ablauf verfügbar. **Korrektur:** exakten Launcher über einen dokumentierten, wiederholbaren Build oder ein dauerhaft adressierbares und geprüftes Artefakt bereitstellen. Laufzeit-, Herkunfts- und Lizenznachweise zusammen erhalten. [Launcher-Download](https://github.com/Griggelor/Qwen4-Rulith/blob/39b07dc15b81bddc83a49db35d15287c0b37ff6d/.github/workflows/windows-test17-portable.yml#L107-L115) · [Ablauf und Herkunft](https://github.com/Griggelor/Qwen4-Rulith/blob/39b07dc15b81bddc83a49db35d15287c0b37ff6d/docs/PORTABLE.md#L15)

**Geprüft und plausibel:** Test17 bindet die Native-Run-ID, SHA, Workflow-Datei, Artefakt-ID und den Archiv-Digest, prüft den eingebetteten Export erneut und erzwingt PathFix-, PE-, Windows-Smoke- und ZIP-Prüfungen. Diese Belege reichen für ein separat auslieferbares Diagnosepaket. Physische Dispatch-, Paritäts- und Performance-Nachweise sind noch offen. [Erfolgreiche Paketprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48789152371)
