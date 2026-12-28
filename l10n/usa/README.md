# Direktpatch für Pokémon Crystal USA 1.0

Im Projektverzeichnis erstellt `python l10n/build.py bps` die deutsche ROM und den BPS-Direktpatch. Unter Windows laufen die Linux-Werkzeuge in WSL. Neben den [Build-Abhängigkeiten](../../.github/README.md) werden Git und G++ unter Linux benötigt. Der erste Lauf holt die festgelegten Versionen von [Floating IPS](https://github.com/Sir-Walrus/Flips/tree/ff216a75df0987047a67d7923567dc4482ce07ac) und [python-bps-continued](https://github.com/tcprescott/python-bps-continued/tree/ba67afa7ac22b91f51667f414454389483ff6367) in den lokalen Cache.

## Wie der Build ohne Original-ROM funktioniert

Der BPS-Patcher liest beim Anwenden Daten aus der originalen US-Ausgabe. [blocks.tsv](blocks.tsv) enthält nur Positionen und Längen von Blöcken, die auch in der geprüften englischen Polished Crystal 3.3.0 vorkommen. Eine Zeile beschreibt zwei Startpositionen ab Byte null und eine Länge in Bytes. Die Liste wurde einmalig mit Floating IPS aus den beiden lokal geprüften Dateien ermittelt. Es werden nur identische Blöcke von mindestens 16 Byte berücksichtigt.

1. Das Werkzeug baut die englische Referenz und die deutsche Ziel-ROM aus dem Quellcode. Es prüft die SHA-256-Summe der Referenz.
2. Aus der Referenz und der Tabelle entsteht ein Hilfspuffer. Eine Maske markiert alle bekannten Stellen. Das Werkzeug prüft die gemeinsame SHA-256-Summe von Puffer und Maske.
3. Floating IPS sucht wiederverwendbare Daten. Jede vorgeschlagene Kopie aus einem unbekannten Bereich wird vollständig durch die Bytes der deutschen Ziel-ROM ersetzt. Die BPS-Datei erhält die Prüfsumme der **originalen US-Ausgabe**.
4. Eine zweite Auswertung des fertigen Patches prüft alle Quellzugriffe, die Prüfsummen und jedes Byte der Ausgabe. GitHub Actions gibt nur den BPS-Patch an den Upload weiter.

Der Index ist an die interne Referenz 3.3.0 gebunden. Bei einem Wechsel dieser Referenz muss er erneut gegen die echte Original-ROM geprüft werden. Die deutsche Zielversion kann sich unabhängig davon ändern.

## Zusätzliche Prüfung mit der Original-ROM

Lege für diese optionale Prüfung eine eigene Kopie der US-Version 1.0 neben das Projektverzeichnis. Führe nach dem Build in Bash oder WSL im Projektverzeichnis Folgendes aus.

```bash
bash l10n/usa/release.sh --original "../Pokemon - Crystal Version (USA).gbc" --check-index \
  l10n/out/referenz.gbc l10n/out/polishedcrystal-3.3.0-de-rc3.gbc \
  l10n/out/polishedcrystal-3.3.0-de-rc3-usa.bps
```

Der Befehl überprüft die Originaldatei, erzeugt die Blockliste erneut im Speicher und vergleicht sie mit dem gespeicherten Index. Anschließend wendet er den BPS-Patch auf die Originaldatei im Speicher an und vergleicht das Ergebnis mit der gebauten deutschen ROM.

| Datei | SHA-256 |
| --- | --- |
| Crystal USA 1.0 (CRC32 `EE6F5188`) | `d6702e353dcbe2d2c69183046c878ef13a0dae4006e8cdff521cca83dd1582fe` |
| Englische Referenz 3.3.0 | `6404f67c8130240264456de99519c806e375f7b10e7a54026a92109a182dd2b2` |
| Deutsche RC3 | `9d1d45815023234999cf0420af8a69f04607894e0c1c16f4307fb8d0b93688dc` |
