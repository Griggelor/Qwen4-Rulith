# Test63 Nano Complete R2 · Firefox blockiert den Download

23.12.2026 · [Status](STATUS.md) · [Prüfsumme](PORTABLE.md) · [Buildnachweis](../verification/analysis63/complete-r2.json)

**BLOCKED.** Das Paket vorerst weder freigeben noch starten. Ein Fehlalarm ist möglich. Der Auslöser bleibt ungeklärt.

## Beobachtung

Firefox zeigte beim Download von `Test63-Nano-Complete-R2.zip` die Warnung „Diese Datei enthält einen Virus oder Malware“. [Mozilla ordnet den Wortlaut dem Downloadschutz zu](https://support.mozilla.org/de/kb/suchen-und-verwalten-heruntergeladener-dateien). Die Kategorie für selten heruntergeladene Dateien ist davon getrennt. Firefox berücksichtigt laut [Beschreibung des Verfahrens](https://support.mozilla.org/de/kb/wie-funktioniert-schutz-vor-betrugsversuchen-und-schadprogrammen) auch die Herkunft und Google Safe Browsing. Der Screenshot liefert weder eine betroffene Datei im ZIP noch einen Erkennungsnamen. Ein lokaler Windows-Fund wurde nicht gemeldet.

## Geprüfte Kopie

- [GitHub-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51346861973), Artefakt 17667713112, 153.578.684 Byte, SHA-256 `93d41cb88a8fccc25806d55cae3aa50a7eba359dd35480583d51046a396aaf3b`. Die vorliegende Kopie und die separat von den CI-Läufern abgerufenen Kopien entsprechen dem GitHub-Digest. Für den blockierten Browsertransfer gibt es keinen unabhängig gemessenen Hash.
- [Paketprüfung](../verification/test63/recovery/package.py) erneut aus den festgelegten Eingaben durchgeführt. 335 Einträge, 334 Hashes im Manifest, 23 x64-Programme und Bibliotheken, 4.318 lokale Importverweise. Gegen R1 haben sich nur `START_HIER.txt`, `portable-manifest.json` und `hip/llama-common.dll` geändert. Der Starter ist bytegleich. Keine zusätzlichen Einträge.
- Die neue Bibliothek entspricht dem [Host-Build](../verification/test63/recovery/host.json). Im Vergleich mit R1 haben beide exakt dieselben 573 statischen Importpaare aus 19 Bibliotheken. Bei den benannten Exporten ändern sich fünf compilererzeugte Namen im MTP-Draft und `pause63r2` kommt hinzu. Das passt zum [Quellpatch](../verification/test63/recovery/recovery.patch). Die PE-Zertifikatstabellen von Starter und Hostbibliothek sind in beiden Revisionen leer. Daraus lässt sich keine Ursache der Warnung ableiten. Dynamisches Laden und Laufzeitverhalten sind damit nicht vollständig erfasst.

## Unabhängige Scanner

Im [Prüfablauf](../.github/workflows/test63-r2-scan.yml) wurde aus dem Archiv kein Programm gestartet. Keine zusätzliche Veröffentlichung und kein Upload zu einem öffentlichen Mehrfachscanner.

| Prüfung | Ergebnis |
| --- | --- |
| [Erster Defender-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51350290219/job/158643902158) | ZIP explizit übersprungen, Verzeichnis ohne Fund. Der erfolgreiche Exitcode allein genügte nicht. |
| [ClamAV 1.5.5, Datenbank 28220](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51350290219/job/158643902687) | 336 Dateien einschließlich Archiv, 0 infiziert. [Wiederholung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51351126861/job/158646753119) ebenfalls 0 von 336. Der Updatehinweis zum fehlenden clamd-Dienst betrifft die Benachrichtigung des Daemons. Der eigenständige Scanner lief mit aktualisierten Signaturen. |
| [Defender 1.1.26110.10, Signaturen 1.467.136.0](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51351126861/job/158646752425) | ZIP, entpackter Ordner, `hip/llama-common.dll` und `hip/llama-server.exe` einzeln ausdrücklich ohne Fund. |

Beim zweiten Durchlauf erzwingt die [dokumentierte Diagnoseoption für benutzerdefinierte Scans](https://learn.microsoft.com/en-us/defender-endpoint/command-line-arguments-microsoft-defender-antivirus) die Archivprüfung einschließlich ausgeschlossener Dateien und gibt den Befund direkt aus. Übersprungene Prüfungen oder fehlende ausdrückliche Ergebnisse lassen den Job scheitern. Keine Änderung an den Schutzeinstellungen des Nutzergeräts.

## Freigabe offen

Die Scans beantworten die Frage nach dem Safe-Browsing-Auslöser nicht. Die aktive Downloadempfehlung bleibt zurückgezogen. Für die weitere Klärung stehen Artefakt-ID, Digest, Zeitpunkt und Prüfläufe zur Verfügung. Keine kurzlebigen signierten Downloadlinks, lokalen Pfade oder privaten Protokolle veröffentlichen. Bei bestätigter Fehlklassifikation oder behobener Ursache den regulären Firefox-Download mit aktivem Schutz und anschließend die Identität des Pakets prüfen. Erst dann den Feldlauf neu bewerten. Der R1-Abbruch nach dem Bild-Prefill bleibt ein getrennter Befund.
