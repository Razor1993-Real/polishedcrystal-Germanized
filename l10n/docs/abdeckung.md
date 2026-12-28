# Dialogbelege der RC2-Reise und der RC3-Kaltstarts

> Dieser Bericht beschreibt die lokale Spielprüfung. Aufnahmen und Protokolle unter `l10n/out/` sind im Quellcode nicht enthalten.

Im Ordner `l10n` mit `python -B abdeckung.py` ausführen. Das [Skript](../abdeckung.py) aktualisiert die RC2-Tabelle und bei vorhandenen Kaltstarts die RC3-Tabelle mit gemeinsamen Summen. Es berücksichtigt nur vollständig geschriebene Protokollzeilen. Nach dem letzten Spielabschnitt erneut ausführen.

## Quellen

Benötigt werden Python, Git und zwei lokale Tags. `v3.3.0` im übergeordneten Repository liefert die englischen Quellen. Die RC2 entsteht im Speicher aus dieser Basis und den Katalogen und Zusatzdateien von `de-v3.3.0-rc2` im separaten Repository `l10n`. Die aktuelle Fassung verwendet `build.inspect` für dieselbe Basis mit dem deutschen Arbeitsstand einschließlich lokal gespeicherter Änderungen. Es gibt keinen Checkout, Netzzugriff oder ROM-Bau.

Beide Fassungen übernehmen unveränderte Dateien aus dem englischen Archiv. Damit sind alle 613 Kartenskripte mit 6.135 lokalen Blöcken vergleichbar. Dazu gehören die acht Blöcke ohne eigenen RC2-Katalog in `CeruleanCaveB1F`, `FarawayJungle`, `Route16East`, `Route28` und `SafariZoneEastRestHouse`.

Die neun ausgewerteten RC3-Fensterprotokolle entstanden nach der Korrektur der X-Items und vor dem Austausch der englischen Beschriftung in der Fragezeichen-Grafik. Die Grafikänderung lässt die verglichenen ASM-Texte unverändert. Die [Abschlussprüfung mit denselben Tasten](spielpruefung.md) vergleicht zusätzlich die letzte ROM anhand der gespeicherten Bilder. Sie schließt auch einen kurzen separaten Laborlauf ohne eigene Fensterzählung ein.

## RC2-Reise

Jeder Block hat eine Zeile. Karten ohne eigenen Dialog erhalten einen leeren Block. Für genau eine Zeile je Karte **Block** auf 1 oder leer filtern. Die Kartensummen wiederholen sich pro Block. **Fenster Karte** enthält auch Kampf- und Menüeinträge.

**RC2 belegt Karte** zählt jeden Block höchstens einmal. **Davon gleich Karte** zählt die Belege mit unverändertem Wortlaut und Umbruch im ganzen Block. **Vergleich** trennt Änderungen am Text von Änderungen am Umbruch oder Abstand. **Frame** nennt das Bild mit der eindeutigen Zeile, **Von Frame** und **Bis Frame** die Grenzen der geprüften Folge. Bei fehlendem Beleg gibt **Nachweis** den Grund an.

## RC3-Kaltstarts und gemeinsame Zählung

Unter `out` zählen nur die Ordner `release-*-rc3`, `zusatz-*-rc3` und `x-neu-rc3`. Jeder Lauf wird für sich ausgewertet. Das Skript verlangt im Kopf von `eingaben.jsonl` einen Kaltstart mit der ROM-Prüfsumme `c200ff235ccff2d61f207006d04d104e371e84680af30aa287fb432faf447d4b` (SHA-256). Es prüft Bildnummer, Position und Kampfmodus jedes Eintrags aus `fenster.jsonl` gegen die Eingaben. Die ASM-Quellen müssen den Eingabedateien des RC3-Baus entsprechen. Bei einer Abweichung bricht die RC3-Auswertung ab.

Die RC3-Tabelle führt jeden lokalen Block mit Karte, Nummer und Label. Für jeden erfolgreichen **Lauf** gibt es eine eigene Zeile mit Bildnummer, vollständigem Fenster und Grenzen der Belegfolge. Bei fehlendem RC3-Beleg bleibt **Lauf** leer. Bildnummern gelten nur innerhalb des angegebenen Ordners. Die Anzahl je Lauf ergibt sich aus der Zahl seiner Zeilen.

- Die Summe von **Einmal RC3** zählt die verschiedenen in RC3 belegten Blöcke.
- **RC2 gleich Frame** verweist auf einen RC2-Beleg, sofern der ganze Block in RC3 unverändert ist. Ein geänderter RC2-Block kann nur durch einen eigenständigen RC3-Treffer zählen.
- Die Summe von **Einmal gesamt** zählt die Vereinigung dieser unveränderten RC2-Blöcke und aller RC3-Treffer. Beide Zählspalten sind je Block nur in der ersten Zeile befüllt.

## Was als Beleg zählt

- In der regulären Fassung ohne DEBUG und FAITHFUL reicht ein lokaler Dialog bis `done` oder `prompt`. RAM-Einfügungen bleiben darin zusammen. Das Hafenschild mit `<DONE>` zählt ebenfalls. Ausgelagerte Standardtexte, Menüs und Briefe bleiben außen vor. Karte, Reihenfolge und Skriptlabels müssen zwischen den Fassungen übereinstimmen.
- Ein ganzer fester Absatz bis zum Satzende muss sichtbar gewesen sein. Setzt sich ein Satz nach `para` fort, zählen seine Seiten nur zusammen. Alle Fenster müssen einschließlich der beim Scrollen wiederholten Zeile genau übereinstimmen und unmittelbar aufeinanderfolgen. Erlaubt sind höchstens 180 Bilder Abstand bei gleicher Karte, Position und Kampfart. Auch das vorherige und folgende Fenster müssen zur Karte gehören.
- Mindestens eine Zeile mit acht oder mehr Buchstaben muss in den Zeichenketten aller ASM-Dateien der jeweiligen Fassung genau einmal vorkommen. Präfixe längerer Zeichenketten scheiden aus. Nur `#` wird fest zu „Poké“ aufgelöst. Absätze mit Variablen, Puffern oder grafischen Steuerzeichen scheiden aus. Im Trainerkampf sind nur über `trainer`, `generictrainer` oder `winlosstext` referenzierte Antworten zulässig. Wilde Kämpfe bleiben unberücksichtigt.

Die Fensteraufzeichnung der RC2 beginnt in der ersten Arena. Die Protokolle lassen Wiederholungen und Zwischenbilder aus. „Ohne Beleg“ schließt ein Gespräch daher nicht aus. Ein Treffer belegt einen Ausschnitt der jeweiligen Fassung. Er erlaubt keine Aussage über weitere Absätze, alle Antwortzweige, spätere Änderungen oder die grafische Darstellung.
