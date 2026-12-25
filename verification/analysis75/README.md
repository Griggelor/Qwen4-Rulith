# Test75 · Offline-Prüfungen zur W2-Entscheidung

25.12.2026 · [Versuchsplan](../../docs/CRUCIBLE75.md#decode) · [Test74-DLL und Archiv](../test74/complete.json) · [Referenz](../test71/decode71_test.py)

Diese Prüfungen sind Entwicklungswerkzeuge. Kein Eintrag im Launcher, keine Abhängigkeit im Windows-Paket. Vom Repository-Hauptverzeichnis aus unter Linux mit Python 3.12, g++, msgpack und libLLVM-19 ausführen. Für die letzte Zeile das [unveränderte Komplettpaket](../../docs/PORTABLE.md) verwenden. Der Prüfer akzeptiert auch das interne HIP-Archiv mit derselben gepinnten DLL.

```sh
python3 verification/test71/decode71_test.py
python3 verification/test71/experts71_test.py
python3 verification/test72/experts72_test.py
python3 verification/analysis75/w2_probe.py
python3 verification/analysis75/w2_sites.py Test74-Radeon-Complete.zip
```

| Prüfung | Lokaler Befund | Dauer ca. |
|---|---|---:|
| Test71 Decode | PASS, 24.320 gepaarte Waves, 3.579.904 gleiche Eingaben der Reduktion, 16 Profilfälle | 7,0 s |
| Test71 Prefill | PASS, 4.080 Größen, 1.048.576 Aktivierungen, 32.768 D4-Skalen, 18 Profilfälle | 2,5 s |
| Test72 | PASS, 14 Profile × 4.080 Größen × 2 Wege, neun ungültige Zustände und simulierte Ereignisse | 1,2 s |
| [W2-Versuch](w2_probe.py) | PASS, beide Varianten je 3.840 gepaarte Waves, 565.248 bitgleiche Eingaben der Reduktion gegen Test69. Die absichtlich falsche Variante wurde erkannt | 10,9 s |
| [ISA](w2_sites.py) | PASS, interner HIP-Bau [51683488373](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51683488373), SHA-256 von Archiv und DLL geprüft. Der komplette [Befund für 43 Symbole](../test74/hip74_isa.json) stimmt überein | 2,4 s |

**Umfang.** Die drei bestehenden Suiten liefen im lokalen Modus ohne optionalen vollständigen Engine-Quellbaum. Der erste Prefill-Aufruf in der Teilauswahl scheiterte am fehlenden Test71-C++-Treiber. Nach Abruf des unveränderten Treibers bestand er. Der neue Zähler benötigte im ersten Entwurf eine frühere Deklaration. Die finale Probe einschließlich Gegenbeispiel wurde neu kompiliert. Keine Warnung, kein Hänger und keine ausgelassenen Fälle innerhalb dieser fünf finalen Aufrufe. NOT_RUN für HIP-Ausführung, vollständigen Nutzerlauf und gemessene Beschleunigung.

## Was die CPU-Probe prüft

Der Versuch erzeugt im temporären Verzeichnis drei C++17-Programme mit UBSan. Basis ist der gepaarte [Test71-Kernel](../test71/decode71.py), weiter enthalten in Test74. Die zweite Variante lädt gepackte Wörter erst nach der Belegungsprüfung. Der ältere W2-Kernel dient in beiden Fällen als Referenz. Das Original und die Variante durchlaufen dieselben generierten Eingaben. Keine Quelldatei wird überschrieben.

| Aufrufe des 32-Bit-Helfers im jeweils geprüften gepaarten Kernel | Zahl |
|---|---:|
| Unverändert | 3.932.160 |
| Spätes Laden | 2.797.824 |

Das sind Aufrufe im simulierten Schleifenkörper. Der Treiber modelliert die niedrige Half-Skala über FP32, vergleicht die Bitmuster **vor** der Wave-Reduktion und ersetzt deren Rückgabe durch die Lane-Nummer zur Kontrolle der Schreibposition. Keine Aussage über die vollständige Gerätearithmetik. Die dritte Variante beachtet absichtlich nur den ersten Treffer. Bei zwei Treffern gehört die einzige aktive obere Gruppe im präparierten K-Block dem letzten Treffer. Der Test verlangt zugleich eine geänderte Anzahl Dot4-Operationen und einen falschen Wert der zweiten Route in Lane 5, Ausgabezeile 0. Ein beliebiger Programmfehler gilt nicht als erkannte Mutation.

Die Rechnung zu 9 % nimmt unabhängige Aktivierungen an. Der Gegenfall verteilt jeweils vier aktive Werte unterschiedlich. Die Prüfung der Regionen variiert den Startoffset für 32, 64 und 128 Byte. Bei einem ausgerichteten Anfang erreichen die 128 Skalen alle 68, 34 bzw. 17 Regionen. Bei versetztem Anfang kann die letzte zusätzliche Region nur Nutzdaten enthalten. Das Modell zählt berührte Adressbereiche, keine DRAM-Transaktionen.

## Statische Gegenprüfung

[Quellenbindung](../test74/hip.json). Die DLL wird nur als Daten gelesen. Wie beim [Test73-Prüfer](../test73/hip73_isa.py) sucht LLVM an jeder Vierbytegrenze nach dekodierbaren Mustern. Die Offsets sind relativ zum jeweiligen Symbol.

| W2-Kapazität | Vier Byte-Ladestellen für Skalen | Vier 64-Bit-Ladestellen | Erstes gefundenes Dot4 |
|---|---|---|---|
| 2 | 0x26c bis 0x284 | 0x28c bis 0x2a4 | 0x470 |
| 4 | 0x384 bis 0x39c | 0x3a4 bis 0x3bc | 0x5cc |

Die Offsets 1, 273, 2.177 und 2.449 passen zum Gewichtswort hinter dem Exponenten mit 16 Blöcken Vorschub und 2.176 Byte Zeilenabstand. Die Scans können auch im Inneren längerer Befehle beginnen. Sie rekonstruieren weder vollständigen Kontrollfluss noch die dynamische Reihenfolge gegenüber dem Nulltest. Die Vorladung ist direkt im [Quelltext](../test71/decode71.py#L32-L76) sichtbar. Vor der Übernahme sind ein vollständiger Vergleich des erzeugten Codes und der Laufzeitnachweis auf gfx1151 erforderlich.
