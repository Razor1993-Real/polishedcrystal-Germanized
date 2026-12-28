# Polished Crystal 3.3.0 auf Deutsch · Prüfbericht RC2

> Dieser Bericht beschreibt die lokale Spielprüfung. Aufnahmen und Protokolle unter `l10n/out/` sind im Quellcode nicht enthalten.

**Stand 28. Dezember 2026** · [Release](https://github.com/Rangi42/polishedcrystal/releases/tag/v3.3.0) · [Quellstand d5c619d](https://github.com/Rangi42/polishedcrystal/tree/d5c619df5facf0b6d8ea0ce1480cc5601b00a00d)

Die reguläre deutsche Fassung ist als zweiter Prüfkandidat spielbar. Die Redaktionsansicht zeigt die Textänderungen und den Vergleich der englischen und deutschen Bildschirmaufnahmen. Der durchgängige Test ab Kaltstart mit normalen Eingaben reicht bis zum Wildkampf auf Route 29. Weitere Abschnitte wurden in getrennten Testläufen mit vorbereiteten Positionen und Spielzuständen geprüft. Die vollständige spielerische Abnahme bleibt offen.

## Änderungen seit RC1

Sieben KI-Teilagenten haben die Texte erneut bearbeitet. Fünf Gruppen haben sich die 613 Kartenskripte aufgeteilt. Die beiden anderen Gruppen haben unter anderem Kampf, Telefon, Pokémon, Attacken und Items geprüft. Die zentrale Prüfung umfasste außerdem Systemtexte, Menüs, Namen, Schrift und die Integration. Das [Protokoll des zweiten Durchgangs](zweitlektorat.tsv) umfasst 842 Quelldateien. In 475 änderte sich der Wortlaut, in 122 die Aufteilung oder Technik und in einer die Icognito-Schrift. 244 blieben unverändert. Von den 598 geänderten Dateien gehören 489 zu den Karten.

| Szene | Ergebnis |
|---|---|
| Lyra | Endivie heißt bei ihr **Endi**, Feurigel **Feuri** und Karnimani **Karni**. Die Namen stimmen in Labor, Telefon und allen 15 Teams über die Entwicklungen hinweg überein. Bei zwei Rückkämpfen zeigten die englischen Skripte fälschlich die Antwort des Rivalen. Die deutsche Version verweist in beiden Fällen auf Lyras eigenen Dialog. |
| Telefon und Deko | Fünf Texte endeten unmittelbar nach einer Variablen. In diesem Fall erkennt das Spiel `prompt` vor dem Druckvorgang als Ende und wartet nicht. Ein expliziter Textanfang bei den Ortsnamen und Satzzeichen bei den Dekorationsmeldungen beheben den Fehler. Der Test überprüft den Eintritt in `PromptText` und das sichtbare Ergebnis nach 150 Bildern ohne Eingabe. |
| Speicherfenster | Die Namenszeile kam vor dem Erhalt des Pokédex doppelt vor. Mit einem siebenstelligen Namen sind Speichern, Neustart mit dem neuen Batteriespielstand und die Ansicht nach Erhalt des Pokédex geprüft. |
| Alph-Ruinen | Die vier als Kacheln gespeicherten Inschriften lauten FLUCHT, LICHT, WASSER und FEE. Fensterbreiten und Zentrierung wurden angepasst. Die Bedienung der Rätsel bleibt unverändert. |
| Geschenke | Habsi trägt den Brief von Harald, Pottrott heißt Nessie. Der Originaltrainer Kirk bleibt erhalten, weil sein Name bei der Rückgabe verglichen wird. Der Briefauftrag ist von der Annahme bis zur Belohnung spielbar. |
| Fachtexte | Unter anderem wurden der Eintrag zu Hisui-Lektrobal, die Erklärung von Download, der Wochentag für Blau, Attackenhinweise, Angaben zu AP und die Begriffe für Maßeinheiten überarbeitet. |

Die [Suche nach englischen Resten](../sprache.py) erfasste 2.852 ASM- und Include-Dateien. Der Filter fand 47.322 Zeichenketten mit mindestens zwei aufeinanderfolgenden lateinischen Buchstaben in potenziellen Textbefehlen. Die [130 Worttreffer](englisch-geprueft.tsv) wurden einzeln eingeordnet. Dabei wurden wiederholte Treffer innerhalb derselben Datei einmal gezählt. Unter ihnen blieb kein ungeklärter englischer Satz übrig. Die Suche erfasst keine beliebigen Bildinhalte oder jede mögliche Zusammensetzung zur Laufzeit. Eigennamen, Titel, Credits, die Logos „Crystal“ und „Polished Crystal“ sowie das „Power“ des abgebildeten Geräts bleiben erhalten.

## Redaktionsumfang und Herkunft

Der aktuelle Katalog umfasst 750 Dateien mit 17.019 kontextbezogenen Änderungen. Hinzu kommen acht geänderte Pokédex-Kachelpläne, eine zusätzliche ASM-Datei für Beschriftungen und die automatische Zeichenzuordnung im Ausgangsmodell der Textkompression. Die Kataloge enthalten die englischen und deutschen Abschnitte sowie ihren Kontext. Der Import prüft die bytegenaue Wiederanwendung. Die Bitmap-Schriften und die eingeblendeten Beschriftungen entstehen im Build.

Die [Kartendialogliste](quellen-dialoge.tsv) dokumentiert einen eigenen Lektoratsdurchgang für 4.166 Textgruppen außerhalb der bereits fachlich bearbeiteten Karten. Darin wurden 3.407 Texte geändert. Die Tabelle ist ein Nachweis zum Erststand. Sie ersetzt weder den aktuellen Katalog noch das Git-Protokoll.

| Grundlage in der Liste | Anzahl | Bearbeitung |
|---|---:|---|
| Kristall mit Kennung `c.…` | 1.743 | Über die englische Fassung und die Struktur der Platzhalter abgeglichen. Der Text des Hacks und der tatsächliche Ablauf haben Vorrang. |
| `entwurf` | 2.344 | Lokaler maschineller Erstentwurf mit Qwen3 4B. Im anschließenden KI-Lektorat wurden 2.164 nochmals umformuliert und 180 beibehalten. |
| `redaktion` | 52 | Vor der gemeinsamen Prüfung individuell redigiert |
| `symbol` | 10 | Symbolfolgen ohne eigenen Wortlaut |
| `Ergänzung` | 17 | Für die englischen Platzhalter frei formulierte Dialoge |

Die englisch-deutschen Vergleichstexte stammen aus dem [Kristall-Bestand von Poké Corpus](https://github.com/abcboy101/poke-corpus/tree/main/corpus/Crystal). Bei der Terminologie dienten die [Pokémon Database](https://pokemondb.net/pokedex/all), die [mehrsprachigen PokéAPI-Tabellen](https://github.com/PokeAPI/pokeapi/tree/master/data/v2/csv) und die in den Fachhinweisen verlinkten Referenzen zum Abgleich. Der deutsche Katalog umfasst darüber hinaus Karten, Menüs, Kampfmeldungen, Ereignisse, Telefonate, Pokédex, Radio, Abspann und die Textmetadaten der Musikbox. Die Zählung der Kartendialogliste gilt nur für die dort erfasste Auswahl. Die Texte wurden mit KI bearbeitet und gegengelesen. Eine unabhängige menschliche Schlussredaktion ist offen.

### Quellstellen ohne fertigen Dialog

Bei den folgenden 17 Stellen lag nur `TODO` oder ein Sprechername mit `TODO` vor. Die Ergänzungen orientieren sich an der Szene. Wenn Upstream eigene Dialoge ergänzt, müssen beide Fassungen abgeglichen werden.

| Quelle im Katalog | Anzahl | Inhalt |
|---|---:|---|
| [BeautifulBeachVilla](../de/maps/BeautifulBeachVilla.asm.json) | 5 | Perenus, Kattlea und das Buch |
| [IvysHouse](../de/maps/IvysHouse.asm.json) | 2 | Faith und Charity |
| [ShamoutiCoast](../de/maps/ShamoutiCoast.asm.json) | 6 | Cy und Vi vor und nach dem Kampf |
| [SoulHouseB3F](../de/maps/SoulHouseB3F.asm.json) | 2 | Mr. Fuji und das SilphScope 2 |
| [WarmBeachHouse](../de/maps/WarmBeachHouse.asm.json) | 2 | Das Paar im Haus und der Hinweis auf die Sage |

## Tests und Grenzen

| Test | Ergebnis |
|---|---|
| Original | Die bereitgestellte US-ROM mit dem bereitgestellten Release-Patch stimmt mit der vorhandenen englischen 3.3.0 und dem Neuaufbau aus dem Tag überein. |
| Sprache und Layout | 39.485 Dialogbefehle in 706 Dateien mit statisch geschätzten Pufferbreiten und 18 Zeichen pro Zeile geprüft. Keine gemeldete Überschreitung oder fehlerhafte Wartepause. Dazu gesonderte Prüfungen für Menüs, Preisfelder, Platzhalter und Steuerbefehle. |
| Fachprüfungen | 289 Arten, 103 Zusatzformen, 334 Pokédex-Einträge, 323 Itemnamen je Variante, 297 Gegenstandsbeschreibungen, 81 TM/VM-Sortierschlüssel, 256 Attackenverweise, 160 Fähigkeitsverweise, 357 Einstiegspunkte für Kampfnachrichten und 1.100 Kombinationen von Trainerklassen und Namen. |
| Grafik und Eingabe | Acht Standardschriften, proportionale Schrift, acht Tastaturseiten und 32 Fälle mit ABC- und QWERTZ-Belegung, Namen, Post, Umlauten, ß, Umschalten und Löschen. Bei 53 lokalisierten Grafiksätzen und vier Kontrollsätzen stimmen alle Kachelzahlen und die Bildpunkte außerhalb der festgelegten Schriftbereiche überein. |
| ROM | 2.097.152 Byte, 61.779 Byte frei laut Build. Davon sind 11.811 Byte in den überprüften ROMX-Bänken frei. 10.247 Textsegmente wurden nach dem Linken direkt mit dem ROM-Inhalt abgeglichen. Die globale Prüfsumme und die Rückanwendung des deutschen IPS-Patches stimmen. |
| Karten im Emulator | Beide Kartenroutinen für 145 Orte in beiden Sprachen ergeben 580 geprüfte Ausgaben. Außerdem wurden 149 Trainerklassen, 16 Orden und 33 Passwortausgaben geprüft. |
| Pokédex im Emulator | 784 Textseiten einschließlich Namen und Kategorien stimmen mit den deutschen Quelldaten überein. Für die Vollständigkeit des Tests wurde ein künstlicher Fangstand verwendet. Die Karten- und Eingabetests springen gezielt zu den Spielroutinen. |
| Spielstart | Beide Sprachen ab Kaltstart. Uhr, Namen mit sieben Zeichen, Beutel, PokéCom, Wochentag, Sommerzeit, Neuborkia, alle drei Starterpaare im Labor und im Kampf. Mit Karnimani weiter bis zum Sieg, Level 6, Aquaknarre, Trank, Teambericht, Speichern, Laden und zum ersten Wildkampf. |
| Begegnungen und Aufträge | Fang mit bereitgestelltem Meisterball, Kauf mit Kontrolle der Geldbeträge, Heilen, Bills PC und Box. Rätsel-Ei und Pokédex erhalten, Anruf nach dem Diebstahl, Sieg und Niederlage in Rosalia City, Namenseingabe beim Polizisten und Übergabe des Eis. Für die beiden Kampfausgänge wurden KP bzw. Kampfwerte im Test angepasst. |
| Telefon und Post | Lyras drei Anrufe über das Ei und ein eigener Anruf über die nächste Attacke. Brief von Route 35 nach Route 31, Attackenlehrer und KP-Plus. Nessie angenommen und nach Zurücksetzen der Tagesmarkierung zurückgegeben. |
| Quiz und Rätsel | Sechs Antworten an der Universität, Karpador mit Drachenwut, fünf Antworten im Radioturm, Radio-Modul und Bianka. Vier Wandinschriften in der Tilemap und auf dem Bildschirm. |
| Kämpfe | Pro Sprache 25 Siege mit einem vorbereiteten Team. Alle 16 Orden einzeln geprüft, einschließlich des zweiten Gesprächs mit Bianka und des Drachenschreins mit fünf Antworten und Dratini mit Turbotempo. Top Vier, Champ, Rot und drei Rückkämpfe gegen Lyra. Zusätzlich Aufgabe abgebrochen, beide Trophäen, Ruhmeshalle und Beginn des Abspanns geprüft. |
| Kartenaufbau | 613 von 613 Karten je Sprache geladen. Die Tests setzen für die meisten Karten das Ziel im Arbeitsspeicher. Drei Zugänge nutzen eine Tür oder Treppe. Die sichtbaren Bilder und die Protokolle enthalten pro Karte eine Stichprobe. |
| Update | In einer separaten Kopie wurde ein einzelnes Ortsschild geändert und zurückgelesen. Der Abgleich von 3.3.0 auf `c6933ff8d8` erkannte unter 68 geänderten Dateien zwei Textänderungen und einen geänderten Anker. Upstream hat inzwischen dieselben beiden Sprecherzuweisungen im Indigo-Plateau korrigiert. Die Übernahme aller drei Stellen, die Fachtests und der Build mit RGBDS 1.0.5 gelangen. Das ausgelieferte Spiel bleibt auf dem Tag 3.3.0. |

Buildbericht · Quellprüfungen · Emulatortests · Bildpaare · Kartenprotokoll · Kampfergebnisse · Upstream-Vergleich

## Was der Bildvergleich zeigt

Die Redaktionsansicht enthält 16.728 durchsuchbare Textstellen und 867 Bildpaare. Für die Textsuche zählen Abschnitte mit erkannten Textbefehlen und die Icognito-Inschriften. Die übrigen Katalogänderungen sind überwiegend technische Anpassungen. Bei der Suche unter „Spielvergleich“ sind unter anderem „Feuri“, „Bianka“ und „Neuborkia“ möglich.

Im letzten Kartenlauf stimmten 404 von 613 Bildpaaren pixelgenau überein. Alle Kartennummern und 612 Endpositionen waren identisch. Der Gang des Duellturms wählt im Original mit `random 5` eines von fünf Zimmern aus. Bei einem zweiten Vergleich am selben Zimmer stimmen die Positionen überein. Die englische und deutsche Beschriftung unterscheiden sich.

Ein direkter Sprung ins Obergeschoss des Pokémon-Centers hatte im Test die Herkunftsregion ausgelassen. Seit der Test die Treppe in Rosalia City benutzt, stimmt auch die Bodenfarbe und das gesamte Bild ist pixelgleich. In einer zusätzlichen Messung stimmten zehn weitere Szenen nach zeitlicher Angleichung exakt überein, darunter der Außenbereich des Nabelfelsens und der Flegmon-Brunnen. Route 29 und der Radioturm dienten als unveränderte Kontrollen. Die übrigen abweichenden Bilder wurden nicht alle einzeln aufgeklärt.

Unterschiedliche Textlängen erfordern unterschiedlich viele Tastendrücke. Bei den Vergleichsbildern können Blickrichtung von Figuren, Kampfwerte und Animationsphase voneinander abweichen. Das Startmenü ist für „Optionen“ eine Kachel breiter. Dadurch wird im Startzimmer die Spielfigur bei geöffnetem Menü verdeckt. Nach dem Schließen ist sie wie in der englischen Fassung wieder sichtbar. Die Dialogfelder für „Ja/Nein“ und „Donnerstag“ sind ebenfalls breiter. Die Voreinstellungen sind metrische Maße und 24-Stunden-Uhr. Die Umschaltung bleibt verfügbar.

## Kompatibilität und offene Prüfungen

Sieben englische Apostroph-Kombinationen auf den Zeichencodes C1 bis C7 werden als Ä, Ö, Ü, ä, ö, ü und ß verwendet. Alte Namen oder Briefe mit diesen Kombinationen können anders aussehen. Bei der Zustellung auf Route 31 prüft das Spiel den Brieftext. Ein bereits abgeholter englischer Brief kann daher in der deutschen Fassung abgewiesen werden. Für RC2 wird ein eigener Dateiname verwendet.

Der Linker meldet eine mögliche Verkürzung eines Sprungs in `BluesHouse1F`. Die längere Form lässt Spielraum für wechselnde Bankpositionen und Textlängen. Eine Bereichsüberschreitung würde den Build abbrechen. Das Skript `CeladonUniversityClassroom4` prüft bei Ray dessen eigenen Ereignisstatus ein zweites Mal. Dadurch kann das Wahlband möglicherweise früher erhältlich sein. Diese Bedingung wurde aus der Vorlage übernommen. Die tatsächliche Reihenfolge wurde im Spiel nicht verifiziert.

**Offen** bleiben insbesondere ein kompletter Story- und Nachspiel-Durchlauf, sämtliche Textverzweigungen mit ungewöhnlichen Namen, Linktausch und Linkkämpfe mit zwei Geräten, Tests echter alter Spielstände und die Sichtprüfung aller optionalen Ereignisse auf Originalhardware. Die Quelltests berücksichtigen an mehreren Stellen auch FAITHFUL. Als ROM gebaut und gespielt wurde die reguläre Fassung.

## Reproduzierbarkeit

Die deutsche Fassung bleibt als Git-Stand erhalten. Der Build benötigt keinen Zugriff auf die Übersetzungsmodelle oder den Dialogkorpus. Die deutschen Inhalte sind schon im Katalog enthalten.

| Datei | SHA-256 |
|---|---|
| Englische ROM 3.3.0 | `6404f67c8130240264456de99519c806e375f7b10e7a54026a92109a182dd2b2` |
| Deutsche ROM 3.3.0 RC2 | `f464786ccc05765ed31d3326b290c3fbc916f69a5c8c0a68fddd7850d471aa92` |
| Deutscher IPS-Patch RC2 | `6ddbbb9f081054c398813490486971ae9471903dec9130c6bb940607234872a0` |
