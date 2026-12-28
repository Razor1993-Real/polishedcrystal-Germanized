# Pokémon Polished Crystal auf Deutsch

**Version 3.3.0 · Deutsche Fassung RC3** · [Übersetzung bearbeiten](../l10n/README.md) · [Glossare](../l10n/glossary/) · [Spielprüfung](../l10n/docs/spielpruefung.md)

## Auf Deutsch spielen

1. Lade den [deutschen IPS-Patch für RC3](https://github.com/Razor1993-Real/polishedcrystal-Germanized/releases/download/de-v3.3.0-rc3/polishedcrystal-3.3.0-de-rc3.ips) herunter.
2. Wende den Patch mit einem IPS-Patcher auf die reguläre englische `polishedcrystal-3.3.0.gbc` aus dem [Originalrelease](https://github.com/Rangi42/polishedcrystal/releases/tag/v3.3.0) an. Die Faithful-Variante und eine unveränderte Kristall-Edition sind als Grundlage ungeeignet.
3. Speichere das Ergebnis als neue GBC-Datei und öffne sie im Emulator. Sichere vorhandene Spielstände vor dem Wechsel.

[Prüfsummen und Hinweise zur RC3](https://github.com/Razor1993-Real/polishedcrystal-Germanized/releases/tag/de-v3.3.0-rc3) · [Alle Versionen](https://github.com/Razor1993-Real/polishedcrystal-Germanized/releases)

## Über das Projekt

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

`reference` baut und prüft die englische Version. Beim nächsten deutschen Build entsteht zusätzlich `l10n/out/polishedcrystal-3.3.0-de-rc3.ips`.

### Neue Version veröffentlichen

Veröffentliche auf GitHub ein Release oder eine Vorabversion mit einem neuen Tag wie `de-v3.3.0-rc4` am gewünschten deutschen Commit. Der [Workflow „Deutscher IPS-Patch“](https://github.com/Razor1993-Real/polishedcrystal-Germanized/actions/workflows/de-patch.yml) baut beide Fassungen, prüft den Patch und hängt ihn nach einigen Minuten unter **Assets** an. Ein Push allein veröffentlicht keine Dateien.

Für einen vorhandenen Release-Tag kannst du denselben Workflow unter **Actions → Deutscher IPS-Patch → Run workflow** auf `master` von Hand starten. Bei abweichendem Dateiinhalt bleibt der vorhandene Patch erhalten und der Lauf meldet einen Fehler.

## Texte pflegen

Die [deutsche Anleitung](../l10n/README.md) erklärt, wie du einzelne Texte änderst, Änderungen aus dem Hauptprojekt übernimmst und die Fassung im Emulator prüfst. Die [Prüfberichte](../l10n/docs/spielpruefung.md) unterscheiden zwischen dem vollständigen Spieldurchlauf der RC2 und den geprüften Strecken der RC3.

## Herkunft

Das Spiel stammt von [Rangi42 und den Mitwirkenden an Polished Crystal](https://github.com/Rangi42/polishedcrystal) und basiert auf [pret/pokecrystal](https://github.com/pret/pokecrystal). Die [englische Projektbeschreibung](../README.md) enthält weitere Informationen zum Original und zu den Mitwirkenden.
