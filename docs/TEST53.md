# Test53 · Flash Next, Muse und Nano

Der Versuch baut auf dem vollständigen Test52-Inventar auf. Die [Modellprofile](PROFILE53.md) ändern nur geeignete lokale Modelle. [Zweigprüfung](BRANCH53.md) und [Sitzungsverwaltung](ORT53.md) sind getrennt überprüfbar. Die Geräteabnahme bleibt offen. Der frühere Server, alle Paketstände und ihre Baurezepte bleiben erhalten.

Die NPU kann bei vorhandener vertrauenswürdiger AMD-Laufzeit mit explizitem lokalem Pfad in `Q4R_ORT52_DLL` eingesetzt werden. Ohne diese Voraussetzung läuft die bisherige Projektion weiter. `Q4R_NPU53=probe` begrenzt den Versuch auf die Validierung. `Q4R_NPU53=0` sperrt die neue Aufteilung. Eine explizite Test52-Einstellung hat Vorrang. `Q4R_TEST53=0` schaltet die neuen Automatiken ab.

Für den kompatiblen Flash-Next-Textpfad ist [Inco Q8_0](https://huggingface.co/incoai/Qwen3.8-Flash-Next-DFlash2-GGUF/resolve/main/Qwen3.8-Flash-Next-DFlash2-Q8_0.gguf) vorgesehen. Die [EXL3-Prüfung](FLASH45.md) bleibt zwingend. Der Zielkopf benötigt passende Rotationen, die Token-Embeddings müssen zeilenweise lesbar sein. Ein erfolgreicher isolierter Drafterstart belegt noch keine gemeinsame Inferenz.

## Betrieb

[Automatische Auswahl und Schalter](PROFILE53.md) · [Ablauf der GPU- und NPU-Aufteilung](NPU53.md) · [Quellinventar](../research/test53/expected.json) · [Prüfungen](../verification/analysis53/README.md) · [Pakete](PORTABLE.md) · [Status](STATUS.md)

Beim Entwicklungsvergleich zuerst das archivierte Test52 gegen Test53 mit ausgeschalteter Test53-Automatik prüfen. Danach neue Profilvorgaben, Zweigkosten und NPU getrennt messen. Der Inco-Drafter ist separat zu laden. Der geprüfte SHA-256 lautet `541f4d6ee230747a34d4a2c6890e6e08cc8b19c461226dc1829701a544e46e8a`. Die fünf Abgriffe und das Mittel der vier Streams sind für diesen Kopf erforderlich. Die [Test52-Eingaben](CASES52.md) bleiben erhalten.

Die Geräteprüfung beginnt bei der NPU mit einer Gegenrechnung. In der automatischen Variante wird der vollständige GPU-Vergleich erst nach drei erfolgreichen Prüfungen der jeweiligen Spaltenbreite ausgesetzt. Die Engine prüft regelmäßig nach und sperrt langsame oder auffällige Pfade. Das ist eine experimentelle Entscheidung bei laufender Inferenz. Die Freigabe für den Alltag setzt weiterhin die separate Geräteabnahme voraus.
