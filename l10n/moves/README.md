# Kampfbegriffe, Statusansicht und Duellturm

## Quellen

Die Ausgangsversion ist Polished Crystal v3.3.0, Git-Stand `d5c619d`. Die Namen im [Glossar](../glossary/moves.tsv) sind nach der Reihenfolge der englischen Spieltabellen geordnet. `en` ist die im Hack sichtbare Schreibweise, `de` die Anzeige im deutschen Spiel. Die Spalten `reference_en`, `reference_de` und `pokeapi_id` ermöglichen bei zugeordneten Namen den Vergleich mit den Referenzdaten. Ein leerer ID-Eintrag kennzeichnet eigene Zuordnungen. Bei `Psychic` entscheidet die Kategorie zwischen der Attacke Psychokinese und dem Typ Psycho.

Die deutschen Bezeichnungen stammen aus den [PokéAPI-Tabellen](https://github.com/PokeAPI/pokeapi/tree/acf7a9d3a061c6865648e8dc6ce970ae664962fc/data/v2/csv) mit den Sprachkennungen 6 für Deutsch und 9 für Englisch. Verwendet wurden `move_names.csv`, `ability_names.csv`, `nature_names.csv`, `type_names.csv`, `egg_group_prose.csv` und `stat_names.csv`. Die 30 Charaktermerkmale orientieren sich an `characteristic_text.csv`. Ausschlaggebend ist jeweils die Zuordnung zur englischen Zeichenkette, da die Reihenfolge der IDs von der Anordnung im Hack abweicht.

Die drei Beschreibungen jedes Duellturm-Gegners orientieren sich am englischen Quelltext und den verfügbaren deutschen Kristall-Vergleichstexten. Namen und Orte folgen dem [Weltglossar](../glossary/world.tsv). Viktor und Distmar sowie die Hinweise für die Leihteams wurden direkt für diesen Hack übersetzt.

## Entscheidungen für diese Version

- Die [frühere Bezeichnung Giftblick](https://www.pokewiki.de/Schlangenblick) und der [frühere Name Wertewechsel](https://www.pokewiki.de/F%C3%A4higkeitstausch) passen in die zwölf Zeichen breiten Attackenfelder. Die heutigen Namen Schlangenblick und Fähigkeitstausch überschreiten diese Grenze.
- Kraftsnack vereint die Heilaktionen von Weichei und Milchgetränk. Furienschlag umfasst auch die Attacke Kratzfurie. Heillicht bezeichnet die je nach Typ und Tageszeit gezeigten Wetterheilungen. Die Zuordnungen folgen `CHANGELOG.md`, `data/pokemon/fury_attack_users.asm`, `engine/items/item_effects.asm` und `engine/battle/move_effects/healinglight.asm`.
- Die Standardvariante verwendet Durchbruch, Amphibien, Fische und Wirbellose. Die Variante FAITHFUL behält Zertrümmerer und Wasser 1 bis 3. Nur die alphabetische Anzeigereihenfolge in `data/moves/tmhm_order.asm` wurde neu sortiert. TM- und VM-Nummern, Lernbarkeit und Spielstanddaten bleiben erhalten.
- Die Kurztexte beschreiben die Mechanik aus `data/moves/moves.asm`, `data/moves/effects.asm`, `engine/battle/effect_commands.asm`, `engine/battle/move_effects/` und `engine/battle/abilities.asm`. Bei Widersprüchen zu den englischen Kurztexten hat die Implementierung Vorrang. So ist der Initiativeanstieg durch Nitroladung regulär sicher. Fadenschuss senkt die Initiative stark. Wickel legt ohne verlängerndes Item vier bis fünf Runden fest. Teleport ermöglicht im Trainerkampf einen Wechsel. Robustheit setzt volle KP voraus. Zugabe erzwingt die Wiederholung der letzten Attacke, ohne die veraltete Angabe von zwei bis sechs Runden.
- Die Beschreibungen sind Kurzfassungen für den Kampf. Einzelne Nebeneffekte, Ausnahmen und Wahrscheinlichkeiten passen teils nicht in die zwei verfügbaren Zeilen. GFT, PAR, SLF und BRT entsprechen den Statuskürzeln des Spiels.

## Prüfung

Mit Python 3 und Pillow genügt im Quellverzeichnis `python l10n/moves/check.py`. Das Skript arbeitet lokal und prüft beide Varianten.

- `home/names.asm` liest die mit `li` abgeschlossenen Attackennamen in den Namenspuffer. Die zwölf sichtbaren Zeichen lassen ein Byte für das Ende frei. Die alphabetische Anzeige prüft das Skript für alle 75 TMs und sechs VMs.
- Für `engine/battle/ability_gfx.asm` werden die proportionalen Breiten wie in `tools/vwf.c` aus dem Graumuster der Schriftdateien und den überschriebenen Umlautbreiten in `engine/gfx/vwf.asm` ermittelt. Das Maximum ist Mega-Solarladung mit 75 von 80 Pixeln. In der Statusansicht sind es höchstens 16 Zeichen je Name.
- Die Tabellen für Typen, Ei-Gruppen und Wesen verwenden vorwärts gerichtete Ein-Byte-Abstände. Das Skript berechnet jeden Abstand und prüft alle Namenslisten gegen das Glossar.
- `PrintMoveDesc` und `PrintAbilityDescription` erhalten zwei Zeilen zu höchstens 18 Zeichen. Die Charaktermerkmale auf der orangefarbenen Statusseite haben drei Zeilen zu höchstens zehn Zeichen. Das Skript vergleicht auch die Namen der Zeigerziele und die Anzahl der Verweise.
- `engine/events/battle_tower/trainer_text.asm` speichert den gewählten Dialogindex, damit nach dem Kampf die passende Antwort erscheint. `Loss` bezeichnet eine Niederlage der spielenden Person. Die Tests prüfen alle 126 Verweise und die acht Hinweise aus `engine/events/battle_tower/battle_tower.asm` mit bis zu sieben Zeichen für den Spielernamen, zehn für den Pokémon-Namen, zwölf für eine Attacke, sieben für einen Typ und zwei Ziffern für Distmars Prozentwert.

Die statischen Prüfungen decken Zeichenlängen und Tabellenstrukturen ab. Für einen visuellen Vergleich bleiben insbesondere das Kampfbanner, die Zusammenfassung, die alphabetische TM-/VM-Anzeige und die Dialoge mit variablen Namen im Emulator zu prüfen.
