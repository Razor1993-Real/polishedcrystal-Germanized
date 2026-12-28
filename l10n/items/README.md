# Gegenstände, Deko und Kaufhäuser

[items.tsv](../glossary/items.tsv) enthält englische Anzeigenamen, deutsche Spielformen und die Zuordnung zur jeweiligen Tabelle. Die letzten drei Spalten nennen, falls vorhanden, die englische und deutsche Referenz sowie die Item-ID in [PokéAPI](https://github.com/PokeAPI/pokeapi/blob/master/data/v2/csv/item_names.csv). Die Referenz-ID hat keinen Einfluss auf die internen Item-Nummern. 291 der 326 Zeilen haben einen solchen Bezug.

## Namen und Quellen

- Basis sind die englischen und deutschen Einträge der Datei `item_names.csv` mit den Sprach-IDs 9 und 6. Der verwendete Stand hat die SHA-256-Prüfsumme `04F66FE721D603A45A28A3E27007F0E21816F065721E1D5F64ACF81784C60458`.
- Kurze ältere Namen wie „Hackattack“, „Schattenglas“ und „Detektor“ orientieren sich an [Bisafans zu Kristall](https://www.bisafans.de/spiele/editionen/kristall/items.php) und der [Itemliste von Pokémonexperte](https://pokemonexperte.de/diamantperle/items.php). Für Gegenstände aus früheren Generationen einschließlich der Briefe diente auch die [mehrsprachige Itemliste](https://bulbapedia.bulbagarden.net/wiki/List_of_items_in_other_languages) zum Abgleich.
- Weitere Vergleichsquellen sind die [Aprikoko-Übersicht](https://www.bisafans.de/spiele/editionen/heartgold-soulsilver/aprikoko.php), die [Zimmerdekorationen](https://www.bisafans.de/spiele/editionen/gold-silber/dekoitems.php) und der Eintrag zu [Schl. Ei](https://bulbapedia.bulbagarden.net/wiki/Bad_Egg).
- Für Dukatia sind die Namen von [Teala](https://bulbapedia.bulbagarden.net/wiki/Teala) beim Wundertausch und [Mary](https://bulbapedia.bulbagarden.net/wiki/Marnie), Nezz’ Schwester, mit den deutschsprachigen Spielformen abgeglichen.
- `ITEM_NAME_LENGTH` lässt zwölf Zeichen und das Abschlusszeichen zu. Daher stehen etwa „Fäh.-Pflast.“ und „SilphScope 2“ im Spiel. Eigenständige Namen der Modifikation wie „Süßer Honig“, „Federbox“ und „Unheilsköder“ sind redaktionelle Übersetzungen. In der Variante `FAITHFUL` heißt „Süßer Honig“ wie in der Vorlage einfach „Honig“.

## Bezug zum Spiel

- Die Beschreibungen stammen aus der deutschen Bearbeitung für Version 3.3.0. Parameter wie KP und Schritte richten sich nach `data/items/attributes.asm`. Bei den fünf EP-Bonbons nennt jeder Beschreibungstext den Wert aus `.CandyExpAmounts` in `engine/items/item_effects.asm`. Preise und Effekte bleiben unverändert.
- Der Tauchball nennt Surfen und Angeln gemäß `engine/items/poke_balls.asm`. Die Schutzbrille deckt Wetter und Puderattacken ab. Die Machoschiene und die Machtitems beschreiben den EV-Bonus aus `engine/battle/core.asm`. Der englische Hinweis auf eine verringerte Initiative entfällt, da die Geschwindigkeitsberechnung diese Items in Version 3.3.0 nicht abfragt.
- Bei Mengen bleibt der Itemname unverändert. `engine/events/treemons.asm` hängt deshalb kein englisches Plural-s an Federn an. Bei der Sortierung zählen Umlaute wie ihre Grundbuchstaben und ß wie ss. Sonderzeichen und Leerzeichen zählen nicht. Der reservierte Eintrag 0 behält seine Stellung. `LIFT_KEY` steht in der ID-Tabelle vor den drei Ködern wie in `constants/item_constants.asm`.
- In Bills PC bleiben bei „Schl. Ei“ die Länge des Namensfelds und die Erkennung des englischen „Bad Egg“ erhalten. `engine/overworld/decorations.asm` verbindet etwa den deutschen Pokémon-Namen mit „-Puppe“. Die Menüs und Dialoge der Kaufhäuser verwenden dieselben Bezeichnungen. Das Erdgeschoss entspricht dem englischen 1F.
- Die Spielhalle, der Hafen, der Salon und die Läden in Dukatia nennen die im Skript abgezogenen Beträge. Der Attacken-Lehrer verlangt 200 Münzen. Der Honig lockt Pokémon mit dem Level des ersten Teammitglieds an, wie in `engine/events/sweet_honey.asm` festgelegt.

## Prüfung

`python l10n/items/pruefen.py --vwf` prüft den eingespielten Quellbaum. Für einen getrennten Baum kann der Quellpfad als Argument folgen. Die optionale Pixelprüfung benötigt Pillow und liest die Breiten aus den Schriftvorlagen und `engine/gfx/vwf.asm`.

Pro Variante prüft das Skript 323 Namen, die Sortierung der normalen Items und Basis-Items, 297 Beschreibungen und ausgewählte Werte. Dazu kommen die zusammengesetzten Deko-Namen, die PC-Designs, 177 Kaufhaustexte und 23 Kaufpreise. Der Test für Dukatia prüft weitere 355 Dialoge, 26 Menüzeilen und 19 Preise. Die Tests prüfen die Daten und die verfügbaren Zeichenbreiten. Sichtprüfung und Bedienung im Emulator sind eigene Prüfschritte.
