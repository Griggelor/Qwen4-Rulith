# Test52 · Längere exakte Kopien mit beiden Flash-Köpfen

Der [bisherige Dualversuch](DUAL45.md) bleibt unverändert zugelassen. Zusätzlich kann `Q4R_DUAL52=1` die exakten Wörterbuchkopien auf bis zu sieben Positionen erweitern. Die MTP- und DFlash2-Modellarme bleiben jeweils auf drei begrenzt. Das gilt auch für Lexikon, Phrasen und weitere Heuristiken. Mit deaktiviertem Profil oder Test45-Kompatibilität entfällt die Erweiterung.

Die Breite hängt vom konfigurierten Maximum, dem Laufzeitlimit, dem freigegebenen unabhängigen Kopierpfad, der verfügbaren Ausgabe, dem Restkontext sowie Batch und Ubatch aller drei Kontexte ab. Für sieben muss das konfigurierte Maximum sieben zulassen. Der Zielkontext reserviert beim Start den Anker und die benötigten Ausgaben. Ein langer Treffer erlaubt zunächst eine begrenzte Probe. Erst eine bestätigte Fortsetzung einschließlich des zusätzlich gezogenen Zieltokens öffnet sieben.

Die externe Kopie geht durch die reguläre Zielprüfung. Falls sich das verworfene Ende nicht direkt zurücknehmen lässt, restauriert der Transaktionspfad den gesicherten partiellen Zielzustand und spielt den bestätigten Präfix erneut ab. Beide Entwurfskontexte holen nur den bestätigten Teil nach. Bei einem fehlgeschlagenen Zustandsabgleich wird die Generierung mit diesem Paar abgebrochen. Die Kopierkosten gehen nicht in die Modellstatistiken ein.

`Q4R_DUAL52` meldet die verfügbare Breite. `Q4R_DUAL_CYCLE` enthält Stichproben ausgeführter Runden. Für die vollständigen Summen gilt `Q4R_ROUTE45` mit Quelle 1 für MTP, 2 für DFlash2 und 3 für exakte Kopien. Die [Aufnahmekriterien](../verification/analysis52/trio.py) verlangen eine tatsächliche Runde jeder Quelle, ein Siebener-Angebot und eine Ablehnung bei mindestens vier angebotenen Positionen.

Die [Kapazitätstests](../verification/test52/dual52.cpp), der echte Textindex und die [Transaktion mit simulierten Zuständen](DUAL49.md) decken unterschiedliche Fehlerklassen ab. Der gemeinsame Lauf mit dem vollständigen Flash-Ziel und beiden realen Köpfen ist offen. Die zwei separat geladenen Q8_0-DFlash2-Dateien sind alternative Übertragungen desselben Kopfes. Dieser Ladeversuch belegt keinen Dualbetrieb.
