# Test52 · Integration für Flash Next, Muse und Nano

Alle vier Erweiterungen sind einzeln zuschaltbar und im Normalbetrieb aus. Das [Inventar](../research/test52/expected.json) erweitert die 104 geprüften Dateien von Test49 um fünf Header. Drei vorhandene Dateien ändern sich. Alle bisherigen Versionen, Modellzulassungen und der direkte Lader bleiben erhalten. Die vier GGML-DLLs kommen weiterhin aus Test44. Die Test50-Kontrollen für den residenten Präfix und die Test51-Prüfungen liefen erneut gegen die neue Bibliothek.

| Schalter | Eingriff | Kontrolle |
| --- | --- | --- |
| [Q4R_BRANCH52=1](FORK52.md) | Zwei verschiedene, exakt gefundene Fortsetzungen aus bestätigtem Verlauf werden gemeinsam in einem privaten Zielkontext geprüft. | Der Hauptkontext prüft die Auswahl anschließend regulär. Die bisherige Kopiergrenze bleibt wirksam. |
| [Q4R_DISK52=1](DISK52.md) | Vollständiger Sequenzzustand an 2.048er-Grenzen in einem separaten, expliziten lokalen Verzeichnis über Q4R_DISK52_DIR. | Neustart mit gleichem Modell, identischer Konfiguration und geändertem Suffix gegen kalte Ausgabe. Beschädigte Daten verwerfen. |
| [Q4R_DUAL52=1](DUAL52.md) | Exakte Flash-Kopien mit bis zu sieben Positionen bei zwei residenten Köpfen. | Grenzwerte aller drei Kontexte, Teilannahmen und Wiederholung prüfen. Die Modellarme bleiben auf drei begrenzt. |
| [Q4R_NPU52=1](GRAPH52.md) | Die erste passende Projektion nutzt für einen Ausschnitt eine zusätzliche [Vitis-AI-Rechnung](ORT52.md). | Ausschließlich bitgleiche, endliche Werte gelangen in das Ergebnis. Die vollständige GPU-Referenz bleibt aktiv. Dieser Prüfpfad spart derzeit keine GPU-Arbeit. |

Bei abgeschaltetem Profil oder Test45-Kompatibilität greifen die neuen Funktionen nicht ein. Persistenter Zustand ist nur für geschützte lokale Speicherorte vorgesehen. Die Daten können vertrauliche Eingaben repräsentieren und sind unverschlüsselt. Der optionale NPU-Zugriff erfordert eine bereits vorhandene vertrauenswürdige kompatible Laufzeit. Das ZIP enthält keine Hersteller-Runtime und benötigt sie für den üblichen Betrieb nicht.

[Geräteprüfplan](CASES52.md) · [Status und Abnahme](STATUS.md) · [Roadmap](ROADMAP.md) · [Paketstände](PORTABLE.md)
