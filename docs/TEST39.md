# Test39 · Muse Glimmer 1.5 und Mistral Nano

[Ausgangsmessung](TEST38_RESULTS.md) · [Status](STATUS.md) · [Messprotokoll](BENCHMARK_PROTOCOL.md)

Der Windows-Build und die Geräteprüfung stehen noch aus. Das [Test38-Paket](TEST38_STUDIO.md) bleibt die Referenz. Ein Slot, Text, Standard-Seed. DeepSeek bleibt eingefroren.

1. Muse erfasst die rohe und wirksame Begrenzung aus Laufzeit und Slot-Tabelle. Die manuelle Bestätigung `Q4R_MUSE39_SYNC_DEFAULTS=4` gilt ausschließlich für vom Manager vorbelegte Dreien bei mindestens vier geladenen und angeforderten Positionen. Eine Laufzeitänderung bleibt verbindlich. Die Größe des nichtkausalen Blocks bleibt konstant.
2. Die adaptive Muse-Prüfung lernt aus geprüften Token pro Zeit, hält Breiten in Vierergruppen und trennt Aufträge, Kontextbereiche und Entwurfsquellen. `Q4R_MUSE39_ADAPT=0` schaltet sie aus.
3. Nano übernimmt bei vollständig passendem Präfix und gleichen Beschränkungen allenfalls einen schwachen Zeitstartwert. Die neue Diagnose `Q4R_NANO39` zeigt Gründe für Ablehnungen. Kein Transfer von Token, Grammatikzustand oder Trefferquoten.
4. Das gemeinsame Lexikon darf bei längeren eindeutigen Kontexten früher vorschlagen. Es arbeitet nur innerhalb der aktuellen Anfrage auf bereits bestätigtem Text.
5. Muse mit DFlash-2 kann exakte Treffer, Lexikon und Phrasen direkt dem Zielmodell vorlegen. Bei fehlender Eignung bleibt der bisherige Pfad erhalten. `Q4R_MUSE_CHAT39=0` deaktiviert die Erweiterung, `Q4R_SHADOW32=1` beobachtet ohne Übernahme.
6. HIP und Prefill erhalten eigene Versuche. `Q4R_MUSE_STORE39=1` behandelt die letzte Schicht bei reinen Cache-Blöcken. `Q4R_NANO_MMB39=gfx1151` erlaubt bei passendem Nano eine andere Rechenarithmetik für geeignete dichte Matrizen. `Q4R_GPU_TRACE39=1` aktiviert die Zeitmessung des HIP-Backends. Alle drei Versuche sind standardmäßig aus und getrennt zu messen.
7. `Q4R_GRAPH_REUSE39=1` begrenzt die Diagnose auf Stichproben und nennt Ablehnungsgründe. Nur der aktive Graph besitzt eine gültige Scheduler-Belegung. Eine ungesicherte Wiederverwendung anderer Graphen ist ausgeschlossen.

Lokale C++-Tests bestanden. Für 1.000 bis 2.000 neue Eingabetoken pro Sekunde fehlen noch Gerätebelege. Der Test trennt kalte Verarbeitung, Cachetreffer, Modellauslastung und Zeit bis zur ersten sichtbaren Ausgabe.
