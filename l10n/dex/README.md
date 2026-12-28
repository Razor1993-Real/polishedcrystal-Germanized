# Pokédex und Beschriftungen

## Texte nacharbeiten

Die deutsche Fassung verwendet dieselben Arten-IDs und Textzeiger wie Polished Crystal 3.3.0. Die redaktionellen Änderungen werden über das gemeinsame Lokalisierungsverfahren eingespielt. Die TSV-Dateien dienen dem Abgleich und der Terminologie. Sie erzeugen keine ROM-Texte.

- [Artenverzeichnis](../glossary/pokemon.tsv) führt alle 289 Arten sowie das Ei in der Reihenfolge des Spiels. Die letzten fünf Zeilen sind Suchvarianten. `national_id` ist die offizielle Nummer und kann von der laufenden Nummer im Spiel abweichen. Die Tabelle `data/pokemon/names.asm` benötigt zehn Zeichen je Eintrag einschließlich der Füllzeichen `@`. Die reservierten Plätze 0 und 256 bleiben erhalten.
- [Formenverzeichnis](forms.tsv) benennt alle 57 kosmetischen und 46 weiteren Formen aus `data/pokemon/variant_forms.asm` sowie die ausdrücklich benannten Grundformen von Icognito, Arbok und Dummimisel. Der Namensabruf in `home/names.asm` liefert bei allen Formen den Artnamen. Die längeren Formenbezeichnungen sind für Dialoge und Redaktion gedacht. Die Spielgrafik, die Kategorie und der Eintrag zeigen die Variante. Beide Segmentformen von Dummimisel teilen sich einen Text.
- `data/pokemon/dex_entries.asm` enthält 334 eigene Einträge. `data/pokemon/dex_entry_pointers.asm` ordnet sie den Tabellenplätzen zu. Die Kategorie steht im Beschreibungsfenster ab Spalte 9 und darf elf Zeichen belegen. Die erste Seite hat drei Zeilen, die zweite zwei oder drei. Pro Zeile stehen 18 Zeichen zur Verfügung. `#mon` zählt als sieben Zeichen. Das letzte `@` beendet den Text. Bei Turtok und beiden Lahmus-Formen unterscheiden sich die Kategorien im FAITHFUL-Build.
- Nach Namensänderungen auch `data/pokemon/dex_order_alpha.asm` aktualisieren. Für die Suche zählen ä, ö und ü wie a, o und u. Leerzeichen und Bindestriche bleiben bei der Sortierung außer Betracht.
- Größe und Gewicht liegen in `data/pokemon/body_data.asm` bereits in Dezimetern und Hektogramm vor. Der Pokédex benutzt weiterhin die beiden vorhandenen Einheitenmodi. Temperatur- und Entfernungshinweise im Erzähltext sind metrisch. Die Darstellung der Dezimalzahlen und die Voreinstellung steuert das Hauptprojekt.
- Die Icognito-Wörter in `data/pokemon/unown_words.asm` benötigen ihr eigenes Alphabet. Der Anfangsbuchstabe muss der Form entsprechen. Für Umlaute stehen nur AE, OE und UE zur Verfügung. Die deutschen Wörter sind eine Anpassung an die jeweilige Initiale. Die [Vorlage der Kristall-Edition](https://www.bisafans.de/spiele/editionen/kristall/icognito.php) nutzt englische Wörter.
- Statische Beschriftungen stehen in den Karten in `gfx/pokedex/`. Die kompakten Register und Symbole in `gfx/pokedex/de_labels.asm` ersetzen gezielt einzelne Kacheln nach dem Entpacken und vor dem vorhandenen Grafiktransfer in `engine/pokedex/lcd.asm`. Das hält Kachelindizes und LCD-Interrupts stabil. Die Fundortnamen in `engine/pokedex/area.asm` werden proportional gezeichnet. Das längste Feld ist 53 Pixel breit.

## Titel und Abspann

Die 193 Titel unter `data/music_player/song_info.asm` und die 18 Herkunftsangaben unter `data/music_player/song_origins.asm` sind Textmetadaten. Die Zuordnungen zu Stücken und Urhebern bleiben erhalten. Die Titelanzeige erlaubt bis zu 19 Zeichen. Der Auswahlbildschirm formatiert zuerst die ganze Zeile mit drei Ziffern, Leerzeichen und Abschlusszeichen und kürzt sie danach. Dafür benutzt `MPLPlaceString` in `audio/music_player.asm` den vorhandenen 24-Byte-Puffer. Rollen im Abspann dürfen in `data/credits_strings.asm` mit Einrückung höchstens 20 Zeichen belegen. Namen von Mitwirkenden bleiben unverändert.

## Prüfungen

Unter Python 3.10 oder höher prüft der folgende Aufruf den deutschen Quellbaum. Der letzte Parameter ist das Verzeichnis mit den bereits eingespielten deutschen Quellen. Für die optionale Pixelprüfung mit `--vwf` wird Pillow benötigt.

```sh
python -B l10n/dex/check.py --vwf PFAD_ZUM_DEUTSCHEN_QUELLBAUM
```

Der zweite Test benötigt PyBoy, Pillow und die zur ROM gehörige RGBDS-Datei mit der Endung `.sym`. Ohne `--sym` sucht das Skript neben der ROM unter demselben Basisnamen. Zielordner für verschiedene Fassungen getrennt wählen.

```sh
python -B l10n/dex/smoke.py deutsch.gbc pruefbilder/de --all PFAD_ZUM_DEUTSCHEN_QUELLBAUM
python -B l10n/dex/smoke.py original.gbc pruefbilder/en --sym original.sym
```

Beim Prüfen der FAITHFUL-Fassung zusätzlich `--faithful` verwenden. Beide Durchläufe speichern je 44 PNG-Bilder. `--all` blättert zusätzlich durch alle 289 Arten und 103 Zusatzformen und vergleicht 784 Seiten samt Namen und Kategorien im Arbeitsspeicher mit der deutschen Fassung des Quellbaums. Bei diesem Abgleich müssen Quellen und ROM denselben Stand haben.

Das Skript arbeitet im Speicher ohne Spielstände und ohne Audioausgabe. Nach dem Kaltstart setzt es einen synthetischen Sichtungs- und Fangstand, die Einheiten und den Kartenzugang und springt über die Symboltabelle direkt in den Pokédex. Der Test deckt die Anzeige und die Navigation ab. Der natürliche Spielverlauf, die Freischaltung der Funktionen und das endgültige Bild aller 784 Seiten erfordern eigene Sichtprüfungen.

## Terminologie und Quellen

Die Einträge wurden anhand der englischen Texte des bereitgestellten Polished-Crystal-Quellstands neu formuliert. Die Platzgrenzen und geänderten Kategorien des Hacks haben Vorrang.

- Artennamen und Kategorien wurden mit den [PokéAPI-Artendaten](https://github.com/PokeAPI/pokeapi/blob/master/data/v2/csv/pokemon_species_names.csv) für die Sprach-IDs 6 und 9, der [Pokémon Database](https://pokemondb.net/pokedex/all) und der [deutschen Pokémon-Liste](https://de.wikipedia.org/wiki/Liste_der_Pok%C3%A9mon) abgeglichen. Die Kategorien stehen im Spiel einzeln und sind bei Bedarf gekürzt. Für die Ortsnamen in Titeln wurden das [Ortsverzeichnis des Projekts](../glossary/world.tsv) und die [PokéAPI-Ortsdaten](https://github.com/PokeAPI/pokeapi/blob/master/data/v2/csv/location_names.csv) herangezogen.
- Die Variantenbezeichnungen orientieren sich an [Paldea-Tauros](https://web-view.app.pokemonchampions.jp/battle/pages/events/rs177501629259kmzbny/de/pokemon.html), [Galar-Zapdos](https://swordshield.pokemon.com/de-de/expansionpass/pokemon/galarian-zapdos/), [Mewtu in Rüstung](https://pokemongo.com/de/news/armoredmewtworaids2019), [Blutmond-Ursaluna](https://www.pokemon.com/de/pokemon-sammelkartenspiel/pokemon-karten/series/sv8pt5/54/) und den [Karpador-Mustern](https://www.bisafans.de/spiele/spin-offs/karpador-jump/karpador-musterungen.php). Bei eigenen Formen des Hacks beschreiben die deutschen Bezeichnungen die Vorlage, etwa bei den Pikachu- und Arbok-Varianten.
- Die gerundeten Maße orientieren sich an den Einträgen für [Flamara](https://www.bisafans.de/pokedex/136.php), [Magby](https://www.bisafans.de/pokedex/240.php), [Paldea-Tauros](https://bulbapedia.bulbagarden.net/wiki/Paldean_Tauros) und [Dummimisel](https://www.bisafans.de/pokedex/dummimisel).
