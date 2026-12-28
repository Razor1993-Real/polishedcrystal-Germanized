# Pokémon Polished Crystal auf Deutsch

**Version 3.3.0 · Deutsche Fassung RC3** · [Übersetzung bearbeiten](../l10n/README.md) · [Glossare](../l10n/glossary/) · [Spielprüfung](../l10n/docs/spielpruefung.md)

Dieser Fork enthält den Spielquellcode von [Rangi42](https://github.com/Rangi42/polishedcrystal/tree/v3.3.0) und die deutsche Lokalisierung. Die Übersetzung umfasst Dialoge, Menüs, Pokédex, Attacken und Gegenstände. Die Schrift unterstützt Ä, Ö, Ü, ä, ö, ü und ß. Die Uhr zeigt die Zeit im 24-Stunden-Format.

Die englischen Spieldateien bleiben unverändert. Beim Bauen setzt das Werkzeug die deutschen Texte und Grafiken aus [`l10n/`](../l10n/) in eine temporäre Kopie ein. Ein normales `make` baut die englische Fassung.

## Deutsche Version bauen

Du brauchst Git, Python 3.13 und ein Linux-System auf x86-64 mit Bash, GNU Make, GCC, Python 3, curl, tar und xz. Unter Windows ruft das Werkzeug automatisch Ubuntu in WSL auf. Beim ersten Build lädt es RGBDS 1.0.4 bei Bedarf herunter und prüft die Datei per SHA-256.

Klone das Repository mit Git. Das ZIP von GitHub enthält die benötigte Versionshistorie nicht. Führe die Befehle in PowerShell oder unter Linux aus. Unter Linux heißt der Python-Befehl häufig `python3`.

```sh
git clone https://github.com/Razor1993-Real/polishedcrystal-Germanized.git
cd polishedcrystal-Germanized
python l10n/build.py build
```

Öffne anschließend **`l10n/out/polishedcrystal-3.3.0-de-rc3.gbc`** in einem Game-Boy-Color-Emulator. Zum Bauen brauchst du keine vorhandene ROM.

### Optional einen deutschen IPS-Patch erstellen

```sh
python l10n/build.py reference
python l10n/build.py build
```

`reference` baut und prüft die englische Version. Beim nächsten deutschen Build entsteht zusätzlich `l10n/out/polishedcrystal-3.3.0-de-rc3.ips`. Der Patch gilt für die reguläre **englische Polished Crystal 3.3.0**. Die Faithful-Variante und eine unveränderte Kristall-Edition sind als Grundlage ungeeignet.

## Texte pflegen

Die [deutsche Anleitung](../l10n/README.md) erklärt, wie du einzelne Texte änderst, Änderungen aus dem Hauptprojekt übernimmst und die Fassung im Emulator prüfst. Die [Prüfberichte](../l10n/docs/spielpruefung.md) unterscheiden zwischen dem vollständigen Spieldurchlauf der RC2 und den geprüften Strecken der RC3.

## Herkunft

Das Spiel stammt von [Rangi42 und den Mitwirkenden an Polished Crystal](https://github.com/Rangi42/polishedcrystal) und basiert auf [pret/pokecrystal](https://github.com/pret/pokecrystal). Die [englische Projektbeschreibung](../README.md) enthält weitere Informationen zum Original und zu den Mitwirkenden.
