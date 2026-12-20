# Test53 · Flash Next, Muse und Nano

Der Versuch baut auf dem vollständigen Test52-Inventar auf. Die [Modellprofile](PROFILE53.md) ändern nur geeignete lokale Modelle. [Zweigprüfung](BRANCH53.md) und [Sitzungsverwaltung](ORT53.md) sind getrennt überprüfbar. Die Geräteabnahme bleibt offen. Der frühere Server, alle Paketstände und ihre Baurezepte bleiben erhalten.

Die NPU kann bei vorhandener vertrauenswürdiger AMD-Laufzeit mit explizitem lokalem Pfad in `Q4R_ORT52_DLL` eingesetzt werden. Ohne diese Voraussetzung läuft die bisherige Projektion weiter. `Q4R_NPU53=probe` begrenzt den Versuch auf die Validierung. `Q4R_NPU53=0` sperrt die neue Aufteilung. Eine explizite Test52-Einstellung hat Vorrang. `Q4R_TEST53=0` schaltet die neuen Automatiken ab.

Für den kompatiblen Flash-Next-Textpfad ist [Inco Q8_0](https://huggingface.co/incoai/Qwen3.8-Flash-Next-DFlash2-GGUF/resolve/main/Qwen3.8-Flash-Next-DFlash2-Q8_0.gguf) vorgesehen. Die [EXL3-Prüfung](FLASH45.md) bleibt zwingend. Der Zielkopf benötigt passende Rotationen, die Token-Embeddings müssen zeilenweise lesbar sein. Ein erfolgreicher isolierter Drafterstart belegt noch keine gemeinsame Inferenz.
