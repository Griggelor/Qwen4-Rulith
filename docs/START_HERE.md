# Einstieg · Test60

[Studio-Archiv](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069462/artifacts/17495895894) · [Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069462) · [Quellstand](https://github.com/Griggelor/Qwen4-Rulith/tree/50b2b7cdaf1ca51e83328af2f5f8dbbb7cb31d1e) · [Archivprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50935722719) · [Zwölf Versionen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50935722696)

**Nächster Entwicklungsschritt** ist [Test61](ROADMAP.md). Die [erste Feldserie](FIELD60.md) und die [Prüfung der Nano-Werkzeugausgabe](TOOLS61.md) sind ausgewertet. Für Schreibtests eine lokale Testablage verwenden, das Ergebnis getrennt zurücklesen und unbestätigte Änderungen nicht blind wiederholen.

1. Beide ZIP-Ebenen in einen neuen Ordner entpacken. In Unsloth Studio `hip` wählen und `.kpack` daneben lassen. Alle bisherigen Modell- und Projektordateien beibehalten.
2. Im letzten Serverprozess `Q4R_TEST60 build=50b2b7cdaf1ca51e83328af2f5f8dbbb7cb31d1e` prüfen. Den ersten Durchlauf ohne neue Variablen ausführen.
3. Flash Next zuerst mit reinem Text testen. Danach den gespeicherten langen Verlauf mit Bildern, ein zweites Bild und einen neuen Textchat vergleichen. Beim kurzen Text ist eine fehlende DFlash2-Probe allein kein Ladefehler.
4. Bei Nano einen kurzen Bildchat und den langen Werkzeuglauf getrennt prüfen. Für Muse einen tatsächlich als Muse erkannten Lauf mit Dateibearbeitung und freiem Text erfassen. Gleiche Modell- und Samplingbedingungen beibehalten.

[Schalter und Rückkehr zu Test59](BUILD60.md) · [Prüfsummen](PORTABLE.md) · [Roadmap](ROADMAP.md) · [Messverfahren](BENCHMARK_PROTOCOL.md) · [Ergebnisse](STATUS.md) · [Lokale Auswertung](../verification/analysis60/README.md)

Für die Weiterentwicklung auf [test60-strix](https://github.com/Griggelor/Qwen4-Rulith/tree/test60-strix) arbeiten. Die [Quellen](STRIX60.md), der [Flash-Feldvergleich](FIELD59.md) und der [lange Nano-Lauf](AGENT59.md) erklären die Entscheidungen. Originalgewichte, private Anfragen und Rohlogs bleiben außerhalb des Repositorys.
