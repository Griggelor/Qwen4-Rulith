# Portable Windows-Bauten für gfx1151

## Test74 · 25.12.2026

**[Test74-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51687582258/artifacts/17808504388)** · [Start](START_HERE.md) · [Vergleiche](TEST74.md) · [Nachweise](../verification/test74/complete.json)

| Eigenschaft | Wert |
| --- | --- |
| Windows x64, gfx1151 | 153847585 Byte, 335 Dateien, davon 331 gegenüber Test73 bytegleich |
| SHA-256 | `e1de3ddf1d477b5430cbedacb8d0608716735d11483143c71e3bd3972b0917ca` |
| Paketquellen | [37a55e0073](https://github.com/Griggelor/Qwen4-Rulith/tree/37a55e0073a4658a0bc241ad0747fd7ea23e6807) |
| HIP-Bau | [Windows](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51683488373) · [Pin](../verification/test74/hip.json) |
| Prüfungen und Export | [Windows und Linux](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51687582258) |
| GitHub-Aufbewahrung bis | 2027-01-23T23:42:20Z |

Neu sind der Starter, die HIP-DLL, das Manifest und die Starthinweise. Beide Kpack-Dateien, die BF16-Projektion, die Serverimplementierung, alle mitgelieferten Laufzeiten und die Lizenzdateien bleiben erhalten. Nur das Komplettarchiv ausliefern. Interne Teilarchive sind Bauprodukte. Die Überprüfung der statischen Abhängigkeiten erfasst dynamische Ladevorgänge nur teilweise. [Erster Studio-Lauf auf der 8060S](FIELD74.md) ausgewertet. Paarvergleich und numerische Geräteparität bleiben offen.

## Test73 · Nano in Unsloth Studio

**[Test73-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51653072747/artifacts/17794854184)** · [Start](START_HERE.md) · [Prüfprotokoll](TEST73.md) · [Windows und Scanner](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51653072747) · [Prüfsummen und Status](../verification/test73/complete.json)

| Eigenschaft | Wert |
|---|---|
| Archiv | 153847710 Byte, 335 Dateien. GitHub-Aufbewahrung bis 2027-01-23T19:34:01Z |
| SHA-256 | `afd6578c87708ab7f3c77b14f6708a94947beedfc723e6db9e59225953364b29` |
| Paketquellen | [`3a64d29928bc58fe2a5049faf3da7fcee69edcd6`](https://github.com/Griggelor/Qwen4-Rulith/tree/3a64d29928bc58fe2a5049faf3da7fcee69edcd6) |
| Windows-Server | [`8929bf9a`](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51648972930) · [Prüfsummen](../verification/test73/server.json) |
| HIP | [`37f5d9bb`](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51648836920) · [Prüfsummen](../verification/test73/hip.json) · [gfx1151](../verification/test73/hip73_isa.json) |
| Separate CPU-Integration | [163 Anfragen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51648972960) · [18 Antworten mit neun Einstellungen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51650259442) · [16 Antworten zur Paarwahl](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51650724655) |
| Scanner | [Defender](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51653072747/job/159667261521) und [ClamAV](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51653072747/job/159666052504) ohne Fund |

Im [ersten Windows-Prüfauftrag](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51653072747/job/159666052606) scheiterte die Aktualisierung der Defender-Signaturen vor dem Scan an einem RPC-Fehler. Im Wiederholungsauftrag wurde dasselbe Archiv anhand der unveränderten SHA-256 bestätigt. Sieben Scans mit Defender und der Abgleich durch ClamAV mit 336 geprüften Dateien blieben ohne Fund.

Nach Download alle 335 Dateien aus den gebundenen Eingaben und dem enthaltenen Starter rekonstruiert. 23 x64-Programme und Bibliotheken, 4334 lokale Importsymbole geprüft. Dynamisches Nachladen ist nur teilweise getestet. Studio, echter Bildverlauf, Gerätekorrektheit und Geschwindigkeit offen. Frühere Archive getrennt aufbewahren.

## Test72 · Nano in Unsloth Studio

**[Test72-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51634116714/artifacts/17788845102)** · [Start](START_HERE.md) · [Windows und Scanner](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51634116714) · [Maschinenlesbarer Nachweis](../verification/test72/complete.json)

| Eigenschaft | Wert |
|---|---|
| Archiv | 153842188 Byte, 335 Dateien, laut GitHub verfügbar bis 2027-01-23T17:29:51Z |
| SHA-256 | `390387872e823cb6dc8fbd52fb368df86dcb9e26e7f726d282b1ee47d9604b61` |
| Paketquellen | [`48c9653d12b62f6487d4613e1afbf279bce35696`](https://github.com/Griggelor/Qwen4-Rulith/tree/48c9653d12b62f6487d4613e1afbf279bce35696) |
| Windows-Server | [`152e3837`](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51630120755) · [Prüfsummen](../verification/test72/server.json) |
| HIP | [`d897c115`](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51629858229) · [Prüfsummen](../verification/test72/hip.json) · [gfx1151](../verification/test72/hip72_isa.json) |
| Windows-HTTP | [161 isolierte CPU-Anfragen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51630120739) · [Ergebnisse](../verification/test72/synthetic.json) |
| Scanner | [Defender](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51634116714/job/159602745957) und [ClamAV](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51634116714/job/159602746003) ohne Fund |

Nach erneutem Download und [Rekonstruktion](../verification/test72/verify_archive.py) stimmen alle Dateien mit dem erwarteten Inhalt überein. 330 Einträge unverändert gegenüber Test71. 23 x64-Dateien und 4334 lokale Importbindungen statisch geprüft. Der neu gebaute Common-Kandidat diente dem Exportabgleich. Im fertigen Paket bleibt die bisherige `llama-common.dll` mit der SHA-256 aus Test71 enthalten. Keine Modellgewichte enthalten. Beide Scans sind Momentaufnahmen. Bei lokalen Sicherheitswarnungen abbrechen.

## Test71 · Nano in Unsloth Studio

**[Test71-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51607251054/artifacts/17777181926)** · [Start](START_HERE.md) · [Prüflauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51607251054) · [Paketnachweis](../verification/test71/complete.json)

| Eigenschaft | Wert |
|---|---|
| Archiv | 153828405 Byte, 335 Dateien, laut GitHub verfügbar bis 2027-01-23T14:47:49Z |
| SHA-256 | `a87d3e72a3217268e696b1893fa310c4d9e2f6224921b9a8f238f46952b3b327` |
| Paketquellen | [`fe76da710aaf31eb8c4a2bcb09436dabbc5344b2`](https://github.com/Griggelor/Qwen4-Rulith/tree/fe76da710aaf31eb8c4a2bcb09436dabbc5344b2) |
| Windows-Server | [`54f5b154`](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51605220205) · [Prüfsummen](../verification/test71/server.json) |
| HIP | [`98b5c3b7`](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51603428645) · [Prüfsummen](../verification/test71/hip.json) · [gfx1151](../verification/test71/hip71_isa.json) |
| Windows-HTTP | [161 isolierte CPU-Anfragen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51605219993) · [Ergebnisse](../verification/test71/synthetic.json) |
| Scanner | [Defender](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51607251054/job/159513069887) und [ClamAV](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51607251054/job/159513069890) ohne Fund |

Nach erneutem Download und [Rekonstruktion](../verification/test71/verify_archive.py) waren 329 Dateien bytegleich mit Test70, darunter MTMD, beide .kpack-Dateien und die Lizenzdateien. Geändert wurden `START_HIER.txt`, `hip/ggml-hip.dll`, `hip/llama-common.dll`, `hip/llama-server-impl.dll`, `hip/llama-server.exe`, `portable-manifest.json`. Alle 334 Dateihashes im Manifest geprüft. 23 x64-Programme und Bibliotheken und 4334 statische lokale Symbolverweise überprüft. Dynamisches Laden ist nur im Rahmen der Windows-Proben erfasst. Der [erste Studio-Lauf](FIELD71.md) belegt elf abgeschlossene Antworten und elf GPU-Bildbatches. Geräteparität, Bildqualität und kontrollierte Geschwindigkeitsvergleiche stehen aus. [Testprotokoll](TEST71.md)

## Test70 · Nano in Unsloth Studio

**[Test70-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51599502077/artifacts/17773727265)** · [Start](START_HERE.md) · [Prüflauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51599502077) · [Paketnachweis](../verification/test70/complete.json)

| Eigenschaft | Wert |
|---|---|
| Archiv | 153779003 Byte, 335 Dateien, laut GitHub verfügbar bis 2027-01-23T14:01:12Z |
| SHA-256 | `b7c4f8d2ca7596f7df6ec2b1fb7a30eee5db3f0e267696acc3d95825cd13a002` |
| Paketquellen | [`2eda4e18f41b4b96167b8aee54279a5fc5bb5386`](https://github.com/Griggelor/Qwen4-Rulith/tree/2eda4e18f41b4b96167b8aee54279a5fc5bb5386) |
| Windows-Server | [`221d09dc`](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51592178060) · [Prüfsummen](../verification/test70/server.json) |
| HIP | [`04989795`](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51594444596) · [Prüfsummen](../verification/test70/hip.json) · [gfx1151](../verification/test70/hip70_isa.json) |
| Windows-HTTP | [161 isolierte CPU-Anfragen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51595346399) · [Ergebnisse](../verification/test70/synthetic.json) |
| Scanner | [Defender](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51599502077/job/159486752910) und [ClamAV](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51599502077/job/159486752914) ohne Fund |

Nach erneutem Download und [Rekonstruktion](../verification/test70/verify_archive.py) waren 329 Dateien bytegleich mit Test69, darunter MTMD, beide .kpack-Dateien und die Lizenzdateien. Geändert wurden `START_HIER.txt`, `hip/ggml-hip.dll`, `hip/llama-common.dll`, `hip/llama-server-impl.dll`, `hip/llama-server.exe`, `portable-manifest.json`. Alle 334 Dateihashes im Manifest geprüft. 23 x64-Programme und Bibliotheken und 4334 statische lokale Symbolverweise überprüft. Dynamisches Laden ist nur im Rahmen der Windows-Proben erfasst. GPU-Parität, reale Bildqualität, Leistung und Studio-Betrieb stehen aus. [Testprotokoll](TEST70.md)

## Test69 · Nano in Unsloth Studio

**[Test69-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51581827107/artifacts/17766921058)** · [Start](START_HERE.md) · [Prüflauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51581827107) · [Paketnachweis](../verification/test69/complete.json)

| Eigenschaft | Wert |
| --- | --- |
| Archiv | 153745519 Byte, 335 Dateien, verfügbar bis 2027-01-23T12:12:28Z |
| SHA-256 | `710afcbf05d111e420da196d8c6e395f11520365760bce0a60ba2af21c575345` |
| Paketquellen | [`529e5494ae3ed3fab317c7153aa054b308b34e08`](https://github.com/Griggelor/Qwen4-Rulith/tree/529e5494ae3ed3fab317c7153aa054b308b34e08) |
| Windows-Server | [`0654fa3f`](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51576772165) · [Prüfsummen](../verification/test69/server.json) |
| HIP | [`15169980`](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51575943060) · [Prüfsummen](../verification/test69/hip.json) · [gfx1151](../verification/test69/hip69_isa.json) |
| Scanner | [Defender](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51581827107/job/159427743028) und [ClamAV](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51581827107/job/159427743071) ohne Fund |

Nach erneutem Download und [Rekonstruktion](../verification/test69/verify_archive.py) waren 329 Dateien bytegleich mit Test68, darunter MTMD, die beiden .kpack-Dateien und die Lizenzdateien. Geändert wurden `START_HIER.txt`, `hip/ggml-hip.dll`, `hip/llama-common.dll`, `hip/llama-server-impl.dll`, `hip/llama-server.exe`, `portable-manifest.json`. Alle 334 Dateihashes im Manifest geprüft. 23 x64-Programme und Bibliotheken, 4332 statische lokale Symbolverweise überprüft. Dynamische Ladevorgänge wurden nur im Umfang der Windows-Tests ausgeführt. Der [reale Studio-Lauf auf der Radeon](FIELD69.md) ist ausgewertet. Numerische Parität, Bildqualität und reproduzierbarer Geschwindigkeitsvorteil bleiben offen.

## Test68 · Ein vollständiges Studio-Paket

**[Test68-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51573181105/artifacts/17763132759)** · [Start im Test68-Zweig](https://github.com/Griggelor/Qwen4-Rulith/blob/test68-strix/docs/START_HERE.md) · [Prüflauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51573181105) · [Paketnachweis](../verification/test68/complete.json)

| Eigenschaft | Wert |
|---|---|
| Archiv | 153702731 Byte, 335 Dateien, gültig bis 2027-01-23T11:17:56Z |
| SHA-256 | `b0f739caaeabb5294a6087731983d34c335be881c9ad7803c793aad4e28c53e5` |
| Paketquellen | `76cca062d22e6a0711c5f3317e72861ef55d4f1f` |
| Server | `0d00f00b3404f8130ee479fa11291f98f29ab022` |
| Bibliotheken | [Server und Common](../verification/test68/server.json) · [HIP](../verification/test68/hip.json) · [gfx1151](../verification/test68/hip68_isa.json) |

Nach dem Download blieben 329 von 335 Dateien gegenüber Test67 Nano Complete bytegleich, darunter MTMD, .kpack und die Lizenzdateien. Geändert wurden `START_HIER.txt`, `hip/ggml-hip.dll`, `hip/llama-common.dll`, `hip/llama-server-impl.dll`, `hip/llama-server.exe`, `portable-manifest.json`. Der [Archivprüfer](../verification/test68/verify_archive.py) vergleicht die extrahierten Inhalte anhand der internen Archive und des enthaltenen Starters, prüft die Startermerkmale, alle 334 Manifestwerte sowie die statischen PE-Importe. Kein vollständiger Nachweis für dynamische Ladevorgänge. Die vorherigen Pakete bleiben als historische Vergleichsstände dokumentiert.

Der Starter wählt Fast für das Experiment. Windows-CPU-Tests und beide Scanner bestanden. Hardware, echtes Studio, Bildqualität und Geschwindigkeit bleiben offen. Test63 R2 bleibt gesperrt.

## Test67 · Radeon-Profile für Studio

[Reihenfolge und Logmarker](RADEON67.md) · [Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343) · [Nachweise](../verification/test67/radeon/artifacts.json)

| Separates vollständiges Paket | Byte | SHA-256 |
|---|---:|---|
| [Test67-Radeon-Check.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343/artifacts/17756786921) | 153687422 | `866f4c5f560e2d02d868d45a7a253f3fc31cfd73c7a1d0baba1d51cb3e1f6973` |
| [Test67-Radeon-Control.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343/artifacts/17757850252) | 153687427 | `f75256a1cc1ce9355b97558d0bbc38273c762caa1165599a56ab471899900ff2` |
| [Test67-Radeon-Prefill.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343/artifacts/17756861804) | 153687424 | `92c9ccc97960bb86a318721f523cd85290f94c68fa4102ed4f23f5cd787e1f6e` |
| [Test67-Radeon-Fast.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51559397343/artifacts/17757895009) | 153687435 | `79be75d40dd8c227d3de68b767debfdfa8142639d3a51bfd1154a78fb4d329e0` |

Alle vier GitHub-Artefakte sind bis 23.01.2027 befristet. Je 335 Dateien. Gegenüber Nano Complete ändern sich der native Starter, START_HIER.txt und das Manifest. Alle 332 übrigen Dateien einschließlich Server, HIP, MTMD, .kpack und Lizenzen sind bytegleich. Die unabhängige Prüfung nach erneutem Download umfasst SHA-256, Dateidifferenz, alle 334 Manifestwerte und PE-Importe. Windows-Startproben, synthetische Nano-HTTP-Tests, Defender und ClamAV bestanden. Studio mit echten Modellen, GPU-Parität und Durchsatz bleiben offen.

## Test67 · Nano Complete

[Test67-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51554473956/artifacts/17754397980) · 153.683.481 Byte · [Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51554473956) · [Nachweis](../verification/test67/complete.json)

SHA-256 `e4cb91c15f74d9576d3b7b2e056fd0a95199fb8fb3c981a117c1433a1d0261ef`

GitHub Actions, hinterlegtes Ablaufdatum 2027-01-23 UTC. Das vollständige Archiv enthält 335 Dateien. Gegenüber Test66 ändern sich ausschließlich Server, gemeinsame Bibliothek, HIP-Backend, Starttext und Manifest. Launcher, Projektorbibliothek, beide Kpack-Dateien und Lizenzen bleiben bytegleich. Die drei DLLs gehören zusammen. [Installation](START_HERE.md) · [Tests und Grenzen](TEST67.md)

## Test66 · Nano Complete

[Test66-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51464474260/artifacts/17716839893) · 153.611.389 Byte · [Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51464474260) · [Nachweis](../verification/test66/complete.json)

SHA-256 `73f0ed52e58a26f29c6da57c96815565ba082d453c69be3c672fc3dbe49fb5cb`

335 Dateien. Gegenüber Test65 unterscheiden sich nur Server-DLL, Manifest und Starttext. Der Launcher, die beiden Kpacks, HIP, MTMD sowie alle Lizenzhinweise bleiben unverändert. Windows-CPU-Tests, unabhängiger Dateivergleich, Defender und ClamAV bestanden. GPU und Bildqualität auf der 8060S noch offen. GitHub meldet als Ablaufzeit 2027-01-22T23:36:29Z. [Studio-Einrichtung](START_HERE.md).

## Test65 · Nano Complete

[Test65-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51455446385/artifacts/17713264213) · 153.603.335 Byte · [Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51455446385) · [Nachweis](../verification/test65/complete.json)

SHA-256 `ed7f4f4bf3f5e9e26eec41e54052baa4c5002d6d1c7b2c6a69662ed7d2f8255a`

335 Dateien. Die beiden Kpacks und der Server sind unverändert. Neu sind HIP, MTMD, Manifest und Starttext. Windows-CPU, Archivvergleich, Defender und ClamAV bestanden. GPU und Bildqualität offen. GitHub meldet als Ablaufzeit 2027-01-22T22:42:51Z. [Studio-Einrichtung](START_HERE.md).

## Test64 · Nano Complete

[Test64-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51424375304/artifacts/17702200519) · 153.602.001 Byte · [Paketlauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51424375304) · [Prüfprotokoll](TEST64.md) · [Nachweis](../verification/test64/complete.json)

SHA-256 `c63cee65fb3a920749f8bdf4d4ad61393feb57856226b451e0c5ac74857e50a9`

[Studio-Einrichtung](START_HERE.md). 335 Dateien einschließlich beider Kpacks. GitHub meldet als Ablaufzeit 2027-01-22T19:57:35Z. Windows-CPU, Archivvergleich, Defender und ClamAV bestanden. Bei Sicherheitswarnung abbrechen. GPU, Firefox und reale Studio-Aufgaben offen.

## Archiv Test63

## R6 · ein Diagnosepaket für Windows x64

[Test63-Nano-Complete-R6.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51410885721/artifacts/17695656875) · Artefakt 17695656875 · 153.596.015 Byte · [Windows-Paket und Scans](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51410885721) · [Artefaktdaten](../verification/analysis63/complete-r6.json)

SHA-256 `a66a46d84a3f5f38eea3831ddb5780078c3147a2e959b60163054dbdcae17e6e`

[Einrichtung](START_HERE.md) · [Änderungen und Grenzen](TEST63R6.md). Ein Archiv mit 335 Dateien einschließlich beider Kpacks. GitHub meldet als Ablaufzeit 2027-01-22T18:50:28Z. Defender und ClamAV ohne Fund. Firefox und reale GPU-Ausführung offen. Bei Warnung abbrechen. [R5](FIELD63R5.md) ist die funktionale Rückfallversion.

## R5 · archiviertes Diagnosepaket für Windows x64

[Test63-Nano-Complete-R5.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51391739180/artifacts/17686838405) · Artefakt 17686838405 · 153.592.545 Byte · [Prüflauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51391739180) · [Artefaktdaten](../verification/analysis63/complete-r5.json)

SHA-256 `a446b9202cdfae751549f231766c261c206c43ae0a07d81d203ee6e61b347e1d`

[Einrichtung](START_HERE.md) · [Bildkorrektur und Grenzen](TEST63R5.md). Das GitHub-Artefakt läuft am 2027-01-22T17:17:33Z ab. 335 Dateien einschließlich beider Kpacks. Defender und ClamAV ohne Fund. [Bildchat auf gfx1151](FIELD63R5.md) mit CPU-Wiederholung erfolgreich. Firefox ungeprüft. Bei Warnung abbrechen.

## R4 · archiviertes Diagnosepaket für Windows x64

[Test63-Nano-Complete-R4.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51384851551/artifacts/17685700104) · Artefakt 17685700104 · 153.590.155 Byte · [Prüflauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51384851551) · [Artefaktdaten](../verification/analysis63/complete-r4.json)

SHA-256 `eff4b5d3bc3501f2e1cf8b0c4008fdbf7429574bded3b21d7e33f8ce788d2ec0`

[Einrichtung](START_HERE.md) · [Änderungen](TEST63R4.md). GitHub meldet als Ablaufzeitpunkt 2027-01-22T16:44:21Z. Enthält 335 Dateien einschließlich beider Kpacks. Defender und ClamAV ohne Fund. Firefox und gfx1151 stehen aus. Bei einer Warnung abbrechen.

## R3 · archiviertes Diagnosepaket für Windows x64

[Test63-Nano-Complete-R3.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51363914699/artifacts/17674024881) · Artefakt 17674024881 · 153.584.890 Byte · [Prüflauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51363914699) · [Artefaktdaten](../verification/analysis63/complete-r3.json)

SHA-256 `5064501bcf0841da385d211a741ddbd6b484ae3826fb31563f2372b63b25e5d9`

[Einrichtung](START_HERE.md) · [Änderungen](TEST63R3.md). GitHub meldet als Ablaufzeitpunkt 2027-01-22T15:07:16Z. Das Archiv enthält 335 Dateien einschließlich beider Kpacks. Keine weiteren Downloads erforderlich. Defender und ClamAV meldeten beim geprüften Archiv und den entpackten Dateien keinen Fund. Browserwarnungen beachten und bei Warnung abbrechen. Geräteprüfung offen.

## R2 · Archivnachweis

**R2-Feldtest pausiert.** Firefox blockiert den Download mit einer Malwarewarnung. Bitte weder freigeben noch starten. [Untersuchung und offene Freigabe](FIREFOX63R2.md).

`Test63-Nano-Complete-R2.zip` · Artefakt 17667713112 · 153.578.684 Byte · [Windows-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51346861973) · [Anleitung](START_HERE.md) · [Paketnachweis](../verification/analysis63/complete-r2.json)

SHA-256 `93d41cb88a8fccc25806d55cae3aa50a7eba359dd35480583d51046a396aaf3b`

R2 enthält den [Schutz gegen ungültige MTP-Vorschläge](FIELD63R1.md) und die Vorlagenkorrektur. GitHub-Ablauf in UTC `2027-01-22T13:44:54Z`.

Nach Download alle 335 Dateien, 23 PE-Dateien, 4.318 lokale Importverweise und beide Kernelpakete geprüft. Gegenüber R1 nur llama-common.dll, START_HIER.txt und portable-manifest.json geändert.

## Archiv · R1 mit Startkorrektur und Abbruch im MTP-Sampler

**[Test63-Nano-Complete-R1.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51342436724/artifacts/17667695504)** · 153.576.714 Byte · [Windows-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51342436724) · [Anleitung](START_HERE.md) · [Paketnachweis](../verification/analysis63/complete-r1.json)

SHA-256 `5675cfab3220a2a95478318211f9c66f2622ff6f8a9319f1e179fa50a65207cb`

R1 korrigiert den [Startfehler mit der eingebetteten Vorlage](FIELD63.md). Einmal vollständig in einen leeren Ordner entpacken, hip in Studio auswählen und .kpack daneben belassen. Keine Umgebungsvariablen oder Modelländerungen nötig. GitHub-Ablauf in UTC `2027-01-22T13:22:39Z`.

Nach Download erneut alle 335 Dateien, 23 PE-Dateien, 4.318 lokale Importverweise und beide Kernelpakete geprüft. Gegenüber Complete wurden nur llama-common.dll, START_HIER.txt und portable-manifest.json ersetzt.

## Archiv · Erste Complete-Ausgabe mit Startfehler bei UD-Q4_K_XL

**[Test63-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51333832629/artifacts/17663690541)** · 153.576.042 Byte · [Paketprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51333832629) · [Kurzanleitung](START_HERE.md) · [Funktionsumfang](BUILD63.md)

SHA-256 `0e6eeaceafbdaffe7e939aacbefd2b2ecca51355c8dfff91d2c7d0591407e1ba`

Angemeldet herunterladen, einmal in ein neues Verzeichnis entpacken und `hip` in Unsloth Studio auswählen. Das ZIP enthält `hip`, `.kpack`, die Lizenzen, die Startanleitung und das Manifest direkt auf der ersten Ebene. Kein zweites ZIP und keine Einrichtung über Umgebungsvariablen. GitHub meldet als Ablauf den 22.01.2027 um 13:39 Uhr MEZ.

Der [Starter](https://github.com/Griggelor/Qwen4-Rulith/tree/01bc960c0c8c7872f9347821161fc02d3b72ccb0/verification/test63/complete) verwendet die acht DLLs des unveränderten [nativen Test63-Baus](https://github.com/Griggelor/Qwen4-Rulith/tree/4dc131e19586fc3042a1c654e1b21e2bc4d1812a). Nach dem Hochladen wurden beide Kernelpakete, alle 335 Einträge, 23 PE-Dateien, 4.318 lokale Importverweise und sämtliche Dateihashes erneut geprüft. Im Vergleich zu Test63-Studio ändern sich nur der Starter, die Startanleitung und das Manifest. [Maschinenlesbarer Nachweis](../verification/analysis63/complete.json).

## Archiv · Einzelprofile von Test63

Die folgenden Pakete bleiben als Entwicklungsreferenzen erhalten. Die Angaben zum doppelten Entpacken gelten nur für das Archiv der früheren Bauten.

[Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51318714682/artifacts/17658408616) · [Nano-PP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737134/artifacts/17659078606) · [Nano-Duo](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737134/artifacts/17660585309) · [Nano-Index](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737134/artifacts/17659882975) · [Nano-Gather](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737134/artifacts/17660106376) · [Nano-Trace](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737134/artifacts/17659528958) · [Nano-TracePP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737134/artifacts/17658614402)

[Modellfreier IndexCheck](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737294/artifacts/17659512956) · [Hinweise zum Vergleich](../verification/test63/device/README.md)

[Windows-HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51318714682) · [Engine-Commit](https://github.com/Griggelor/Qwen4-Rulith/tree/4dc131e19586fc3042a1c654e1b21e2bc4d1812a) · [Archivprüfung und Starter](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737134) · [Modellfreier Prüfer](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737294) · [Anwendung und Grenzen](BUILD63.md) · [Prüfprotokoll](../verification/test63/README.md)

Sieben vollständige Studio-Pakete und ein gesondertes Prüfarchiv. GitHub-Anmeldung erforderlich. Frühester gemeldeter Ablauf am 22.01.2027 um 12:52 Uhr MEZ. [Maschinenlesbarer Nachweis](../verification/analysis63/packages.json). Die erste Zeile je Paket nennt das äußere GitHub-Artefakt, die zweite das innere ZIP. Beide Ebenen jeweils in einen neuen Ordner entpacken. Für Studio `hip` wählen und `.kpack` daneben belassen. IndexCheck ist ein eigenständiges Diagnoseprogramm. Keine Modellgewichte enthalten.

| Archiv | Bytes | SHA-256 |
| --- | ---: | --- |
| [Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51318714682/artifacts/17658408616) | 150176087 | `cbadda7b4a97b6aea01db149c90fa5ce08f76e3b7edc889d5e952ee1728fcc9b` |
| `Qwen4-Rulith_Portable_gfx1151_Test63-Studio.zip` | 150175879 | `dc77d2c36ac9b9a36191fcd8b872829aaeb1f8b89a96d16ffcc4294989bdf960` |
| [Nano-PP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737134/artifacts/17659078606) | 151440476 | `ed0117eae40147477e069a49a789c78b218158998333998d6f8db0214885207a` |
| `Qwen4-Rulith_Portable_gfx1151_Test63-Nano-PP.zip` | 151440266 | `4f8370f90ec42593baa45d52aa61074bf8055d9d38e0ec5d9ed5dd8d3e8f8485` |
| [Nano-Duo](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737134/artifacts/17660585309) | 151440504 | `6a1301644fc1a1f1d6a038cfddcd99664e03411634b7507a8b6ad535c25d1647` |
| `Qwen4-Rulith_Portable_gfx1151_Test63-Nano-Duo.zip` | 151440292 | `bcd1225710b95b5269e5d05d6756e06cdb5e10084692a9f9fa987c27e4e9583e` |
| [Nano-Index](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737134/artifacts/17659882975) | 151440523 | `812bb9fe01ad5343e25716e422491ee023ea9f97b93ba60f666ae1601257899b` |
| `Qwen4-Rulith_Portable_gfx1151_Test63-Nano-Index.zip` | 151440307 | `fac1ae432ebf3008347f925ed2f3f00ebf0d9f521fb59a12daca1cd8a421c686` |
| [Nano-Gather](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737134/artifacts/17660106376) | 151440525 | `ff9a8533849eb5b4a9f4556553576c8fdf96848e9985b90c5ff436abe0d373d5` |
| `Qwen4-Rulith_Portable_gfx1151_Test63-Nano-Gather.zip` | 151440307 | `1a5a980a6717f3c72cb8e16654d395011aa90a25f98df6f9a50cb86d05b711ff` |
| [Nano-Trace](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737134/artifacts/17659528958) | 151440630 | `fef2c47f47e4dcc589faa2513be13bd5187fd7f861f68b13fad5a2c109b5d18e` |
| `Qwen4-Rulith_Portable_gfx1151_Test63-Nano-Trace.zip` | 151440414 | `763113cf5046aab067dc3f1a6ea84df80b2352825db85512708b7c79eabd7377` |
| [Nano-TracePP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737134/artifacts/17658614402) | 151440537 | `159ec48aecf7d5840175307afeac1b68b73f9804b1568a54e0682a0692a4f97b` |
| `Qwen4-Rulith_Portable_gfx1151_Test63-Nano-TracePP.zip` | 151440317 | `a3936b0118b2fcc31aefa865fec9d7463e57dc7fb045c7e46a8b6a075bca6295` |
| [IndexCheck](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51325737294/artifacts/17659512956) | 151554569 | `dda72c6bb13e3cc966c4e538b81b0e38602e2aa42027ebccf30a14a2608ba369` |
| `Qwen4-Rulith_gfx1151_Test63-IndexCheck.zip` | 151554371 | `012b790daf0f506b3d93728b05b6a0b9e968ef88a9467d43612e4f83c2de1f39` |

Der unabhängige Abgleich des Standardpakets umfasste 335 Einträge, 153 Quellprüfsummen, 23 Windows-Binärdateien und 4.318 lokale Importverweise. Dynamische Ladewege sind damit nur teilweise abgedeckt. Die sechs Studio-Varianten ändern ausschließlich `hip/llama-server.exe`, `START_HIER.txt` und `portable-manifest.json`. DLLs, Laufzeit, Kernelpakete und Lizenzdateien bleiben bytegleich. Das Studio-Manifest entsteht vor den Laufprüfungen. IndexCheck enthält zusätzlich das Prüfprogramm, eigene Startinformationen und einen eigenen Herkunftsnachweis.

## Gufo für unverändertes Studio

Gufo ist nach **[OwnGufo](https://github.com/Griggelor/OwnGufo/tree/studio/integrations/stock-studio)** umgezogen. [Windows-Pakete](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/PORTABLE.md) · [Roadmap](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/ROADMAP.md) · [Prüfstand](https://github.com/Griggelor/OwnGufo/blob/studio/integrations/stock-studio/STATUS.md).

## Test62 · Windows x64 für Unsloth Studio

[Test62-Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033583134/artifacts/17539355867) · [Test62-Nano-PP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040670955/artifacts/17538064183) · [Test62-Nano-MTP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040670955/artifacts/17539318519)

[Bau des Standardpakets](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033583134) · [Engine-Quellstand](https://github.com/Griggelor/Qwen4-Rulith/tree/d66da40f357372ab1dc7035424cfee2b59e15047) · [Archivprüfung und Varianten](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040670955) · [Einsatz und Rückfall](BUILD62.md)

Alle drei sind vollständige eigenständige Studio-Pakete. GitHub nennt als frühesten Ablauf den 21.01.2027 um 11:56 Uhr MEZ. Angemeldet herunterladen, beide ZIP-Ebenen in jeweils ein eigenes Verzeichnis entpacken und in Unsloth Studio `hip` auswählen. `.kpack` bleibt direkt daneben. Modelle, Projektoren und weitere Gewichte bleiben separat. Die äußere Prüfsumme gilt für das von GitHub gelieferte Artefakt, die innere für das darin enthaltene Archiv.

| Archiv | Bytes | SHA-256 |
| --- | ---: | --- |
| [Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51033583134/artifacts/17539355867) | 150162407 | `5824514bfc91dfbc194f656c5b102c63b7989874065bec694800086292236f93` |
| `Qwen4-Rulith_Portable_gfx1151_Test62-Studio.zip` | 150162199 | `e6d3325bcf176bc2c79bf1bf5d50a217d61f72eb31d88239e0c20bd72fb1d87b` |
| [Nano-PP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040670955/artifacts/17538064183) | 151420223 | `263a208d6103eb8c4262a2927176059a3b6a2bf39ef802be5e343f1b409ce2e4` |
| `Qwen4-Rulith_Portable_gfx1151_Test62-Nano-PP.zip` | 151420013 | `dce6e7d7a9ba17f3a3b98692cf6ffaf802c0fb2c0673602ecf43a468a3e6dac0` |
| [Nano-MTP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51040670955/artifacts/17539318519) | 151420221 | `76087b1f98e489cf36669d67ce4c9083290a3f1c2394c5d50a7d283f001b88a8` |
| `Qwen4-Rulith_Portable_gfx1151_Test62-Nano-MTP.zip` | 151420009 | `3f0b3d86aeaa7ab5124576d90bf2661ad6163869274a9adfc2f46a05760df862` |

Die Standardausgabe enthält 335 Einträge. 152 Quelldateien, 23 Windows-Programme und Bibliotheken sowie 4318 lokale Importverweise wurden geprüft. Der statische Importabgleich deckt dynamisch geladene Komponenten nur teilweise ab. Die Prüfung nach dem Entpacken ist im jeweiligen Actions-Lauf ausgewiesen. Die Manifeste entstehen zuvor.

Die Varianten unterscheiden sich vom Standard ausschließlich in `hip/llama-server.exe`, `START_HIER.txt` und `portable-manifest.json`. Der normale Profilstarter wurde zur Vorwahl genau einer Option ergänzt. `q4r-pathfix.exe`, Profil, Laufzeit, alle DLLs, Kernelpakete und Lizenzen bleiben bytegleich. Die Herkunftsdateien zu Test26, Test42 und Test43 beschreiben die jeweiligen historischen Stufen. Die Auswahl der Varianten steht im Feld `variant` des aktuellen Manifests. Die Prüfsumme `launcher_cpp` bezieht sich auf den Windows-Checkout mit CRLF, die beiden `launcher_parents` auf die mit LF normalisierten Originalquellen.

[Build-Artefakte](../verification/analysis62/artifacts.json) · [Acht DLLs](../verification/analysis62/native.json) · [Archivabgleich](../verification/analysis62/package.json) · [Varianten und Ablauf](../verification/analysis62/variants.json) · [Prüfstatus](STATUS.md)

## Test61 · Windows x64 für Unsloth Studio

[Studio-Archiv](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392427/artifacts/17502908145) · [Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50947392427) · [Quellstand](https://github.com/Griggelor/Qwen4-Rulith/tree/fc32449e89b571897d2ba8a929ae02c1f3b5efa9) · [Archivprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50953210281) · [13 Originalpakete](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50953210279) · [Anwendung](BUILD61.md)

GitHub nennt als Ablaufdatum 21.01.2027 um 03:19 Uhr MEZ. Angemeldet herunterladen, beide ZIP-Ebenen in ein neues Verzeichnis entpacken. In Studio `hip` auswählen und den Ordner `.kpack` direkt daneben lassen. Alle Laufzeitdateien gehören zusammen. Modelle und Drafter bleiben separat. Die bestehende Installation kann für Rückvergleiche unverändert bleiben.

| Archiv | Bytes | SHA-256 |
| --- | ---: | --- |
| GitHub-Archiv | 150128830 | `2323d25a1f27f058839ba80177c9920f3261e4042ca0bf5a2f1c8e5b0c718548` |
| `Qwen4-Rulith_Portable_gfx1151_Test61-Studio.zip` | 150128622 | `808fb6a21f42dfb0f8f0427c02010579de8324d944ecd373ae4a32d25ba85cbe` |

[Artefakt-IDs](../verification/analysis61/artifacts.json) · [Acht native DLLs](../verification/analysis61/native.json) · [Datei- und Importprüfung](../verification/analysis61/package.json) · [Prüfstatus](STATUS.md)

Das innere Archiv enthält 335 Dateien einschließlich Manifest, Laufzeit, Kernelpaketen, Lizenztexten und Herkunftsnachweisen. Das Manifest entsteht vor dem nachgelagerten Windows-Starttest. Maßgeblich für dessen Ergebnis sind die verlinkten Windows-Läufe. Die [Test61-Feldläufe](FIELD61.md) belegen den Einsatz mit drei realen Modellen auf der 8060S. Die [Originalkontrollen](FIELD61B.md) und die [Test62-Planung](PLAN62.md) ändern kein Paket. GPU-Parität, vollständige Werkzeugkette und gepaarte Leistungsversuche bleiben offen.

## Test60 · Windows x64 für Unsloth Studio

[Studio-Archiv](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069462/artifacts/17495895894) · [Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50929069462) · [Quellstand](https://github.com/Griggelor/Qwen4-Rulith/tree/50b2b7cdaf1ca51e83328af2f5f8dbbb7cb31d1e) · [Archivprüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50935722719) · [Zwölf Versionen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50935722696) · [Anwendung](BUILD60.md)

GitHub nennt als Ablaufdatum 21.01.2027 um 01:28 Uhr MEZ. Angemeldet herunterladen, beide ZIP-Ebenen in ein neues Verzeichnis entpacken und in Studio `hip` auswählen. `.kpack` bleibt direkt daneben. Modelle, Projektor und Drafter bleiben separat. Die bestehende Installation kann unverändert für den Rückvergleich verwendet werden.

| Archiv | Bytes | SHA-256 |
| --- | ---: | --- |
| GitHub-Archiv | 150100593 | `24381ac2b0ed5844aacbadd83b0bbf9eee98c75cd78ac0e69d80d7e218c23531` |
| `Qwen4-Rulith_Portable_gfx1151_Test60-Studio.zip` | 150100385 | `2de33410bbf7066b11598c75c806cea308f2ffe5d5e527ee387adc65eb648766` |

[Artefakt-IDs](../verification/analysis60/artifacts.json) · [Acht native DLLs](../verification/analysis60/native.json) · [Manifest und Importprüfung](../verification/analysis60/package.json) · [Prüfstatus](STATUS.md). Die neue Distribution enthält die bisherige Laufzeit mit beiden Kernelpaketen, Lizenztexten und Herkunftsnachweis. Experimentelles Paket mit [ersten Feldmessungen](FIELD60.md). Die kontrollierte GPU-Parität ist offen. [Bekannte Grenzen der Werkzeugausgabe](TOOLS61.md).

## Test59 · Windows x64 für Unsloth Studio

[Studio-Archiv](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874264991/artifacts/17473211172) · [Vollbau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874264991) · [Quellstand](https://github.com/Griggelor/Qwen4-Rulith/tree/87ce97c88191b11e1ff9f9b36cdf7aab7af29d23) · [Unabhängige Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50881135493) · [Paketbericht](../verification/analysis59/package.json) · [DLL-Hashes](../verification/analysis59/native.json) · [Anwendung](BUILD59.md)

Laut GitHub läuft das Artefakt am 20.01.2027 um 20:29 Uhr MEZ ab. Angemeldet herunterladen, das GitHub-Archiv und das enthaltene Studio-ZIP in ein neues Verzeichnis entpacken. In Studio `hip` wählen und `.kpack` daneben belassen. Enthalten sind Launcher, Laufzeit, beide Kernelpakete, Lizenzen und Herkunftsnachweise. Die Modelle bleiben separat.

| Archiv | Bytes | SHA-256 |
| --- | ---: | --- |
| GitHub-Archiv | 150078496 | `9bdb27946edaebd35d32f85faa6a78815780831c7088b7d8a439d118f68dff50` |
| `Qwen4-Rulith_Portable_gfx1151_Test59-Studio.zip` | 150078288 | `f6b3c57a914724a6445ec0a52b3d18eca41ef5621b66d7054e0f1f40b68e155e` |

Der unabhängige Download-Abgleich bestätigt 335 Einträge, 132 Quelldateien, alle acht neu gebauten Engine-DLLs, 23 x64-Dateien und 4.316 lokale Importsymbole. Die [erste Studio-Serie](FIELD59.md) bestätigt auf der 8060S auch die dynamische DXGI-Abfrage für das lokale Speicherbudget. [Artefakt und getrenntes Bauprotokoll](../verification/analysis59/artifacts.json) · [Elf Originalpakete im Vergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50881448888) · [Stand der Geräteabnahme](STATUS.md)

## Test58 · Windows x64 für Unsloth Studio

[Studio-Archiv](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218745/artifacts/17461365759) · [Vollbau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218745) · [Quellstand](https://github.com/Griggelor/Qwen4-Rulith/tree/c36e211082dcaf8df2368d62f2ec30fbced13fe8) · [Unabhängige Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50854558910) · [Paketbericht](../verification/analysis58/package.json) · [DLL-Hashes](../verification/analysis58/native.json) · [Anwendung](BUILD58.md)

Das GitHub-Artefakt läuft laut Metadaten am 20.01.2027 um 18:08 Uhr MEZ ab. Angemeldet herunterladen, beide ZIP-Ebenen in einen neuen Ordner entpacken und in Studio `hip` wählen. `.kpack` bleibt neben `hip`. Bestehende Engine-Ordner aufbewahren. Launcher, Laufzeit, beide Kernelpakete und Lizenznachweise sind enthalten. Modellgewichte bleiben separat.

| Archiv | Bytes | SHA-256 |
| --- | ---: | --- |
| GitHub-Archiv | 150075445 | `097c73c7ba9021594070c514dbb9a7ec908e9b4379288a8e778a9be7085bae1a` |
| `Qwen4-Rulith_Portable_gfx1151_Test58-Studio.zip` | 150075237 | `11842449e8d875dbc36ab65b246468941857bec24c22c21d36cb51586d50eee7` |

Die unabhängige Prüfung bestätigte 335 Einträge, 131 Quelldateien, alle acht neu gebauten Engine-DLLs, 23 x64-Dateien und 4305 lokale Importsymbole. Der gebaute Quellstand lautet `c36e211082dcaf8df2368d62f2ec30fbced13fe8`. [Artefakt und getrenntes Bauprotokoll](../verification/analysis58/artifacts.json) · [Zehn Originalpakete im Vergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50854889675) · [Offene Geräteabnahme](STATUS.md)

## Test57 · Windows x64 für Unsloth Studio

[Studio-Archiv](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826604971/artifacts/17450841573) · [Vollbau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826604971) · [Quellstand](https://github.com/Griggelor/Qwen4-Rulith/tree/41730bff88220a8923eda80484b6f950a3af3fc6) · [Unabhängige Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50831610005) · [Paketbericht](../verification/analysis57/package.json) · [DLL-Hashes](../verification/analysis57/native.json) · [Anwendung](BUILD57.md)

Das GitHub-Artefakt läuft laut Metadaten am 20.01.2027 um 16:13 Uhr MEZ ab. Beide ZIP-Ebenen in einen neuen Ordner entpacken. In Studio `hip` wählen und `.kpack` daneben lassen. Bisherige Engine-Ordner aufbewahren. Das Paket enthält den Studio-Launcher und die Laufzeit einschließlich der Lizenznachweise. Modelle sind separat vorhanden.

| Archiv | Bytes | SHA-256 |
| --- | ---: | --- |
| GitHub-Archiv | 150068303 | `90c0cbf50588863d2c045c5d24c7e1ce3a1e18ce0176ebb9691d9c500d4ff896` |
| `Qwen4-Rulith_Portable_gfx1151_Test57-Studio.zip` | 150068095 | `d2b6c1a63674f8c4d9df69900cf7e10ad595defaeb97f6678593b8f649374296` |

Unabhängig geprüft wurden 335 Einträge, 130 Quelldateien, acht native Engine-DLLs, 23 x64-Programme und Bibliotheken sowie 4300 lokale Importsymbole. Der Quellstand lautet `41730bff88220a8923eda80484b6f950a3af3fc6`.

[Neun Originalpakete im Vergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50832008729) · [Nachweise und Abgrenzung](BUILD57.md#auslieferung). Die reale Studio- und GPU-Abnahme steht aus.

## Test56 · Windows x64 für Unsloth Studio

[Studio-Archiv](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50815204342/artifacts/17446159992) · [Vollbau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50815204342) · [Quellstand](https://github.com/Griggelor/Qwen4-Rulith/tree/92ab1d00c156fae9d08646f9f8423a2457294693) · [Unabhängige Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826929884) · [Paketbericht](../verification/analysis56/package.json) · [DLL-Hashes](../verification/analysis56/native.json) · [Anwendung](BUILD56.md)

Das GitHub-Artefakt läuft laut Metadaten am 20.01.2027 um 15:26 Uhr MEZ ab. Dieser Stand dokumentiert die frühere Paarintegration vor der Korrektur des CPU-GDN-Pfads.

| Archiv | Bytes | SHA-256 |
| --- | ---: | --- |
| GitHub-Archiv | 150061113 | `a1cdbdafd2cdb6ee83fb1335eee36edb524c9e5e717fff6cfeefad3fdd9e95bb` |
| `Qwen4-Rulith_Portable_gfx1151_Test56-Studio.zip` | 150060905 | `9f80d0fbf9cdb876d3aae0a43d958b6378f9acde256c3c0aef288487fd9e39ad` |

Unabhängig geprüft wurden 335 Einträge, 128 Quelldateien, acht native Engine-DLLs, 23 x64-Programme und Bibliotheken sowie 4300 lokale Importsymbole. Der Quellstand lautet `92ab1d00c156fae9d08646f9f8423a2457294693`.

## Test55 · Windows x64 für Unsloth Studio

[Download](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50805586325/artifacts/17441606312) · [Vollbau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50805586325) · [Bau-Commit](https://github.com/Griggelor/Qwen4-Rulith/tree/5041f44c5adf268b127f7393306cf286d54f67c8) · [Paketbericht](../verification/analysis55/package.json) · [DLL-Hashes](../verification/analysis55/native.json) · [Vergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50810280763) · [Automatik und Grenzen](BUILD55.md)

Das GitHub-Artefakt läuft laut Metadaten am 20.01.2027, 14:22 Uhr MEZ ab. Zuerst das GitHub-Archiv und dann das enthaltene ZIP in einen neuen Ordner entpacken. In Studio den Unterordner `hip` als Custom Engine wählen. `.kpack` bleibt direkt daneben. Test54 getrennt behalten. Das Paket enthält weder Modellgewichte noch die Entwicklungswerkzeuge. Kein zusätzlicher lokaler Build oder automatischer Modell-Download.

| Archiv | Bytes | SHA-256 |
| --- | ---: | --- |
| GitHub-Archiv | 150052522 | `60dc74939d1ce656792b16a4300977b2eac5c43e10db83106bc49c3198cfdfda` |
| `Qwen4-Rulith_Portable_gfx1151_Test55-Studio.zip` | 150052314 | `f9fe9e6349cc6b436655f8bd894d4ab05f23338648da6143a74dc176b992782c` |

Der unabhängige Abgleich erfasste 335 Einträge, 126 Quellnachweise, acht neu gebaute Engine-Bibliotheken, 23 x64-Programme und Bibliotheken sowie 4296 lokal importierte Symbole. Laufzeit, Launcher, festgeschriebene Lizenzdateien und Herkunft sind geprüft. [Separates Bauprotokoll der acht Bibliotheken](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50805586325/artifacts/17440313833), äußere SHA-256 `eab937c53ad91ecbb949dd3af150811a29fa9ef02f524d6a139b43a638d556bc`. Für Studio genügt das oben verlinkte Paket. Die späteren Änderungen am Zweig betreffen Prüfnachweise und Dokumentation. Der [erste Studio-Feldtest](FIELD55.md) bestätigt alle drei Modellstarts. Bei Nano traten anschließend Tokenisierungsfehler auf. Die Geräteabnahme bleibt offen.

## Test54a und Test54b

[Windows-ZIP für Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766448048/artifacts/17425510678) · [Vollbau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766448048) · [Quellstand e003f1f4](https://github.com/Griggelor/Qwen4-Rulith/tree/e003f1f49c1c08744fdeb6dd11789a8c6714c52a) · [Paketbericht](../verification/analysis54/package.json) · [DLL-Hashes](../verification/analysis54/native.json) · [Schalter](TEST54.md) · [Vergleich von sechs Paketen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50772652598)

Ein gemeinsames experimentelles Paket für Windows x64 und gfx1151. Das GitHub-Artefakt läuft laut Metadaten am 20.01.2027 um 10:38 Uhr MEZ ab. Das äußere Archiv und danach das enthaltene ZIP in einen neuen Ordner entpacken. In Unsloth Studio den Ordner `hip` wählen. `.kpack` bleibt direkt daneben. Die installierte Engine getrennt halten. Für die Verwendung sind weder Skripte noch ein lokaler Build oder zusätzliche NPU-Software erforderlich.

| Archiv | Bytes | SHA-256 |
| --- | ---: | --- |
| GitHub-Archiv | 150024603 | `3b901c918118d4a03f48fc2884d860b9ab5028c6af1e8aa4692f8ea36797a3dd` |
| `Qwen4-Rulith_Portable_gfx1151_Test54-Studio.zip` | 150024395 | `b36d773b7b39ece764b62dbbf9ecbd949baeb53b160eaf39ef598b4869f4b68f` |

Der unabhängige Abgleich erfasste 335 Einträge, 120 Quellpins, acht neu gebaute Bibliotheken, die unveränderten Laufzeitdateien und Kernelpakete aus Test43, alle Manifest-Hashes, Lizenzen und 4.296 lokale Importverweise in 23 x64-PE-Dateien. Dynamisch nachgeladene Bibliotheken sind nur teilweise geprüft. Die neuen Nano-Pfade bleiben bis zur Messung auf der Zielhardware experimentell.

## Test53

[Windows-ZIP für Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50695712819/artifacts/17394985285) · [Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50695712819) · [Quellstand 972451c3](https://github.com/Griggelor/Qwen4-Rulith/tree/972451c3210324c97c670224f96e1f2aedffd75a) · [Prüfbericht](../verification/analysis53/package.json) · [Schalter](TEST53.md) · [Vergleich von fünf älteren und aktuellen Paketen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50696824391)

Das Entwicklungsartefakt enthält die vollständige Studio-Distribution. GitHub nennt als Ablaufdatum den 20.01.2027 um 00:47 Uhr MEZ. Den inneren ZIP-Inhalt zusammen entpacken und in Unsloth Studio den Ordner `hip` wählen. `.kpack` bleibt daneben. Die installierte Engine getrennt halten. Für die normale Nutzung ist keine zusätzliche NPU-Laufzeit erforderlich. Die Geräteabnahme steht aus.

| Archiv | Bytes | SHA-256 |
| --- | ---: | --- |
| GitHub-Archiv | 149974738 | `29f2c04393184ed69ef65a5ed275899fc1e46898ce58020408e3565c0dd85a5f` |
| `Qwen4-Rulith_Portable_gfx1151_Test53-Studio.zip` | 149974530 | `464dc5462f4902ed9b64edfffe4fedb7b0a1020bafc0224a5c912dc693a39619` |

Das Archiv enthält 335 Einträge. Alle 113 Quelldateien, die vier unveränderten Test44-GGML-Bibliotheken, die übrigen Test43-Laufzeitdateien, die Lizenz und die PE-Importe wurden unabhängig abgeglichen.

## Test52

[GitHub-Artefakt 17392788780](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50692224725/artifacts/17392788780) · [Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50692224725) · [Quellstand 1af8cb6e](https://github.com/Griggelor/Qwen4-Rulith/tree/1af8cb6e1db169e7ea60b1270f37dfd4051c50fd) · [Prüfbericht](../verification/analysis52/package.json) · [Schalter](TEST52.md) · [Vier Originalarchive im Vergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50693003382)

GitHub nennt als Ablaufdatum den 20.01.2027 um 00:09 Uhr MEZ. Das Entwicklungsartefakt enthält das vollständige Studio-ZIP. Die Geräteabnahme steht aus. Die vier neuen Optionen sind standardmäßig deaktiviert.

| Archiv | Bytes | SHA-256 |
| --- | ---: | --- |
| GitHub-Archiv | 149961320 | `6f653327f5e1ad8c7aa23bf24275c22796c13a7cbe473c97e9822af7d3aef016` |
| `Qwen4-Rulith_Portable_gfx1151_Test52-Studio.zip` | 149961112 | `4ff32413f4391437d16f7e345861282e8373cfe4d75f4a51f3dca888e141705d` |

Der unabhängige Vergleich nach dem Download prüfte 335 Einträge, 109 Quelldateien, 23 x64-PE-Dateien und 4294 lokale Importsymbole. Das zusätzliche Lizenzdokument betrifft die ONNX-C-API. Studio-Launcher, beide Kernelpakete und die vier GGML-Bibliotheken stimmen mit ihren festgeschriebenen Quellen überein. Das ZIP enthält keine isolierten Modellzulassungen, keine CPU-Testoption für die NPU und keinen zweiten DeepSeek-Server.

**Entwicklungsartefakte vor der Geräteabnahme.** Test46 und Test47 sind Quellstufen. Test50 und Test51 verwenden das unveränderte Test49-Paket. [Status](STATUS.md) · [Schalter](TEST48.md) · [Prüfverfahren](../verification/analysis49/README.md)

Jedes GitHub-Artefakt enthält genau ein portables ZIP mit `hip/`, `.kpack/`, Lizenzdateien und Herkunftsnachweis. Die Prüfungen von Test48 und Test49 erfassten je 334 Einträge, 23 x64-PE-Dateien, 4.283 lokale Importsymbole und 104 Quelldateien. Die vier GGML-DLLs stimmen bytegenau mit Test44 überein. Die Pakete enthalten keine synthetischen Modellfreigaben. Der Echtsystemtest ist zurückgestellt.

## Test49

[GitHub-Artefakt 17390464494](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50687365708/artifacts/17390464494) · [Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50687365708) · [Quellstand dba21012](https://github.com/Griggelor/Qwen4-Rulith/tree/dba210120ba305f3b16ab9e075fa8c339b55a17c) · [Prüfbericht](../verification/analysis49/package.json)

Von GitHub gemeldeter Ablauf am 19. Januar 2027 um 23:23 Uhr MEZ.

| Archiv | Bytes | SHA-256 |
| --- | ---: | --- |
| GitHub-Archiv | 149915985 | `46b9209becee8bee407d2927380cb4da6438cdcf9110b2ab6afa84022dfcd4c6` |
| `Qwen4-Rulith_Portable_gfx1151_Test49-Studio.zip` | 149915777 | `b538202b6b50e2c1ae3241d12e8121d6fa388397ac99f0ef720f84a1485fde19` |

## Test48

[GitHub-Artefakt 17391061322](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50686735265/artifacts/17391061322) · [Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50686735265) · [Quellstand 5c30c4d4](https://github.com/Griggelor/Qwen4-Rulith/tree/5c30c4d4e7a135ef840eb240d509ea85dc4350a6) · [Prüfbericht](../verification/analysis48/package.json)

Von GitHub gemeldeter Ablauf am 19. Januar 2027 um 23:20 Uhr MEZ.

| Archiv | Bytes | SHA-256 |
| --- | ---: | --- |
| GitHub-Archiv | 149913249 | `954d917308c90a919d5649250ab6f8eda230007b0428fcd26dcf78635b8bb2f3` |
| `Qwen4-Rulith_Portable_gfx1151_Test48-Studio.zip` | 149913041 | `b55d84c1734c5a924db4aff23a327dd48b23c569a42d978c4d7da50fbc871b37` |

## Vergleichsstand Test45 · Portables Windows-Paket für gfx1151

[**Komplettes Test45-Paket herunterladen**](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50683026769/artifacts/17389108693) · [Einrichtung und Modellwahl](TEST45.md) · [Windows-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50683026769) · [Bauweise](PORTABLE45.md)

Das äußere Archiv enthält genau ein inneres ZIP. Dieses in einen neuen Ordner entpacken und in Unsloth Studio den Unterordner `hip` auswählen. `.kpack` daneben belassen. Keine Installation oder Ergänzung aus anderen Paketen erforderlich. GitHub gibt als Ablaufdatum den 19. Januar 2027 um 22:44 Uhr MEZ an.

| Datei | Bytes | SHA-256 |
| --- | ---: | --- |
| GitHub-Artefakt 17389108693 | 149903706 | `76531e467c6fa0589955c1dab4f51ba2d62d3d2a240f646ab3b29354cfdf53f3` |
| `Qwen4-Rulith_Portable_gfx1151_Test45-Studio.zip` | 149903498 | `96c78e12ad9cd668029fa497ce41731dc92d9dc1b0bab6f7eab1a819be2dbd3b` |

Die separate [Downloadprüfung](../verification/analysis45/package.json) prüfte die beiden Archive, 334 Einträge im inneren ZIP, 100 Quelldateien, 23 x64-Dateien sowie 4283 lokal aufgelöste Imports. Der Server meldet `9de1ae4bbdbe1aaf3dbe87601fbc737f3489ff44`. Die Windows-Smoke-Tests erfolgten nach der Paketerstellung und sind separat im Workflow protokolliert. Reale Zielmodelle, Studio und Radeon sind offen.

## Frühere Pakete

[Test43 setup and checksums](TEST43.md) · [Independent download audit](../verification/analysis43/portable.py) PASS. Keep Test42 available for comparison.

[Test42 setup and checksums](TEST42.md) · [Independent audit](../verification/analysis42/portable.py) PASS. Preserve Test41 as a control.

[Test41 setup and checksums](TEST41.md) · [Download audit](../verification/analysis41/portable.py) PASS. One HIP engine and sibling kernel packs. Keep Test40 for rollback.

[Test40 checksums and scope](TEST40.md) · [Studio guide](TEST40_STUDIO.md) · [Archive audit](TEST40_PORTABLE.md). Keep [Test39](TEST39_STUDIO.md) for controlled comparisons and stock for device rollback.

| Build | Use | Evidence |
| --- | --- | --- |
| [Test43](TEST43.md) | **Muse and Nano memory, prefill and pauses, independent dictionary including Flash Next** · [Experimental ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50655402941/artifacts/17378391117) | [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50655402941), native CPU fixtures and independent archive verification PASS. Real device and Studio NOT_RUN. |
| [Test42](TEST42.md) | **Muse verification, adaptive DFlash and extended dictionary** · [Experimental ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50641818983/artifacts/17373624723) | [Final Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50641818983), synthetic CPU checks and independent download verification PASS. [First Studio results](TEST42_RESULTS.md) available. Controlled speed and parity checks pending. |
| [Test41](TEST41.md) | **Flash Next chat dictionary plus Muse and Nano** · [Experimental ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50633160230/artifacts/17370666349) | [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50633160230), synthetic CPU checks and independent download verification PASS. GPU and Studio results pending. |
| [Test40](TEST40_STUDIO.md) | **Muse and Nano, one HIP engine without ds41** · [Experimental ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676/artifacts/17365173963) | [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676), synthetic CPU tests and [download audit](TEST40_PORTABLE.md) PASS. Initial device timings available. |
| [Test39](TEST39_STUDIO.md) | **Muse DFlash-2 with chat suggestions, Nano timing reuse and prefill experiments** · [Experimental ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50563890630/artifacts/17339714578) | [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50563890630), [CPU tests, provenance and archive checks](TEST39.md). Device tests pending. |
| [Test38](TEST38_STUDIO.md) | **Muse DFlash-2 prefix projection, Nano Auto-MTP and extended chat prediction** · [Experimental ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50553874275/artifacts/17336557282) | [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50553874275), [CPU tests, provenance and 596 payloads](TEST38.md) verified. [First 8060S results](TEST38_RESULTS.md) confirm Muse prefix projection and Nano N4 admission. Matched comparisons remain open. |
| [Test37](TEST37_STUDIO.md) | **Muse DFlash-2 and Nano chat drafts** · [Experimental ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50528975269/artifacts/17326865356) | [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50528975269), [CPU tests and 594 payloads](TEST37.md) verified. [First Studio runs on the 8060S](TEST37_RESULTS.md) passed for Muse DFlash-2 and Nano Auto-MTP. N4 pending. |
| [Test36](TEST36_STUDIO.md) | **Muse Glimmer 1.5 + DFlash-2, Nano** · [Experimental ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50518349891/artifacts/17321593680) | [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50518349891), [CPU tests and 592 payloads](TEST36.md) verified. [Mixed DFlash-2 check](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50519612248) passed. Original models and device performance open. |
| [Test35](TEST35_STUDIO.md) | **Nano** · Muse INT4 blocked · [Studio ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50502375260/artifacts/17315602796) | [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50502375260), 590 payloads and [synthetic Nano and Muse target checks](TEST35.md) verified. |
| [Test34](TEST34_STUDIO.md) | **Nano HIP** · [Studio ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408655012/artifacts/17277195672) | [Revised Windows export](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408655012), 588 payloads and [paired Nano CPU](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50410181765) verified. [Nano Studio observations](TEST34_RESULTS.md) at physical batch 512 and [follow-up through 2,048](TEST34_AUTO_ANALYSIS.md). Wide controller inactive. |
| [Test33](TEST33_STUDIO.md) | **Nano, Flash-Next and Qwen4** · [Studio ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50359597993/artifacts/17254502598) | [Windows export](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50359597993), 586 payloads and [synthetic Nano CPU](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50360912859) verified. [Studio evidence](TEST33_RESULTS.md) includes two Nano prefill failures. |
| [Test32](TEST32_STUDIO.md) | **Qwen4 and Flash-Next** · [Studio ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50328877831/artifacts/17241880654) | [Windows export](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50328877831) and 583 payload hashes verified. [Studio observations](TEST32_RESULTS.md). Controlled qualification open. |
| [Test30](TEST30_STUDIO.md) | Control · [Studio ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50147979861/artifacts/17161111855) | Windows export and 580 payload hashes verified. Target GPU and Studio NOT_RUN. [Test29 rollback](TEST29_STUDIO.md). |
| [Test31](TEST31_STUDIO.md) | DeepSeek frozen. Retained for reproducibility. | Windows export and 581 payload hashes verified. Same `hip` and `.kpack` as Test30. [Studio observations](TEST31_RESULTS.md). |

Extract the GitHub ZIP and the inner portable ZIP into a fresh location. Keep `hip`, `.kpack` and `ds41` together. Choose **hip** in Unsloth Studio for Nano, Muse, Flash-Next or Qwen4. Keep the installed engine for rollback. The linked guides list both ZIP hashes and retention dates. Use only the revised Test34 archive when rolling back [Nano text](MISTRAL_NANO.md). Keep Test33 and stock for Nano and Test32 for Flash-Next and Qwen4.

<details>
<summary>Historical packaging instructions and verification records from earlier builds</summary>



**Checked current qualification checkpoint (2026-12-13).** [295/295 benchmark client tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49110512386) actual Windows job 151068942420 SUCCESS, seven new Test19 marker tests and previous clients PASS. [Profile derivative 49110276674](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49110276674) actual fixtures job 151068189255 SUCCESS, five tests: exact payload preservation, mandatory native smoke before archive, bad outer digest, unexpected/unsafe member and wrong engine commit rejected. Parent gate running. Corrected [native launcher 49109958307](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49109958307) both jobs SUCCESS; unchanged launcher also requalified [49110276594](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49110276594) SUCCESS because new packaging files shared its path trigger (small fixture rebuild, not HIP). All three former native predecessors now SUCCESS. [Test19 native 49106884807](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106884807) actual Windows staging, source cross-platform comparison and pinned SDK completed, HIP compile running at inspection; no engine export or complete Test19 ZIP yet. Portable 49108698707 and four profile variants 49110276674 gated on actual successful parent. First profile set deliberately limited to reference, reference-graphs-off, direct-scan-check, direct-scan; avoids shipping 21 unqualified profile archives. Existing Test18 and frozen Test19 engine source unchanged. No physical GPU, quality, speed or Studio compatibility claim; ranked actual key reuse remains open.

**Checked Test19 derivative and log intake (2026-12-13).** [Initial profile derivative 49110276674](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49110276674) host fixture PASS; exact canonical parent gate running. All previous correction-triggered native predecessors completed successfully; [Test19 native 49106884807](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106884807) now actual Windows HIP build. Canonical portable 49108698707 waits for successful native export. Added ordinary numeric Test19 log evidence parser: exact profile selection/graph flag, direct-scan geometry and planner/output checks, new mask/gather/rank/history/shadow markers, wide pair widths 5–8, bounded samples, invalid/mixed/diagnostic distinctions and production-phase rejection. No raw private lines, no activation from selection alone, no physical cache-hit or speed claim. Client tests pending. No new engine build or profile/default change; actual GPU/Studio still NOT_RUN.

**Checked launcher and complete profile packaging preparation (2026-12-13).** [Corrected launcher 49109958307](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49109958307) both jobs SUCCESS: 21 profiles/22 managed flags, MSVC 19.44.35230.0 actual native build, 3 native process-test methods including argument transport, conflict rejection and parent-kill child lifetime. [Test19 native 49106884807](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106884807) predecessor gate SUCCESS; actual Windows HIP build now running. New [profile derivative workflow](../.github/workflows/test19-profile-packs.yml) pins exact corrected launcher source and compiler and canonical Test19 portable run 49108698707; obtains actual parent ID/hash/bytes after its success, validates every original payload, preserves all DLL/kpack/license bytes and exact PathFix child, then checks each derivative with PE, hostile-path actual version smoke and 50 synthetic-header cases. First four complete variants: reference, reference-graphs-off, direct-scan-check, direct-scan. Additional original project wrapper static MSVC Release /MT provenance and Microsoft deployment/licensing references retained (not separate legal clearance). Source/host fixture CI pending; actual parent, package, physical GPU and Studio launch/cancel NOT_RUN. No historical artifact change, no global settings/user scripts.

**Graph environment correctness:** pinned upstream `ggml/src/ggml-cuda/common.cuh` `is_enabled()` disables graphs when `getenv("GGML_CUDA_DISABLE_GRAPHS") != nullptr`, even value `0`. Normal launcher profiles now require absence, graph-off profiles accept absence or exact `1` only. Native fixture adds both `0` conflicts and explicit matching `1`. First launcher CI [49109834183](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49109834183) Linux policy and actual native C++ build PASS at inspection, native process tests pending. No base engine or package change.

**Script-free Test19 profile work (2026-12-13).** [Separate native profile wrapper](../research/test19_profiles/) implements 21 allowlisted isolated profiles, explicit conflict checks, process-only settings, unchanged PathFix child/argv/stdout and atomic Windows job assignment with kill-on-close. Actual Windows fake-child CI and Linux policy tests pending; no engine/profile ZIP yet, no claim of Studio compatibility or real activation. Requires actual Test19 portable export and a separate pinned derivative audit. Frozen Test19 and Test18 unchanged. Ranked-shadow successor [49109250121](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49109250121) complete host/actual memory and graph compile SUCCESS; actual device key reuse remains unimplemented.

**Ranked-shadow source qualification:** [49109072738](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49109072738) actual host job 151064398079 SUCCESS, 15 lifecycle scenarios, exact source/inverse and actual memory/model library compilation PASS (pre-atomic observation-counter correction). [Successor 49109250121](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49109250121) host lifecycle PASS, actual compile running at inspection. No actual GPU key reuse or native Test19 changes. Test19 export/portable gates remain separate.

**Checked checkpoint (2026-12-13).** [Corrected follow-up 49106080177](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106080177) complete native Windows HIP SUCCESS, no export. [Test19 native 49106884807](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106884807) source/actual server compile SUCCESS; still gated on older verify run 49106080160. [Portable 49108698707](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49108698707) 44 fixtures PASS and exact export gate running. [Ranked shadow 49109072738](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49109072738) lifecycle host fixture PASS; actual memory/graph compile in progress at inspection. Atomic bounded observation counter correction in successor commit, no native build. [Test19 physical qualification](TEST19_PHYSICAL_QUALIFICATION.md) defines isolated switches and matched checks; script-free preselected activation path still not established. All experiments remain OFF by default, no new portable artifact or physical GPU/throughput claim. Test18 preserved.

**Checked Test19 portable and next cache step (2026-12-13).** Corrected portable [49108698707](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49108698707) syntax/44 fixture tests SUCCESS, native export gate running; generic Linux/Windows policy fixtures [49108698734](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49108698734) SUCCESS. [Ranked cache shadow](../research/ranked_cache_shadow/) separately stages actual engine lifecycle/write-index and block-membership observation, exact source/inverse checked; host/actual graph compilation pending. Default OFF, no real device key reuse; submitted is not GPU completion. Frozen Test19 source/manifest/portable run unaffected. No new GPU/speed/quality evidence; actual ranked cache remains open.

**Portable fixture correction (2026-12-13).** [49108577316](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49108577316) and generic policy [49108577214](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49108577214) refused a generated Python syntax error in the extended embedded-profile probe call, before any engine download/package. Remove accidental trailing positional `Test19` argument, retain all inherited profile gates; add explicit missing-PathFix rejection for Test19, avoid duplicate imported fixture discovery, run Python syntax gate and retrigger portable CI. No native source/engine pin change, no audit relaxation.

**Test19 portable preparation (2026-12-13).** [Exact native candidate 49106884807](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106884807) actual source-host/server compile SUCCESS; Linux final source SHA256 `7eb245b4421a912d641b55617b5ba9ad1e3e865f5acfd70094d22e6ea35d5749` (34 modified/new files, source commit `260facc7f5271e2abfcf2984981c7c609af989d3`). Corrected Gather host/source/graph [49106633698](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106633698) SUCCESS; corrected MTP2 native [49106080159](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106080159) SUCCESS. Added [Test19 portable workflow](../.github/workflows/windows-test19-portable.yml) with checked source pin, actual successful export provenance and artifact ID/hash/size frozen from API and recorded in audit (no fabricated artifact pin), independent reconstruction of extended export policy from immutable historical review, full existing PathFix/OpenMP/PE/native 50-case profile/ZIP gates. Fixtures and native packaging pending; native Test19 still gated on predecessor builds. No GPU result, no new portable artifact yet. All new experiments default OFF; initial Test19 package is a diagnostic baseline, not a speed claim. Preserve Test18, no operator setup scripts.

**Test19 candidate checkpoint (2026-12-13).** [Initial verify bundle 49101264458](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49101264458) complete Windows HIP SUCCESS. Header LF/CRLF fix `b46e8e4` accepted Windows exact source stage in [49106080177](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106080177); native build still running at inspection. [IndexShare gather](../research/mtp_share_gather/) now actual default-off graph/backend integration, first source CI failed on pre-trace fattn pin, corrected in `a0c326e`. [49106633698](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106633698) complete SUCCESS: 128 selection cases, 35 geometry/admission cases, 8 exceptional-mask fallback cases, exact source/inverse, actual Qwen4 graph compilation. HIP device and quality NOT_RUN. Requires graphs disabled and host status sync; no speedup claimed. [Test19 engine candidate](../research/test19_candidate/) builds final source inventory on Linux and compares exact Windows source bytes before and after compilation, then uses unchanged dependency/license fingerprint gate and limited engine-only export. First workflow definition had malformed Windows block; fixed `260facc`. [49106884807](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106884807) running source-host at inspection; native gated on four existing runs. No new portable artifact; Test18 unchanged. Ranked cache with retained images remains unimplemented; no physical GPU or performance claim.

**Actual MTP Share gather research (2026-12-13).** [Separate candidate](../research/mtp_share_gather/) adds opt-in single-query F16 IndexShare gather with GPU sort/dedup/visibility and original masked fallback. Conservative host status synchronization, graphs disabled, optional original-kernel numeric comparison returns original output. Exact source anchors/reverse checked; host/actual graph CI pending. No native compile or achieved device parity/speed/quality; original dense mask remains, all opt-ins OFF. Corrected follow-up CI 49106080177 launched; the shared staging fix unintentionally also triggered older runs 49106080159/49106080160. No cancellation action available in current GitHub connector. No new portable package; preserve Test18.

**Native qualification correction (2026-12-13).** [Verify bundle 49101264458](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49101264458) both jobs SUCCESS including full Windows HIP. [Followup 49103403993](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49103403993) Linux actual server-context compile SUCCESS; Windows job 151048620791 failed before SDK/build at exact `src/q4r_rank_order.hpp` SHA256 pin (expected `58f2885a...`). The staging scripts copied checkout-dependent header bytes; CRLF is the inferred cause. Normalize only the three newly introduced research headers at staging, set LF checkout attributes for those directories; keep exact original SHA256/Git blob gates and existing historical CRLF instrumentation policy. New native qualification retriggered. No source/kernel behavior change, no GPU performance/parity or portable package. Test18 preserved.

**Checked qualification checkpoint (2026-12-13).** [Mask tile/rearm 49103119783](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49103119783), actual job 151045550645 SUCCESS and log inspected: 45 differential raw-mask cases, 6 negative cache cases, exact full staging and real changed memory/model library compilation PASS. Staged top-k-mask.cu SHA256 `e4337ef1c78e9544b21fb92308f66b582f6842d7c46691432aa742926aec6fe0`, llama-memory-hybrid-idx.cpp `6ed31485741c04c04b40e21e8265ec64589f456980789cde947761c35a7ef7e0`. [Latest consolidated follow-up 49103403993](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49103403993) at `d5b361f`: exact source/host step PASS, actual server-context CPU compilation running at inspection; Windows is gated on successful exact predecessor 49101264458 (still building). Includes original-native mask comparison and pure MTP vision-history opt-in. No HIP parity, model quality, timing or portable artifact yet. Ranked cache while images remain and mask-preserving gather not implemented. Existing Test18 ZIP unchanged.

**Further verify composition (2026-12-13).** [Follow-up](../research/verify_followup/) adds a real native original-vs-tiled mask byte comparison (explicit diagnostic flag, graphs disabled) and separately opt-in pure embedded MTP vision-history copy elimination, including sampled requests. Actual implementation inventory guard; no changed sampling or multimodal processing. Exact source anchors/reverse verified; full host server compile and native CI pending, with bounded predecessor gate to avoid parallel native builds. Mask/rearm host differential tests and exact full staging SUCCESS in [49103119783](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49103119783); CPU library build pending at inspection. No integrated ranked-image cache or gather yet, no portable export, no achieved device parity or throughput. Preserve Test18.

**Further actual engine candidates (2026-12-13).** [Mask tile and cache rearm](../research/mask_tile_rearm/) implements default-off multi-CTA plain selected-cell mask and conservative scalar cache reclassification after major tail removal. Exact source anchors/reverse checked; host/CPU library CI pending. Actual image/gap ranked key reuse and gather remain open. [Full verify 49102301312](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49102301312) host actual server-context/model/common compilation SUCCESS, Windows skipped because exact predecessor [49101264458](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49101264458) was still running. No physical GPU/quality/speedup or package proof. Preserve Test18.

**2026-12-13:** [Full verify research staging](../research/verify_full/) now includes CPU-bitwise-qualified no-cache pool views and source-host-qualified greedy vision cap. Previous verify native in progress; full build gated on predecessor. All new code default OFF, no new portable package; exact Test18 unchanged.

**2026-12-13:** [Greedy vision-adapt source research](../research/vision_adapt/) default OFF, no native build/package yet; Test18 unchanged.

**2026-12-13:** [Further QSA research](../research/qsa_ranked_reuse/) remains default-off, host qualification pending; no new portable package. Existing verify bundle native qualification in progress; Test18 exact archive unchanged.

**2026-12-13 verify bundle:** Previous MTP2/R1 full native build SUCCESS; [consolidated default-off research](../research/verify_bundle/) source/native CI pending. No new portable package, exact Test18 artifact unchanged. Physical qualification still incomplete.

**2026-12-13:** [First physical MTP2 observation](TEST18_MTP2_ECHTSYSTEM_2026-12-13.md) recorded; actual cold/append with 126–135.5K and images observed. Full physical acceptance, matched AR/200K/restore and quality remain open. No new portable build or changed Test18 artifact identity. [Research candidates](../research/mtp2_cycle/) default OFF, native qualification pending.

**Preserved exact inner Test18 ZIP:** [48967657965/artifact 16613663548](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48967657965/artifacts/16613663548), outer 149582117 bytes SHA256 `8d1ab734716dd9f5f689833539f6bb99b7db447a50f50e443eb2a637c1d596c6`, expires 2027-01-11T11:18:45Z; inner exactly identical to original below (149581923 bytes, same SHA256). Original provenance and qualification unchanged. [Independent audit PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48968246171): all 292 payload files, 415014461 bytes uncompressed, exact embedded manifest and original audit bytes. No Windows engine execution in this check. No new engine or release.

**Exact current Test18 archive preservation gate prepared (2026-12-12):** Original [48810593582/artifact 16535602272](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48810593582/artifacts/16535602272) API still available; exact outer 149582117 bytes SHA256 `4549a53d85957a10fe89d9352a59e0858df80f89db0a0fc5eadb3ad760ae060e`, inner 149581923 bytes `6097b0fed6ccd376e5c72ea202c939e9f6de6732fe5ca1e5dee0507a420f2005`. Separate [exact preservation workflow](../.github/workflows/test18-preserve.yml) binds original successful run, workflow, branch, repository, head and artifact identity; bounded byte verification of both wrappers, single expected regular member, exclusive copy, mutation detection and three negative fixture methods. Reuses Test16 approach without modifying historical helpers/pins. CI pending; no new archive ID or changed portable pointer until actual success. No engine rebuild or release. [GDN redundant native check 48964017265](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48964017265) both jobs SUCCESS, actual native 150599550676 log compile PASS physical_gpu=NOT_RUN, artifact 16612551173 46195 bytes API SHA256 `e83df2f969c29fbd0e7af5c2dd51c5c3dc457d615b8c8c3aefcb8c139efc07f4` expires 2026-12-19T10:38:21Z. Current 281 client PASS, physical gates NOT_RUN. Test18 unchanged.

[Complete Test18 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48810593582/artifacts/16535602272), [portable CI](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48810593582) PASS. Outer SHA-256 `4549a53d85957a10fe89d9352a59e0858df80f89db0a0fc5eadb3ad760ae060e`, 149582117 bytes, expires 2027-01-10 15:13:18 UTC. Inner `Qwen4-Rulith_Portable_gfx1151_Test18.zip` SHA-256 `6097b0fed6ccd376e5c72ea202c939e9f6de6732fe5ca1e5dee0507a420f2005`, 149581923 bytes. [Audit](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48810593582/artifacts/16536027052), [native build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48802853283) PASS. Source 2445082d5d181e6f42ff2c6f2b5732c04a5415fc; engine-only 16532979855, SHA256 `ea4566c0095e4a886cacac0ddd92ae5b972f5bb26a8d38147c80fb54cf8fe62d`, 41055175 bytes; exact packaging checkout 962c605d594ac82ec754b5964d4e8d80a07c073c; workflow commit 5452220a14912f0e4afd2c32b8f03c035ba3cf6c. 38 portable fixture tests and mandatory actual native PathFix/PE/version/header/ZIP checks PASS; corrected client suite 205/205 PASS.

Extract both ZIP layers into a separate directory and select the inner `hip/` in Unsloth Studio; preserve sibling `.kpack/`. No additional installation or scripts. Contains the QSA restore fix, explicit embedded MTP profile admission and role-aware QSA route diagnostics. Top-K remains experimental default OFF. GPU parity, real model loading, restore replay, throughput and multi-hour Studio validation NOT_RUN. Preserve original backend, Test16 and Test17 as independent references. This is a diagnostic package, not a stable release. No research executable or new model payload.

---

# Test18 preparation — 2026-12-11

No Test18 ZIP or engine pin yet. Test18 policy, runtime ID and eleven additional native embedded MTP header-probe scenarios are prepared. Native role-aware QSA build and expanded fixtures must pass before packaging. The exact original PathFix parent has been preserved by [CI PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48801448984): [wrapper artifact 16529343338](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48801448984/artifacts/16529343338), SHA-256 `3d9fd832be4957af45d070f46e832813dfc65cf28f4a8c92ed8524ffd847cde7`, 148083747 bytes, expires 2027-01-10 14:21:40 UTC. Historical Test16/17 package workflows verify and extract the original exact parent bytes; historical full repackage NOT_RUN. Retention is temporary, not permanent archival. Existing complete ZIPs are unchanged. See [ledger](REVIEW_REMEDIATION_2026-12-11.md).

---

# Test17 portable QSA diagnostics (2026-12-11)

[Complete Test17 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48789152371/artifacts/16524975585), [Windows portable qualification](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48789152371) PASS at 76c41a6d00b1199fd16d6ee691a573681b9d410d. Outer SHA-256 `bbbe227c58185423b7ec0b5307a6585f1efc866109096a1a97d736e016a1bda7`, 149579048 bytes, expires 2027-01-10 13:11:30 UTC (14:11 CET). Inner `Qwen4-Rulith_Portable_gfx1151_Test17.zip` SHA-256 `f89b8bb8a51baabe83a99851d970fc2172096aa5ec4eb0217b52d0cf1162949a`, 149578854 bytes. [Audit](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48789152371/artifacts/16525031349). Native Windows HIP build [48784860141](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48784860141) PASS; all 38 portable fixture tests and the mandatory PathFix/PE/runtime/profile/ZIP checks passed. Physical GPU/Unsloth validation NOT_RUN.

Extract both ZIP layers into a separate directory and select the inner `hip/` in Unsloth Studio with `.kpack/` beside it. [QSA logging](QSA_DIAGNOSTICS.md#bounded-qsa-route-logging) is on in ordinary logs. [Test16](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48635296128/artifacts/16450289031) remains separately available. No additional launcher, settings or scripts for the log markers.

---

# Test16 diagnostic availability (2026-12-10)

[Current byte-identical Test16 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48635296128/artifacts/16450289031) expires 2027-01-09 20:03:04 UTC; outer SHA256 `563ca237602649f4b2f08cc61c54ab2be3efd485ae74c417453ac5aacab21be5`, 149577992 bytes; inner SHA256 `5d92aab1d5ab7bae2b30a418ae624e267338289a66140c17b8947337e2514979`, 149577798 bytes. Original portable CI [48410036181](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181) remains the canonical qualification. Preservation [48635296128](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48635296128) PASS; no rebuild, no engine/runtime change or new release.

Actual preservation job 149469889658, source provenance and original archive hash/size plus exact inner verification PASS, new artifact 16450289031 metadata confirmed. No local independent download or physical GPU execution. Three copy fixtures PASS; policy CI [48635295778](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48635295778) both jobs PASS, 38 portable fixtures on each platform.

Exact original portable run 48410036181 / artifact 16335954499 remains canonical. Its required PathFix parent 16293656468 expires 2026-12-16 14:00:54 UTC; exact engine export 16335518310 expires 2026-12-16 21:20:26 UTC; original complete ZIP expires 2026-12-16 21:38:16 UTC. All three available at inspection. A repackage after the first parent expires cannot simply reuse the historical workflow. Preserve existing exact complete inner ZIP rather than rebuild or change pins. Separate `test16-preserve.yml` verifies original successful run provenance, original outer size/hash and exact sole member, inner size/hash and unchanged source, then uploads only that already-qualified inner ZIP with 30-day requested retention. New outer archive identity is distinct and must be recorded from actual CI metadata. No release tag, no new native binaries, no new runtime components, no change of existing immutable version pins, no physical GPU claim. No automatic recurring re-export; if original unavailable, fail closed. Actual CI completed successfully; see current artifact above.

# Test16 complete diagnostic candidate

**Test16 native and complete portable CI PASS (2026-12-09), physical GPU/Unsloth NOT_RUN.** Native [48403709478](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48403709478), exact source d221daaaef1b059f027254f03c26a7182f1d3cfb, engine artifact 16335518310 SHA256 `8ec4c4cf0aaa597038b9ea4e5583fa478759f584b941a5b69b3f8ee177f2272e`, exact pin b396f417bfd34f26996d9944d109a79cdce15d14. [Portable qualification 48410036181](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181) both jobs PASS, including mandatory actual native header/profile probes, runtime/PE/PathFix/ZIP gates. [Complete ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181/artifacts/16335954499) outer 149577992 bytes SHA256 `020ebc4d04dd59ff27845d73f337d234d62e9c26f6594827712f65b5e7414543`, expires 2026-12-16 21:38:16 UTC. Inner ZIP 149577798 bytes SHA256 `5d92aab1d5ab7bae2b30a418ae624e267338289a66140c17b8947337e2514979`. [Audit](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181/artifacts/16338376286) 19527 bytes SHA256 `89369968ed55c529791d2ebaa8ad1eaaca767e24e6a2411af121b244cc13b774`, expires 2027-03-09 21:31:09 UTC. Verified CI logs and API metadata; no independent binary download or physical GPU execution. [Test15 rollback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16336023470).

Use the newest complete package, not raw engine or research archives. Extract the entire ZIP including hip/ and sibling .kpack/, select hip in existing Unsloth Studio; preserve original engine independently. No operator script/SDK/install. Same model/head/KV/settings and existing procedure below; no actual requantization, experimental Top-K default off. Developer benchmark evidence is maintained in [STATUS](STATUS.md); offline client updates do not alter this immutable package. No intermediate operator test requested. Prior versions in the following historical instructions are superseded by Test16 for the newest-candidate run.

---

All entries below are historical snapshots, not current instructions. The Test16 package above supersedes earlier pending or older portable candidates.


# Test16 qualification checkpoint

Native build PASS, exact immutable pin b396f417bfd34f26996d9944d109a79cdce15d14. [Portable run 48410036181](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181) pending. Latest complete [Test15 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16336023470). Full provenance, PE, runtime, PathFix, 39 native synthetic header probes and ZIP gates remain mandatory. No native changes after pin. No research files in package. See STATUS.

---

# Test16 packaging checkpoint — Test15 complete

[Latest complete Test15 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16336023470), both native and portable CI PASS; exact digests and audit in [STATUS](STATUS.md) and [Test15 archived checkpoint](https://github.com/Griggelor/Qwen4-Rulith/blob/test15-lowbit-reuse/docs/STATUS.md). [Test14 independent rollback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340/artifacts/16333030553). Test16 native pending; no raw engine/research delivery. Keep 39 actual native header profile probe cases and exact mandatory PathFix/dependency/PE/ZIP gates. No model requantization, no user script or SDK.

---

# Test16 packaging checkpoint

**Latest complete portable remains [Test14 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340/artifacts/16333030553)**, native/portable CI PASS; expiry 2026-12-16 20:24:05 UTC. [Exact Test14 provenance](https://github.com/Griggelor/Qwen4-Rulith/blob/test14-integer-reuse/docs/STATUS.md); [Test13 fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306/artifacts/16317600735). Actual GPU, Unsloth stability and 200K throughput NOT_RUN. No intermediate operator test requested.

Native Test15/16 builds pending. Separate Test16 workflow and immutable-pin policy prepared, 35 host fixtures/platform PASS. 39 actual native header profile probes inherited from Test15, mandatory exact PathFix, PE/dependency/inventory/CRC checks. Top-k experiment default off; no extra profile default or new runtime dependency. Do not deliver a raw engine or research ZIP. Prior notes historical.

---

# Test15 portable checkpoint

**Latest complete portable: [Test14 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340/artifacts/16333030553)**, both native and portable CI PASS, 35 actual native synthetic header probes, exact PathFix/runtime/PE/ZIP gates. Native run 48380175313, engine source 40864cdff352c15a3df479fbf05ed9bd9d60e668, exact pin 4f7f26b79db681edc561eecb083f235588019238. Outer ZIP 149512253 bytes SHA256 `dddfeaafcbdae11d77d6976ded609e858fbe320370ec1e6d54b0c4ab6ee25aef`, expires 2026-12-16 20:24:05 UTC. Inner ZIP 149512059 bytes SHA256 `4e6afe1888844e665919f412b9a2a3738c8ffff3e46ab974d267f33edddb7f2b`. [Full archived Test14 provenance](https://github.com/Griggelor/Qwen4-Rulith/blob/test14-integer-reuse/docs/STATUS.md). [Test13 fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306/artifacts/16317600735). No real GPU results or independent download.

Test15 native 48398084144 pending, no Test15 ZIP. Dedicated workflow prepared; exact successful pin required, 39 actual native synthetic header probes and all PathFix/runtime/PE/ZIP checks mandatory. Host portable 34 each platform PASS. No research artifact in portable. Prior notes historical.

---

# Test14 portable checkpoint

Independent windows-test14-portable workflow prepared; 35 actual native probes including exact new default/override checks. Host policy 48381165368 PASS (32 fixtures/platform). Full cumulative native export 48380175313 pending; pin exact successful artifact ID/digest with matching reviewed source lock and policy before packaging. No Test14 ZIP yet. Test13 remains latest complete delivery below. Research executable never belongs in the user ZIP.

---

# Current portable checkpoint — Test13, 2026-12-09

**Test13 complete portable candidate [download](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306/artifacts/16317600735)**, native [48359672488](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48359672488) and portable [48369541306](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306) PASS. 31 actual native synthetic header/CLI/profile probes (including positive MTP/DFlash), exact PathFix, runtime, PE, hostile-path startup, ZIP inventory, CRC and each manifested file hash verified. Test12 complete independent [fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369503962/artifacts/16316882973), native 48356615465 and portable 48369503962 PASS incl. 28 native probes. Exact inner/outer checksums, sizes, expiry and audit links in [STATUS](STATUS.md). No independent binary download this continuation; actual CI checks and API metadata inspected. GPU/Unsloth hardware test NOT_RUN. Test10/11 failed native MTP header probe and must not be used. Unpack both layers, keep sibling .kpack, select hip, no installer or scripts. See [ECHTSYSTEM_TEST](ECHTSYSTEM_TEST.md).

---

# Current portable checkpoint — Test13, 2026-12-09

Read [STATUS](STATUS.md). Test12 corrected native run 48356615465 and Test13 native 48359672488 currently compiling; source gates PASS. Both exact pins pending actual full export. Test13 independent workflow windows-test13-portable.yml, exact immutable artifact ID+digest and matching reviewed policy/lock; 31 native synthetic GGUF probes incl. prior Test12 CLI normalization and new pair overrides, mandatory same exact PathFix, PE/startup/ZIP gates. No Test13 ZIP. Test10/11 packaging failed native MTP profile admission; preserve those failures. Latest complete Test09, operator-confirmed Test02-PathFix rollback. No intermediate operator test, no scripts/installation, extract both layers and select hip with sibling .kpack. Older entries below historical.

---

# Portable HIP test packages

## Current delivery — Test12, 2026-12-09

Test10 and Test11 native builds PASS, exact engine-only pins committed, but native MTP header probe FAIL in both portable workflows, no operator ZIP. Preserve those results. Test12 corrected CLI normalization and new runtime defaults; new exact Test12 workflow requires latest corrected native build 48356615465 success, then version-specific artifact pin and mandatory native header/CLI/PathFix checks. Host/portable fixture CI 48356878948 PASS (28 per platform); native 28-case probe and full portable ZIP NOT_RUN. Latest complete Test09; see STATUS. No installation or scripts on user system. Older entries below are historical.

## Current delivery — 2026-12-09

See [STATUS](STATUS.md) for live checkpoint; historical observations below are not current state. Test09 latest complete [artifact 16306304760](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48346359727/artifacts/16306304760). Test10/11 native builds pending at last check. Test11 workflow prepared at d196a83, requires exact native export pin, reviewed policy, mandatory exact PathFix and real native header profile probe including Q4R_MOE_DEFAULTS. Test10 probe retains its original contract. Linux/Windows policy fixtures [48350580003](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48350580003) PASS (26 each). No Test11 pin or ZIP until native export PASS and exact artifact identity available. No operator-side installation/scripts. Existing packages remain immutable and rollback-selectable. No GPU qualification claimed.

## Historical packaging record

User explicitly requires download, extract, select hip in Unsloth, load model. No local assembly, installation, Python, SDK, old runtime or user-side dependency checks. Prior Test01 raw candidate failed with missing hipblas.dll; user confirmed direct inclusion. Test01 must not be used as portable backend.

New independent workflow reuses exact verified artifact 16178029759 (no engine rebuild) and installs pinned TheRock SDK only in the CI workspace. Includes all 265 audited dependencies, except replaces Microsoft debug_nonredist libomp140.x86_64.dll with independently published conda-forge LLVM OpenMP 22.1.8 from the official package channel. The DLL and original package license are hash pinned, publisher metadata checked, PE x64 normal/delay import names/ordinals validated, no arbitrary DLL copies. Source for replacement: https://anaconda.org/conda-forge/llvm-openmp ; Apache-2.0 WITH LLVM-exception. Exact package, file, license pins cross-checked against independent existing project packaging reference and verified against publisher metadata in CI. Microsoft https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution permits ordinary CRT redist, not debug_nonredist. Standard VC143 CRT only. Actual audited ROCm wheel notice files retained in original evidence (MIT/BSD/Apache etc); additionally contemporaneous pinned MIT source notices for Origami, Tensile and kpack, plus HIP/CLR, LLVM/device libs reference texts from prior evidence. This covers the identified component set for limited portable diagnostic distribution; exact nightly source mapping and complete legal assurance not claimed. No proprietary AMD HIP SDK installer copied. GPU driver remains system prerequisite.

ZIP root hip/, .kpack/ sibling (rocBLAS/kpack relative lookup), licenses/, START_HIER.txt, portable-manifest.json. No compiler, runtime installer, package manager or setup script on target. Verify normal/delay imports and local exports, all staged SHA/size, version startup from unrelated cwd with minimal PATH and no SDK, archive contents/hash before upload. This does not establish GPU dynamic loads, OpenMP performance equivalence, or Unsloth integration. No performance changes. A failure prevents upload. Latest package must be downloaded only after CI passes; never call a pending artifact ready.

Current state: [CI 48092081636](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48092081636) active, portable fixtures and exact engine download passed; ROCm runtime fetch running at inspection. Full staging and PE checks subsequently passed; first smoke wrapper failed before executable launch (SystemRoot casing), fixed with regression fixture. New CI pending. No portable binary yet.

Correction run 48092667054 passed six fixtures but hit GitHub artifact storage ServerBusy/Egress before runtime assembly. Bounded download retries added, no change to file identity checks. No portable artifact yet.

## Test03 experimental portable pipeline
Separate branch only. Test02 remains available and immutable. Source engine run 48100199256 / commit b4acccb6a38526b258f1a8ab1533220b05b7894d is pinned in portable/test03-build.json. The new workflow waits for that exact successful build, then selects the single non-expired artifact with GitHub SHA-256, verifies the downloaded ZIP, safe exact inventory and manifest/contract identity, and repeats the reviewed engine export gate with all dependency, notice, patch and SDK fingerprints. It derives a separate ephemeral Test03 policy, preserving historical Test02 policy and OpenMP substitution. The existing assembly, PE normal/delay import checks, isolated startup smoke, archive CRC and per-file hashes remain required. No SDK, Python, setup script or old runtime on target. Candidate packaging remains blocked on source compile/export and full portable CI PASS; no GPU or Unsloth stability claim. The generated package guide labels Test03 experimental and explains rollback to Test02. No stable release tag.

- Corrected engine source build [48102399511](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48102399511) pinned to ef4df01 (no C++ difference from b4acccb; CRLF evidence correction and fail-fast gates only). Independent policy CI [48102399521](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48102399521) started. Portable Test03 pin now targets corrected engine run, not earlier 48100199256. Fixed5–7 added to benchmark tooling only, existing production automatic cap remains 4. Client CI pending. No new GPU claims.

## Test04 complete portable candidate preparation
New distinct workflow .github/workflows/windows-test04-portable.yml and portable/test04-build.json pin native run 48115446250 at exact engine source 1ab23456e27c46a96148edd5d340686577d4548c. Packaging uses the exact reviewed candidate export policy from that source (unchanged by client/fixture commits), rechecks run/repo/branch/workflow/commit, artifact digest and complete dependency/patch/notice fingerprints, then repeats the complete Windows runtime packaging and isolated version smoke. Version-aware candidate gate now rejects mismatched Test03/Test04 branch or arbitrary artifact/workflow; separate Test04 ZIP and audit name. Test03 branch/package untouched. No weights or external drafter files bundled, no install required. Standard MTP profile retained; DFlash2 optional, actual installed Unsloth DFlash2 selection not yet proven. Native/portable success and real GPU remain distinct; do not hand off until full candidate gates pass. Previous first fixture run 48115446236 failed because two edits matched profile extraction, corrected in 790cf0d; repeated policy CI 48115747273 PASS and benchmark CI 48115747528 PASS. This was fixture-only, not a bypass of native source/patch evidence.

## Test05 checkpoint — 2026-12-08
- Test04 independent latest engine [48115446250](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48115446250) PASS; complete portable [48116012482](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48116012482) PASS. Artifact [16193709693](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48116012482/artifacts/16193709693), outer Actions ZIP 148066551 bytes, SHA-256 e7adaff0be0f2f7d655dbc18a20e9b4aae62fdae5ec4e6b03805ff50560840cc, expiry 2026-12-15 17:41:32 UTC. Audit 16193924444 SHA-256 c8f1e0113bfb5f42729f9ff12e50faa41c6fd1fcdd98567a3fbd7c20191eb5cd. Hardware NOT_RUN. New DFlash fast paths remain optional. Test02 only hardware-confirmed baseline.
- Test05 client CI [48120222393](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48120222393) PASS. New optional DFlash2 feature-view batching 7474538; first client CI 48122806831 FAIL (over-escaped digit pattern only), corrected ffc6445; [48122954360](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48122954360) PASS, 60 tests. [48122806797](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48122806797) PASS: staging API one synchronization and five exact borrowed views using a test double. No HIP/GPU inference evidence.
- Dual-state coordinator c5a89d8, [48123183715](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48123183715) PASS: 71 owner/width/acceptance cases plus stale identity, rollback, failure and cache rebind scenarios using fake contexts. Native two-context ownership primitive 6297592, [48123667315](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48123667315) PASS incl. exact config-guard fixture, previous controller/state/helper fixtures, six patch tests, 11 portable tests per platform. This is not a two-model load test.
- Latest native Test05 [48123667620](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48123667620) IN_PROGRESS (job 147680760055), all raw spec / exact source / transformed-source hash checks PASS; SDK/build step active. Earlier scoped-QSA 48119773140 and feature batching 48122806953 also IN_PROGRESS. No Test05 portable yet. No real GPU measurements or speed claims.
- The server still rejects simultaneous MTP+DFlash flags. Native pair allocation helper is compiled as part of common only when the latest build succeeds; no server call, no actual allocation exercised. Next: two pure proposal drivers and concrete llama context adapters for independent KV trim/partial checkpoints + MTP pending state, target-authoritative commit/feature row handoff across accept/replay/cache restore/shift/cancel. Wire selector only after these invariants work. Maintain explicit local sidecar hashes and model quality; no auto-download, no hidden sampling changes. QSA scope and feature-batch optimizations default off; validate exact dispatch and long-context parity before promotion. Preserve Test04 independently. User wants consolidated major optimizations before next Echtsystem test.

## Test05 exact portable candidate — 2026-12-09

- Active development branch test05-qsa-dmtp. Native Test05 [48270919281](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48270919281), source f128eb474a12085cb809f30f42023eba1eb5ac69, completed PASS: exact patch/source checks, pinned HIP build, dependency/license evidence, no-model startup and gated engine-only export. Artifact [16269786233](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48270919281/artifacts/16269786233), SHA-256 d4160eb6611bee778255842b677f46e9d60625229ccb90d8465ffd3ded1912e8, 39,659,683 bytes, expires 2026-12-16 09:55:14 UTC. Artifact metadata and job steps checked; bytes not independently downloaded in this turn. Not operator delivery.
- Test05 portable pipeline added with exact engine run, branch, commit, artifact ID and digest pin, unchanged reviewed export policy and complete runtime/PE/isolated smoke gates; fixture and packaging execution pending at this commit. No Test05 portable result asserted. Test02/03/04 and main unchanged. Experimental dualadaptive and additional fast paths remain opt-in; no unvalidated automatic dual mode, no user-side assembly. Next check CI, confirm complete ZIP, then qualify actual GPU dispatch/parity and model-scoped activation. Test02 remains the only operator-confirmed baseline.

## Test05 portable baseline and kernel qualification — 2026-12-09

Portable [48285951979](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48285951979) PASS, all exact provenance, runtime, PE, isolated startup and archive upload steps verified. Artifact [16273532829](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48285951979/artifacts/16273532829), 148206153 bytes, outer ZIP SHA256 76f94ee49d4f2e398fe95581a69c623abcf9ba16eb31de0e3c4d937575a2909e. Audit 16275170072 SHA256 91532baa144ef63ea326d42a3a0c72b09738d3ea9867a7ae9f6cd240ba0d5e37. [Policy 48285951925](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48285951925) PASS. Metadata/jobs checked, ZIP not independently downloaded in this turn. No actual model/hardware run. Keep this exact package as Test05 baseline; engine and pinned reviewed policy unchanged.

</details>
