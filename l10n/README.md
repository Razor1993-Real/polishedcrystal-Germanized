# Pokémon Poliertes Kristall

[Deutsche Version bauen](../.github/README.md) · [Prüfbericht RC3](docs/spielpruefung.md) · [Dateiprüfung](docs/dialogpruefung.tsv) · [Quellennachweis der Kartendialoge](docs/quellen-dialoge.tsv)

Die reguläre [Version 3.3.0](https://github.com/Rangi42/polishedcrystal/releases/tag/v3.3.0) bildet die Grundlage der deutschen Fassung. Das Verzeichnis `l10n/` enthält die deutschen Kataloge, Schriften, Grafiken, Glossare und Prüfwerkzeuge. `basis.txt` nennt den Stand der englischen Quellen, auf den die Kataloge abgestimmt sind. Die Befehle in dieser Anleitung laufen im Stammverzeichnis des geklonten Forks.

## Spielen

Nach dem [Build](../.github/README.md) öffnest du `l10n/out/polishedcrystal-3.3.0-de-r2.gbc` in einem Game-Boy-Color-Emulator. Unter Windows startet [Spielen-3.3.0.cmd](Spielen-3.3.0.cmd) die Revision 2 in PyBoy, wenn du die unten beschriebene Python-Umgebung eingerichtet hast. Die Pfeiltasten bewegen die Spielfigur. A und S entsprechen A und B, Eingabe ist Start und die Rücktaste ist Select.

Lyra nennt ihr Endivie **Endi**, ihr Feurigel **Feuri** und ihr Karnimani **Karni**. Die drei Namen sind im [Weltglossar](glossary/world.tsv) mit `lyra_nickname` markiert. Zu den Namen gehören der Dialog in `maps/ElmsLab.asm`, die Daten in `engine/phone/scripts/lyra.asm` und alle 15 Teams in `data/trainers/parties.asm`. Die eigene freie Spitznameneingabe bleibt erhalten.

Der [BPS-Direktpatch für Version 3.3.0](https://github.com/Razor1993-Real/polishedcrystal-Germanized/releases/tag/de-v3.3.0-r2) wird in einem Schritt auf Pokémon Crystal USA 1.0 (CRC32 `EE6F5188`) angewendet. Er enthält das Spielupdate und die Übersetzung. Revision 2 trägt im Spiel den deutschen Titel „Poliertes Kristall“.

Für die erste Runde empfiehlt sich ein neues Spiel. Alte Namen und Briefe mit englischen Apostroph-Ligaturen können an den entsprechenden Stellen deutsche Sonderzeichen zeigen. Einzeln geschriebene Apostrophe bleiben erhalten. Wer den Brief von Route 35 bereits in der englischen Version abgeholt hat, sollte ihn dort auf Route 31 abgeben. Das Spiel prüft den Wortlaut. PyBoy kann beim manuellen Spielen Dateien neben der ROM ablegen. Spielstände aus `out` gesondert sichern.

## Änderungen aus dem Hauptprojekt übernehmen

Im Fork zeigt `origin` auf die deutsche Fassung. Richte einmalig `upstream` für das englische Projekt ein.

```sh
git remote add upstream https://github.com/Rangi42/polishedcrystal.git
```

Sichere deine eigenen Änderungen in einem Commit, bevor du den neuen Stand übernimmst. Mit den folgenden Befehlen kannst du die Änderungen zuerst prüfen.

```sh
git fetch upstream
git log --oneline HEAD..upstream/master
python l10n/build.py ansicht --ref upstream/master
```

Öffne `l10n/out/Redaktion.html` im Browser. Unter **Upstream** findest du die englischen Änderungen und die betroffenen Dateien. Die Suche zeigt die bisherige Übersetzung. Wenn du den geprüften Stand übernehmen willst, führe die folgenden Befehle aus.

```sh
git merge upstream/master
python l10n/build.py update
```

Bei unveränderten Texten, passenden Ankern und unveränderten Grafikquellen aktualisiert `update` nur `basis.txt`. Bei Änderungen erzeugt das Werkzeug die folgenden vier Ansichten in `l10n/pruefung`.

| Unterordner | Inhalt |
|---|---|
| `alt` | Englisch vor dem Update |
| `neu` | Englisch nach dem Update |
| `bisher` | Deutsche Fassung vor dem Update |
| `bearbeiten` | Deutsche Arbeitsfassung mit übernommenen Codeänderungen |

**Nur in `bearbeiten` schreiben.** Prüfe die geänderten Stellen anhand von aenderungen.diff (`out/aenderungen.diff`). Neue Dialoge können dort noch englisch sein. Bei einem Konflikt stehen der neue englische Text, das bisherige Original und deine Übersetzung zwischen Git-Markierungen. Ersetze den ganzen markierten Block durch die gewünschte Fassung. Wenn Upstream eine Datei gelöscht oder umbenannt hat, ist die alte Fassung in `bisher` verfügbar. Übertrage noch benötigte Texte in die neue Datei. Beim Bestätigen entfallen Kataloge für gelöschte Dateien.

Bei neuen englischen Texten, die wortgleich in der neuen Fassung stehen, weist das Werkzeug auf die Fundstellen hin. Falls etwa ein Eigenname bewusst gleich bleibt, kann die betroffene Datei per `resolve --original-behalten maps/NAME.asm` bestätigt werden. Änderungen an Variablen werden auch dann gemeldet, wenn der übrige Text unverändert ist.

Wenn es einen Prüfauftrag gibt, schließe ihn so ab.

```powershell
python l10n/build.py resolve
git diff --stat -- l10n/
git diff -- l10n/de/
```

`resolve` kontrolliert die Revision, offene Konfliktmarkierungen, parallele Katalogänderungen und die bytegetreue Wiederanwendung der bearbeiteten Fassung. Die Prüfkopie wird unter `out/abgeschlossen-*` archiviert. Bei einer offenen Prüfung bleiben die Entwürfe erhalten. Für einen Abbruch verschiebe den gesamten Ordner `pruefung` an einen Sicherungsort. Anschließend kann die Prüfung erneut begonnen werden.

`GRAFIK` weist auf eine geänderte Bildquelle hin. Dann die betroffene Grafik und ihren deutschen Zuschnitt in `font` oder `dateien` prüfen. Danach `python l10n/build.py update --grafik-geprueft PFAD` mit dem gemeldeten Quellpfad ausführen. Für mehrere betroffene Grafiken die Option wiederholen. Neue Formate, andere Speichergrenzen oder geänderte Makros können technische Anpassungen erfordern.

## Nur einen eigenen Text ändern

Die Redaktionsansicht enthält einen kopierbaren Befehl je Datei. Beispiel für das Ortsschild von Neuborkia bei `NewBarkTownSignText`.

```powershell
python l10n/build.py edit --file maps/NewBarkTown.asm
```

Bearbeite `l10n/pruefung/bearbeiten/maps/NewBarkTown.asm` im Editor und speichere in UTF-8. Mehrere Dateien können mit mehreren `--file`-Argumenten gleichzeitig geöffnet werden. In den meisten Dialogen sind 18 Zeichen pro Zeile möglich. `#mon` belegt sieben, `<PLAYER>` bis zu sieben und ein Pokémon-Spitzname bis zu zehn Zeichen. `line` setzt die zweite Zeile, `cont` scrollt, `para` öffnet eine neue Seite. Variablen, Verzweigungen und Endmarken wie `@`, `done` und `prompt` beachten.

```powershell
python l10n/build.py resolve
python l10n/build.py check
python l10n/sprache.py
..\.venv\Scripts\python.exe l10n/build.py test
python l10n/build.py build
..\.venv\Scripts\python.exe l10n/build.py emulate
python l10n/build.py ansicht
```

`sprache.py` sucht im angewendeten Katalog des in `basis.txt` vermerkten Stands nach englischen Wörtern. Die Ergebnisliste (`out/englisch.tsv`) enthält die Fundstellen in den deutschen Quellen und kennzeichnet neue Treffer mit „prüfen“. Die [Referenzliste](docs/englisch-geprueft.tsv) erklärt die bereits gesichteten Begriffe. Wortgleiche Texte (`out/wortgleich.tsv`) stehen separat, denn viele Orts- und Personennamen heißen in beiden Sprachen gleich. Die Suche liest den zuletzt übernommenen Katalog. Änderungen in einer noch offenen Arbeitsfassung werden erst nach `resolve` berücksichtigt. Beim Übernehmen einer neuen Spielversion kannst du die übersetzten Dateien mit `git diff -- l10n/` überprüfen.

```sh
git status --short
git add l10n/basis.txt l10n/de
git commit -m "Deutsche Dialoge aktualisieren"
```

Änderungen an Glossaren, Grafikdateien und Werkzeugen kannst du vor dem Commit gezielt mit `git add` aufnehmen.

## Testumgebung einrichten

Die Tests verwenden [PyBoy](https://github.com/Baekalfen/PyBoy) und Pillow. Die Werkzeuge wurden mit Python 3.13 getestet. Unter Windows kannst du die benötigte Umgebung für die Tests und den Starthelfer in PowerShell einrichten.

```powershell
python -m venv ..\.venv
..\.venv\Scripts\python.exe -m pip install -r l10n/requirements.txt
```

Unter Linux kannst du die Abhängigkeiten in einer aktiven Python-Umgebung mit `python -m pip install -r l10n/requirements.txt` installieren. Verwende dann durchgehend `python` für die folgenden Befehle.

Unter Windows baut `build.py` mit Ubuntu in WSL, unter Linux direkt mit Bash. Benötigt werden eine x86-64-Umgebung mit Bash, GNU Make, GCC, Python 3, curl, tar und xz. Die Version der [RGBDS-Werkzeuge](https://github.com/gbdev/rgbds/releases) richtet sich nach `.rgbds-version`. Das Skript unterstützt 1.0.4 und 1.0.5 und überprüft beim Download die SHA-256-Prüfsumme. Beim ersten Bau ist dafür Internetzugriff nötig.

```powershell
python l10n/build.py reference
python l10n/build.py build
..\.venv\Scripts\python.exe l10n/build.py test
..\.venv\Scripts\python.exe l10n/build.py emulate
Push-Location l10n
python -m unittest discover -s tests
Pop-Location
```

- `reference` baut den englischen Tag und prüft ihn gegen die bekannte Release-Prüfsumme. Außerdem entstehen die englische Symboltabelle und die Grafiken für den Vergleich.
- `build` verwendet den gewählten Git-Commit, standardmäßig `HEAD`. Commits, die ausschließlich die Übersetzung und die deutsche Projektbeschreibung betreffen, behalten die bisherige Spielversion. Lokale Änderungen am englischen Spielcode fließen erst nach einem Commit ein. Der Build entpackt die Quellen in einen temporären Ordner und trainiert die vorhandene Textkompression mit den deutschen Texten. Er prüft die gespeicherten Segmente, die ROM-Größe und die Prüfsumme.
- `bps` baut die geprüfte englische Referenz und die deutsche Fassung. Anschließend erstellt es den [BPS-Direktpatch für Crystal USA](usa/README.md). Nur diese Datei wird im Release veröffentlicht. Der frühere Befehl zur Erzeugung eines IPS für die englische Polished Crystal bleibt über `python l10n/build.py ips` lokal verfügbar.
- `test` prüft die zusammengesetzten deutschen Quellen. `emulate` prüft die zuvor gebaute ROM und erzeugt die Bilder. Die beiden Sprachfassungen laufen dabei parallel. Die Tests starten das Spiel neu, prüfen Menü- und Telefonabläufe, laden alle Karten und spielen gezielt Kämpfe durch. Nach Textänderungen vor dem Emulatortest neu bauen. Die Befehle einzeln nacheinander ausführen, da sie dasselbe Arbeitsarchiv verwenden. `ansicht` erstellt anschließend die aktuelle Vorschau der Texte und Vergleichsbilder.
- `source` schreibt die Bauvorlage `out/input.tar`. Beim Entpacken mit `tar` überschreiben die späteren deutschen Einträge die Originale. Die konkreten Grafikänderungen und das neue Kompressionsmodell entstehen beim anschließenden Build.
- `check --ref upstream/master` liefert bei Prüffällen einen Fehlerstatus für automatisierte Abläufe. `ansicht --ref upstream/master` erzeugt auch bei offenen Texten einen lesbaren Bericht.
- Auf Ständen nach dem Tag heißt die Datei `polishedcrystal-<Commit>-de.gbc`. Die Ausgabe für 3.3.0 bleibt erhalten. Der Starthelfer ist ausdrücklich für 3.3.0 bestimmt.

## Spielprüfung

Der [Prüfbericht](docs/spielpruefung.md) dokumentiert einen vollständigen Durchlauf der RC2 sowie kürzere Prüfstrecken der RC3. Die [Dialogauswertung](docs/abdeckung.md) unterscheidet im Spiel beobachtete Texte und manuell geprüfte Quellen. Historische Spielstände, lokale Aufnahmen und Protokolle unter `l10n/out/` gehören nicht zum Quellcode. `chronik.py`, `abdeckung.py` und `kaltstart.py` setzen für die damaligen Auswertungen zusätzliche lokale Daten voraus.

## Glossare und Fachbereiche

| Bereich | Referenz | Erläuterung |
|---|---|---|
| Pokémon und Formen | [Arten](glossary/pokemon.tsv) und [Formen](dex/forms.tsv) | [Pokédex](dex/README.md) |
| Gegenstände | [Items](glossary/items.tsv) | [Beutel, PC und Deko](items/README.md) |
| Kampf | [Attacken und Fähigkeiten](glossary/moves.tsv) | [Namen, Typen und Effekte](moves/README.md) |
| Spielwelt | [Orte und Namen](glossary/world.tsv) | [Karten, Trainer und Radio](world/README.md) |

Die Glossare dienen als Vergleich und werden durch Fachprüfungen verwendet. Für einen sichtbaren Namenswechsel auch die zugehörigen Quelltexte und gegebenenfalls die Sortierung anpassen. Weitere Hinweise zu Textquellen, eigenen Ergänzungen, Testumfang und offenen Szenen stehen im [Prüfbericht](docs/pruefung.md).
