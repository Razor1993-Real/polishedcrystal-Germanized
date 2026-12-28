# Ortsnamen, Personen und Radio

Die Tabellen und Prüfungen beziehen sich auf Polished Crystal 3.3.0. Das
[Glossar](../glossary/world.tsv) enthält englische Suchbegriffe, die deutsche
Dialogform und den jeweiligen Kontext. Namen müssen im Zusammenhang gelesen
werden. So heißt der Champ Siegfried im Englischen Lance. Der Rocket-Vorstand
Lance heißt dort Proton. Auch Todd als Telefonkontakt und Todd Snap sind
verschiedene Personen.

## Namensquellen

* Für Orte dienten die englischen und deutschen Einträge der
  [PokéAPI-Ortsliste](https://github.com/PokeAPI/pokeapi/blob/master/data/v2/csv/location_names.csv)
  mit den Sprachkennungen 9 und 6 als Ausgangspunkt. Die Zuordnung wurde mit
  PokéWiki zu [Johto](https://www.pokewiki.de/Johto),
  [Kanto](https://www.pokewiki.de/Kanto), den
  [Sinjoh-Ruinen](https://www.pokewiki.de/Sinjoh-Ruinen) und Routen wie
  [Goldgelber Wald](https://www.pokewiki.de/Goldgelber_Wald) und
  [Stürmische Küste](https://www.pokewiki.de/Stürmische_Küste) abgeglichen.
* Für die Figuren und Spielbegriffe wurden unter anderem die Seiten zu
  [Lyra](https://www.pokewiki.de/Lyra), [Maisy](https://www.pokewiki.de/Maisy),
  [Estefan](https://www.pokewiki.de/Estefan),
  [den Geschwistern Wochentag](https://www.pokewiki.de/Geschwister_Wochentag),
  [Käfersammlern](https://www.pokewiki.de/Käfersammler),
  [Kimono-Girls](https://www.pokewiki.de/Kimono-Girl),
  [Orden](https://www.pokewiki.de/Orden), [DJ Ben](https://www.pokewiki.de/DJ_Ben)
  und [PokéCom](https://www.pokewiki.de/PokéCom) herangezogen.
* Für neue Orte und spielinterne Wortspiele gibt es eigene Übertragungen,
  darunter Rosalia-Bucht, Magnettunnel und Schneegipfel. Auch Felicitas
  an der Lotterie sowie Lyras Spitznamen Endi, Feuri und Karni sind
  redaktionelle Entscheidungen. Bei gewöhnlichen Trainern und beim
  Wundertausch blieben viele Eigennamen erhalten. Einzelne Zuordnungen sind
  nicht eindeutig. Das Glossar ist keine vollständige amtliche Namensliste.
* Für den Briefauftrag wurden [Harald und Habsi](https://bulbapedia.bulbagarden.net/wiki/Webster_%28Johto%29#In_other_languages)
  abgeglichen. Der Name Kirk bei Nessie bleibt erhalten. Der Code in
  `engine/events/shuckle.asm` prüft diesen Namen bei der Rückgabe.

## Technische Grenzen

Die Orte in `data/maps/landmarks.asm` sind unkomprimiert. Die Routine
`GetLandmarkName` in `engine/overworld/landmarks.asm` kopiert sie nach
`wStringBuffer1`. Das Ortsschild in `engine/events/map_name_sign.asm`
benötigt direkt adressierbare Schriftzeichen und lässt 18 Zeichen zu.
Für die Flugliste stehen 16 Zeichen zur Verfügung. Auf der Karte heißt das
Haus der Erinnerungen deshalb kurz Gedenkhaus.

In `engine/pokegear/pokegear.asm` teilen sich PokéCom und Wandkarte die
Routine `_UpdateLandmarkName`. Neben dem Pfeil bleiben zwei Zeilen mit je
elf Zeichen. Das vorhandene Zeichen `¯` ergibt außerhalb der Karte ein
Leerzeichen. In deutschen Zusammensetzungen würde das die Schreibweise
verfälschen. Die zusätzliche Tabelle `.CompoundBreaks` legt deshalb nur für
die Karte die Trennstellen fest. Der vorhandene Bindestrich bleibt erhalten.
Bei Felsschlundhöhle beginnt die zweite Zeile direkt unter dem Pfeil, damit
alle zwölf Zeichen von „schlundhöhle“ Platz haben.

Die Zahl hinter dem Typ in `data/radio/buenas_passwords.asm` steuert über
`GetBuenasPassword` und `SpecialBuenasPassword` die Menübreite. Sie wurde
bei zwei Gruppen angepasst. Die Auswertung des Quiz, die Lotteriepreise,
die Punktevergabe und die Sendezeit bleiben unverändert. „Aprikosen“ in
Frage 4 und in Biankas Kommentar ist die beabsichtigte falsche Antwort.
Kurt verwendet Aprikokos. Die Etagenzählung beginnt im EG. In der vier
Zeichen breiten Aufzugsliste stehen Kurzformen wie 1.OG und 10OG.

Bei Kämpfen passen Klasse, Leerzeichen und Name gemeinsam in 18 Zeichen.
Die Klasse selbst hat höchstens zwölf Zeichen, der Name zehn. Duellturm
und Wundertausch speichern Namen in Feldern mit neun bzw. sieben Bytes.
Für einzelne Klassen und längere Namen sind daher Kurzformen nötig.
Die sieben deutschen Sonderzeichen belegen frühere englische Ligaturen.
Bei Li'l D wurde die Füllung um ein Byte gekürzt, weil Apostroph und l
jetzt einzeln kodiert sind.

## Prüfungen

Im Projektverzeichnis genügt für die Quellprüfung Python 3.10 oder neuer.
Für die ROM-Prüfung ist eine gleichnamige `.sym`-Datei erforderlich.
Ein anderer Symbolpfad für das deutsche Spiel lässt sich mit `--sym` angeben.

```text
python l10n/world/check.py
python l10n/world/check.py --rom deutsch.gbc
python l10n/world/check.py --rom deutsch.gbc --reference englisch.gbc --emulate
```

`--reference` vergleicht die Koordinaten aller Orte und die unveränderten
Routen sowie die Sonderanzeige mit einer englischen Referenz samt Symbolen.
`--faithful` wählt die alternative Reihenfolge von Sumpf- und Seelenorden.

`--emulate` benötigt PyBoy. Die Prüfung ruft die Kartenroutinen auf einer
Kopie der ROM im Arbeitsspeicher auf. Sie vergleicht die ersten drei Zeilen
von `wTilemap` samt Pfeil, Leerstellen und angrenzenden Feldern. Zusätzlich
werden die Routinen zum Laden der deutschen Trainerklassen, Orden und
aller 33 Auswahltexte von Buena ausgeführt. Es werden keine Spielstände
geladen oder gespeichert. Das Ergebnis belegt die geschriebenen Zeichen
und Feldgrenzen. Die Lesbarkeit der Schrift und komplette Dialogabläufe
müssen gesondert im Spiel beurteilt werden.
