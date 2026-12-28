# Polished Crystal 3.3.0 auf Deutsch · Spielprüfung und dritte Textfassung

> Dieser Bericht beschreibt die lokale Spielprüfung. Aufnahmen und Protokolle unter `l10n/out/` sind im Quellcode nicht enthalten.

Bildvergleich · Spielchronik mit Bildern und Textsuche · [842 geprüfte Dateien](dialogpruefung.tsv) · Redaktion · [vorheriger Bericht](pruefung.md)

## Herkunft der Belege

Alex hat in der deutschen RC2 alle acht Johto-Orden und acht Kanto-Orden erhalten. Die Reise führte ab „Neues Spiel“ über zwei Ligadurchläufe zu Rot, Grün, dem dritten Abspann und weiteren Nebenhandlungen. Der Trainerpass zeigt 12 Stunden und 57 Minuten Spielzeit. Die Chronik umfasst 251 Karten, 814 Aufnahmen und 23.800 Textfenster. Die korrigierte RC3 wurde auf eigenen Strecken ab Spielbeginn geprüft. Ein zweiter vollständiger Durchlauf auf dieser ROM steht aus.

PyBoy lief beschleunigt und ohne Ton mit einer eigenen Kopie der ROM im Arbeitsspeicher. Beim Start lag kein Spielstand vor. Die automatische Wegsuche las Kartendaten, aktuelle Positionen und Kollisionsfelder. Eingaben erfolgten ausschließlich über Game-Boy-Tasten. Niederlagen, Rückwege ins Pokémon-Center, Trainingskämpfe, Sichern und das Fortsetzen der eigenen Partie gehören zur Reise. Die Textgeschwindigkeit war hoch, die Kampfeffekte waren ausgeschaltet. Es gab keine gesetzten Ereignisflags von außen, künstlichen Ortswechsel, manipulierten Teams oder vorgefertigten Prüfstände.

- Eingabeprotokoll mit ROM-Prüfsumme, Bildnummern, Positionen, Kartenwechseln, Kampfmodus, Level des ersten Teamplatzes und Orden.
- Textfenster ab der ersten Arena. Die Stichproben können sich beim Scrollen überlappen oder grafische Zeichen enthalten. Sie belegen einzelne sichtbare Zeilen. Eine besuchte Karte bestätigt weder jedes Gespräch noch jede Antwortmöglichkeit.
- Chronik mit eingebetteten PNG-Bildern. Die Seite läuft lokal und lässt sich im Verzeichnis `l10n` mit `python chronik.py out/reise-rc2` aktualisieren. Die aufgenommenen Texte entsprechen der jeweils gespielten ROM.
- Die älteren isolierten Szenentests aus [RC2](pruefung.md) bleiben separat dokumentiert. Sie fließen nicht in die Fortschrittszählung der Reise ein.

## Spielverlauf

| Abschnitt | Tatsächlich im Spiel ausgelöst |
|---|---|
| Neuborkia bis Viola | Neues Spiel, Alex, Karnimani, Lyras Feuri, Mr. Pokémon, Polizei, Silber, Knofensa-Turm mit Niederlagen und Sieg über Li, Falk. |
| Azalea bis Dukatia | Togepi-Ei, Kurt, Flegmon-Brunnen, Kai, die Porenta im Steineichenwald, Lyra auf Route 34, Fahrrad abgelehnt und später angenommen, Lotterie, alle fünf Radiofragen, Bianka, Münzkorb, Spielhalle und Eishieb beim Attacken-Lehrer. |
| Teak, Anemonia und Oliviana | Mogelbaum, Turmruine, Jens, Kimono-Girls, Surfer, Leuchtturm, Apotheke, Hartwig, Goldgelber Wald, Luc, VM Fliegen, Amphi und Jasmin. |
| See des Zorns bis Ebenholz | Rotes Garados gefangen und als Flug-Pokémon verwendet, beide Passwörter und drei Lektrobal im Versteck, Norbert, Radioturm, Untergrund, Rivale, Eispfad, Felsenrätsel, Sandra und alle fünf Fragen der Drachenhöhle. |
| Erste Liga | Zusätzliche Kämpfe gegen Lind und Lyra, Tohjo-Fälle, Straßen zur Liga, Siegesstraße und Rivale. Erster Versuch bis Bruno, neuer Anlauf über alle vier Top Vier. Sieg über Siegfried, Silbertrophäe, Team, Abspann und Weiter nach dem regulären Speichern. |
| Überfahrt und östliches Kanto | Bootsticket bei Lind, Matrosen, vermisstes Mädchen, Großvater und Lawrence. In Orania die Schalter und Niederlage, dann Sabrina und im zweiten Anlauf Major Bob. Kraftwerksdirektor, Rocket auf der Brücke, Nugget, Verabredung am Kap, Spule, Misty, Spule zurückgebracht und Blitzkanone abgelehnt. |
| Lavandia und Prismania | Begegnung mit Lawrence und Zapdos, Felstunnel, Zusatzset, schlafendes Relaxo, Pokéflöte, Kaufhaus, Erika. |
| Westliches Kanto | Radweg, Janina, das zweite Relaxo in Orania mit mehreren erfolglosen Fangversuchen, Digda-Höhle mit gesperrter Flucht, Rocko, Vertania, Alabastia und die Zinnoberinsel. Pyro auf den Seeschauminseln, Blau auf der Insel, Drehfelder und Erdorden. |
| Rückkampf mit Lyra | Niederlage und neuer Versuch. „Feuri“ ist bis zum letzten Team erhalten. Nach dem Sieg liest Alex in Bild 2.113.808 Lyras eigenen Text „Du bist also immer noch stärker als ich…“. |
| Zweite Liga | Anläufe bei Willi, zusätzliche Trainer auf Route 15, AP-Plus gefunden und Knirscher verstärkt. Top Vier, Wiederbelebung bei Koga und Sieg über Siegfried. Goldtrophäe, 10 Stunden und 16 Minuten Spielzeit, Abspann und 16 Orden im Weiter-Menü. |
| Silberberg | Bei Eich in Alabastia abgelehnt, erneut gefragt, verloren und schließlich Eich besiegt. Auf dem Gipfel Rot mit seinem Pikachu auf Level 90 herausgefordert. Sieg und Geheimticket. |
| Nabelfels | In Orania das Orangeticket erhalten. Erst die Fahrt nach Shamouti abgelehnt, dann mit dem Geheimticket zum Nabelfels. Grün besiegt in Bild 2.385.123. Abschied, Himmel, Abspann, ENDE und Rückkehr ins eigene Zimmer. |

### Weitere Spielwege nach dem dritten Abspann

| Abschnitt | Tatsächlich im Spiel ausgelöst |
|---|---|
| Pension und Wundertausch | Ei von Lyra, Kurios-Ei, Angebot eines Eis und der besondere Tausch bei Teala. GS-Ball, Pichu, gesperrter Weitertausch und Kurts Untersuchung. |
| Nachahmerin | Verlorene Piepi-Puppe im Fanclub zurückgeholt, abgegeben und den Fahrschein erhalten. Magnetzug ab Saffronia und Dukatia, einschließlich Absage. |
| Shamouti | Kanto-Starter bei Ivy erst abgelehnt, dann Glumanda gewählt. Kampf gegen Aoki, Honig, Hotel und Restaurant Oase. Eintritt abgelehnt, danach bezahlt, Saal betreten und Tagessperre geprüft. Marill im Lärmwald gerettet und Skurrilfigur erhalten. |
| Valencia | In Fuchsania eine Lydzibeere gepflückt, Schiggy von Eich erhalten, Fähre nach Valencia. Krankes Nidorino und Auftrag mit zu wenigen Beeren. Am nächsten Spieltag mit vier Beeren zurückgekehrt, drei übergeben und den Mondstein erhalten. Genesung und Kampf gegen Ivy. |
| Schrein und PC | GS-Ball zurückerhalten, Einsetzen erst abgelehnt, dann zugestimmt. Celebi mit dem Meisterball gefangen. Zwei Einträge in der Ruhmeshalle geprüft und Celebi über Bills PC ins volle Team getauscht. |
| Zeitreise | Lyra, Route 22 in der Vergangenheit, Giovanni in der Höhle und Projekt Amber. Gegen das gepanzerte Mewtu beim ersten Versuch verloren. Nach Rückweg, Einkauf und erneutem Kampf in der Höhle im Labor mit Knirscher gewonnen. Rückkehr zu Lyra und Rüstung in Bild 2.685.560. |
| Gelb und Silber | Kaskade, Gelb und Ratzi im Goldgelben Wald. Impergator erreicht Level 100. Kugelblitz, Absage und Bisasam auf dem Indigo-Plateau. Silber am Mondberg besiegt. Beim Montagskampf vor der Liga verloren und im zweiten Anlauf gewonnen. |
| Marmoria | Museum von beiden Seiten, Amoroso, Kabutops, Aerodactyl, Mondstein, Raumfähre, Geowurf ohne Silberblatt, Kekse und Wiederbelebung ohne Fossil. Später den Altbernstein angeboten, abgebrochen und Aerodactyl in Box 1 erhalten. |

**Spieluhr.** Für die Tagesereignisse von Kurt und Ivy wurde nach dem dritten Abspann im Spiel gesichert. Nach einem Neustart per Tastenkombination öffnete Unten+B am Titelbildschirm die Uhreinstellung. Über „Weiter“ wurde die Uhr von Sonntag auf Montag um 9.45 Uhr gestellt. Der Tipp steht auf Route 29. Die Systemzeit blieb unverändert.

## Umfang der Dialogprüfung

Die [Dateiprüfung](dialogpruefung.tsv) umfasst alle 613 Kartenskripte, auch bei Gesprächen mit Bedingungen oder mehreren Antworten. Der [Abgleich der Spielprotokolle](abdeckung.md) verlangt einen lückenlosen festen Absatz mit einer eindeutig zuzuordnenden Zeile. Er zählt auch bei Wiederholungen jeden Textblock nur einmal.

| Prüfgrundlage | Eindeutig zugeordnete Blöcke |
|---|---:|
| RC2-Reise | 793 |
| Davon im Wortlaut und Umbruch der RC3 unverändert | 760 |
| RC3-Kaltstarts mit den korrigierten Texten vor dem Austausch der Pokédex-Grafik | 307 |
| Davon bereits in den 760 unveränderten Blöcken enthalten | 51 |
| Verschiedene belegte Blöcke mit aktuellem Wortlaut | **1.016 von 6.135** |

Ein Beleg zeigt mindestens einen Absatz. Bei 5.119 Blöcken fehlt ein solcher Nachweis. Das betrifft auch kurze, variable und vor Beginn der Fensteraufzeichnung gelesene Texte. Ausgelagerte Telefon-, Kampf- und Menütexte haben gesonderte Prüfungen. Offen bleiben unter anderem das vollständige Fangen der drei legendären Vögel und die daran anschließenden Szenen mit Lawrence, weitere Rätselkammern, Turniere, Duellturmserien, Linkfunktionen und zahlreiche zeit- oder teamabhängige Antwortzweige. Die Liste zeigt damit auch, wo die nächste Spielrunde ansetzen kann.

## Lektorat

Fünf Teilgruppen prüften die **613 Kartenskripte**. Weitere Durchgänge betrafen Telefon, Systemtexte, Menüfenster, Kämpfe, Pokédex, Items und Attacken. Von 842 untersuchten Dateien ändern sich 177 gegenüber RC2. Die [Dateiliste](dialogpruefung.tsv) unterscheidet 176 Textänderungen auf Dateiebene, eine technische Änderung und 665 unveränderte Dateien.

| Im Spiel oder beim Abgleich aufgefallen | In der neuen Fassung |
|---|---|
| Der Attacken-Lehrer begrüßte Alex nach dem Bezahlen erneut. | Nach dem Eishieb-Unterricht in Dukatia verabschiedet er sich. |
| „Skifahrer Helga“ in Mahagonia | Die Klasse heißt Skifahrerin. Im Duellturm passen die Kurznamen Becca und Doro zum verfügbaren Platz. |
| „Rocket Rüpel“ im Flegmon-Brunnen und beim Radioturm | Bei der normalen Ausgabe wird der Klassenname dieser beiden Trainerklassen mit einem Bindestrich verbunden. Linkkämpfe und ein vorgegebener Umbruch behalten ihre eigene Ausgabe. |
| „erholt sich dank Überreste“ in der Arena von Oliviana | Die Kampfnachricht verwendet „durch Überreste“. Das Währungszeichen steht auch beim Gewinn vor dem Betrag. |
| „Alex setzt Angriff ein.“ in Johto und Kanto | Bei X-Items ersetzt das Spiel im zweiten Namenspuffer den Itemnamen durch den Statuswert. Die erste Meldung liest für diese sechs Items jetzt den Namen aus dem ersten Puffer. Die Folgemeldung „Angriff +2!“ greift weiter auf den zweiten zu. Andere Items behalten ihren bisherigen Textweg. |
| Funde, Geschenke und das Verstauen von Angel, Münzkorb und anderen Items | Einzelne Geschenke zeigen eine Stückzahl, der Beutel verwendet deutsche Anführungszeichen. „trägt jetzt“ steht gemeinsam in einer Zeile. |
| Lotterie, abgebrochener Tausch und fehlender Platz für Geschenke | Die Dialoge berücksichtigen die tatsächlichen Bedingungen, auch wenn ein Speichervorgang erforderlich ist. |
| Antworten im Radioquiz | „Aprikosen“ bleibt die beabsichtigte falsche Antwort. Die richtige Zutat für Kurts Bälle ist die Aprikoko. |
| „Prof. Eichs PC“ überdeckte den rechten Rahmen. | „Eichs PC“ passt mit fünf freien Zeichen. Der RC3-Vergleich entstand vor dem ersten Liga-Sieg, deshalb fehlt dort der Eintrag „Ruhmeshalle“. |
| Bei der Fährfahrt erschien eine Auswahl nach einem Aussagesatz. | Bei den beiden Tickets stellt die Besatzung eine ausdrückliche Frage. |
| „UNDISCOVERED“ im Johto- und Icognito-Dex | Die spaltenweise gespeicherte Beschriftung der gemeinsamen Fragezeichen-Grafik lautet jetzt „UNENTDECKT“. |

Die Prüfung korrigiert Dialoge. Im Restaurant Oase fehlen im englischen Skript die versprochenen Kämpfe. Der Empfang nennt nun die Gebühr und die tägliche Begrenzung. Auch die Vergabe des Wahlbands bei Raymond folgt weiter der englischen Ereignislogik. Mehrere Zweige sind im Original nicht auf dem normalen Spielweg erreichbar.

## Gegenproben auf der neuen ROM

Die drei Prüfreihen begannen ohne gespeicherten Fortschritt. Der erste Bildvergleich zeigt die RC3 vor und nach der X-Item-Korrektur. Der anschließende Vergleich mit der endgültigen Grafikfassung folgt weiter unten. Der Einsatz von X-Angriff wurde gesondert geprüft.

| Starter | Überprüfte Stellen | Bildvergleich |
|---|---|---|
| Endivie | Lyras Karni, Fund auf Route 29, „trägt jetzt“, Sinelbeere, erneutes Geben, Ablehnung und Bestand | 20 von 20 Bildpaaren gleich |
| Feurigel | Lyras Endi, alle sieben Sonderzeichen, Hornhüpfer, Julian auf Route 30, ¥80 mit Anteil für Mama | 115 von 115 Bildpaaren gleich |
| Karnimani | Lyras Feuri, erster Orden, Flegmon-Brunnen bis Kurt, männlicher und weiblicher Rüpel, Preisgeld und Trainerpass | 463 von 463 Bildpaaren gleich |

Für den Namensfehler gab es zwei Durchläufe mit identischen Tastendrücken ab dem Startbildschirm. Der Spieler sammelt X-Angriff im Einheitstunnel auf und setzt es in einem Kampf ein. Bild 187.173 zeigt vorher „Angriff“ und nachher „X-Angriff“. Von 1.595 registrierten Textfenstern ändert sich genau dieses. „Angriff +2!“, der Verbrauch und die Rückkehr zum Kampf stimmen in beiden Läufen überein. Alle 6.104 Eingabeintervalle führen zu denselben protokollierten Spielwerten.

### Weitere Kaltstarts und abschließender Grafikvergleich

- Neuborkia, Route 29 und Rosalia mit 36 zusätzlichen Dialogen und Schildern. Die alleinstehende Zeile „Uhr“ auf dem Tippschild ist lesbar, der Umbruch bleibt etwas holprig.
- Viola City mit Earls Unterricht, beiden Antworten, allen fünf Tafelthemen, Notizbuch, Tauschabsage und Gesprächen nach dem Arenasieg.
- Azalea und Steineichenwald mit Kurt, Ballherstellung, Aprikokos, Flegmon nach der Befreiung, Toms Rückruf und dem Attacken-Lehrer. PC-Menü mit allen drei Untermenüs und Rückkehr.
- Alph-Ruinen mit Forschungszentrum, Abbruch und Lösung des Kabuto-Puzzles, veränderten Forschertexten, dem Fang von Icognito J und der Freischaltung des Icognito-Dex.

Die frühere Aufzeichnung dokumentiert den Grafikfehler. In `gfx/misc.asm` bindet das Spiel `QuestionMarkLZ` ein. Beide Ansichten laden die Kacheln über `Pokedex_LoadUndiscoveredPokepic`. Die deutsche Beschriftung entsteht in `font/labels.py` nach der Umwandlung mit `rgbgfx -Z` und vor der Kompression. Das englische PNG bleibt unverändert.

| Szene | Vor der Korrektur | Endgültige RC3 |
|---|---|---|
| Unbekannte Form | Icognito-Dex | UNENTDECKT |
| Unbekannte Art | Johto-Dex | UNENTDECKT |
| Entdeckte Form | Icognito J | Pixelgleich |

### Unterschiede bei wiederholten Eingaben

Für den abschließenden Vergleich startete jeder Lauf auf der neuen ROM mit „Neues Spiel“. [Das Vergleichsskript](../kaltstart.py) wertet benannte Aufnahmen im Eingabeprotokoll aus. Zusätzliche Abschlussbilder mit dem Namen `jetzt.png` zählen hier nicht. Bei neun der zehn Folgen waren sämtliche protokollierten Spielwerte und Bilder identisch.

Der zehnte Lauf erreichte in den Alph-Ruinen das Nordtor. Die Positionsprüfung meldete bei Bild 215.911 ein Feld Unterschied. Der Besucher dort hat im Originalskript einen zufälligen Laufweg. Ein erneuter Kaltstart bis zum Gesprächsende zeigte denselben Versatz. Beim Besucher vor der Änderung und danach stimmt der Dialogbereich pixelgenau überein. Das Vergleichsprogramm meldet den Positionsunterschied weiterhin mit Rückgabewert 1.

Mit dem vollständigen Alph-Lauf anstelle des abgebrochenen Vergleichs ergeben sich 53.593 Eingabeintervalle und 2.648 Bildpaare. 2.636 sind pixelgleich. In drei Bildern änderte sich nur die Pokédex-Beschriftung innerhalb von 48 mal 5 Pixeln. Neun weitere Bilder zeigen den Versatz am Nordtor. Der Textbereich bleibt gleich. Bei den letzten 19 Eingaben dieses Laufs unterscheidet sich die horizontale Position um ein Feld. Karte, vertikale Position, Kampfmodus, Level und Orden stimmen überein.

Die gesamte RC2-Reise lässt sich mit identischen Tastendrücken nur bis zu einem frühen Punkt auf die RC3 übertragen. Ein erneuter Kaltstart auf RC2 ergab bis Bild 23.690 alle 20 Vergleichsbilder unverändert. Schon im Labor der RC2 und im RC3-Zwischenstand unterscheiden sich die KP. Auf Route 29 erreichte Alex mit denselben Tasten eine andere Position. Die restliche Reise fließt ausschließlich als RC2-Lauf ein.

## Technische Prüfung

Die reguläre 3.3.0 verwendet die Basis `d5c619df5facf0b6d8ea0ce1480cc5601b00a00d`. Der englische Projektbaum bleibt getrennt. Der deutsche IPS-Patch setzt genau die englische Polished-Crystal-ROM voraus.

| Fassung | SHA-256 |
|---|---|
| Englische 3.3.0 | `6404f67c8130240264456de99519c806e375f7b10e7a54026a92109a182dd2b2` |
| RC2 der Hauptreise | `f464786ccc05765ed31d3326b290c3fbc916f69a5c8c0a68fddd7850d471aa92` |
| Erster RC3-Kaltstart für die Gegenstandstexte | `3fde066862d67c74cba1ab8978e5f517ff59cb16ba7799c72362218fa8dcd1c1` |
| RC3 vor der Korrektur der X-Items | `3df922d5e50f41ab0e38643f0d99cad31ba9b6632fdc3fbdf3c3e5878eaec911` |
| RC3 vor der Grafikänderung im Pokédex | `c200ff235ccff2d61f207006d04d104e371e84680af30aa287fb432faf447d4b` |
| RC3 | `9d1d45815023234999cf0420af8a69f04607894e0c1c16f4307fb8d0b93688dc` |
| IPS für die englische 3.3.0 | `f8a018b6ee0817d4984171ddebb22c617c75187b5437557c4e0427479188ce84` |

Der Texttest prüft 39.608 Dialogbefehle in 706 Dateien auf Zeilen- und Wartefehler. 29 Werkzeugtests bestanden. Build und IPS-Abgleich vergleichen außerdem 54 übersetzte Grafikbögen und vier unveränderte Kontrollfälle. RGBDS weist bei `maps/BluesHouse1F.asm` auf einen kürzeren Sprungbefehl hin. Die Meldung betrifft eine Optimierung der Originalroutine.

Die Wortsuche in 47.451 Textliteralen enthält 132 geprüfte Treffer wie „He“, „her“ und die Trainerklasse „Kimono-Girl“. Die Liste wortgleicher Texte umfasst auch Eigennamen. In Grafiken eingebettete Beschriftungen sind in dieser Suche nicht enthalten. Die Prüfungen können eine Sichtprüfung aller Verzweigungen nicht ersetzen.
