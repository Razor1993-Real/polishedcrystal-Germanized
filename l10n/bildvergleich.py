"""Erzeuge eine eigenständige Auswahl der Bildschirmaufnahmen für die Spielprüfung."""
from base64 import b64encode
from hashlib import sha256
from html import escape
from pathlib import Path
import csv


OUT = Path(__file__).resolve().parent / "out"
TRIP = OUT / "reise-rc2"
FINAL = OUT / "abnahme-rc3"
PRE = OUT / "zusatz-alph-rc3"
ROM = OUT / "polishedcrystal-3.3.0-de-rc3.gbc"


def scene(path, title, detail):
    picture = b64encode(path.read_bytes()).decode("ascii")
    return (f'<figure><img src="data:image/png;base64,{picture}" width="160" height="144" '
            f'alt="{escape(title)}"><figcaption><b>{escape(title)}</b>{escape(detail)}</figcaption></figure>')


def group(heading, pictures):
    return '<section><h2>' + escape(heading) + '</h2><div class="grid">' + "".join(
        scene(*p) for p in pictures) + '</div></section>'


def main():
    new = FINAL / PRE.name
    rows = list(csv.reader((FINAL / "gesamt.tsv").open(encoding="utf8"), delimiter="\t"))
    total, same, labels, gate = map(int, rows[-1][2:6])
    runs = len(rows)-2
    checks = [
        group("Die drei Spitznamen bei Lyra", [
            (FINAL / "release-feuer-rc3/labor/Dialog-Endi.png", "Endi", "Bei der Wahl von Feurigel erhält Lyra ein Endivie."),
            (FINAL / "release-wasser-rc3/Neustart-14350.png", "Feuri", "Bei der Wahl von Karnimani erhält Lyra ein Feurigel."),
            (FINAL / "release-endivie-rc3/03-Karni-Spitzname.png", "Karni", "Bei der Wahl von Endivie erhält Lyra ein Karnimani."),
        ]),
        group("Das Fragezeichen im Pokédex", [
            (PRE / "Unbekannt.png", "Vorher", "Die englische Aufschrift gehörte zur Grafik."),
            (new / "Unbekannt.png", "Icognito-Dex", "Die deutsche Aufschrift sitzt unter dem Fragezeichen."),
            (new / "NormalUnbekannt.png", "Johto-Dex", "Beide Ansichten laden dieselben Kacheln."),
            (new / "Geloest.png", "Das Kabuto-Rätsel", "Alle 16 Teile wurden per Tastendruck eingesetzt."),
            (new / "Gefangen.png", "Der Fang", "In der Halle begegnet der Spieler Icognito."),
            (new / "FormJ.png", "Entdeckte Form", "Form J ist vor und nach der Korrektur pixelgleich."),
        ]),
        group("Gegenstände und Kampfnachrichten", [
            (OUT / "x-alt-rc3/Einsatz.png", "Vorher", "Der Name des Statuswerts ersetzte den Namen des Items."),
            (FINAL / "x-neu-rc3/Einsatz.png", "Nachher", "X-Angriff wird beim Einsatz richtig benannt."),
            (FINAL / "x-neu-rc3/Status.png", "Folgemeldung", "Die Erhöhung des Statuswerts bleibt unverändert."),
            (FINAL / "release-wasser-rc3/Anzeige-206381.png", "Rocket-Rüpel", "Beide Trainerklassen im Brunnen verwenden den Bindestrich."),
            (FINAL / "release-feuer-rc3/Geld-109023.png", "Preisgeld", "Das Währungszeichen steht auch beim Sparen vor dem Betrag."),
            (FINAL / "release-endivie-rc3/15-Traegt-jetzt-Sinelbeere.png", "Getragenes Item", "Endivie erhält die Sinelbeere auf Route 29."),
        ]),
        group("Der PC in Azalea", [
            (TRIP / "248-pc.png", "RC2 nach der Liga", "Das letzte C überdeckte den Rand."),
            (FINAL / "zusatz-pc-rc3/PC.png", "RC3 vor der Liga", "Rechts von „Eichs PC“ bleiben fünf Zeichen frei. Die Ruhmeshalle fehlt vor der Liga."),
            (FINAL / "zusatz-pc-rc3/PC-Eich.png", "Auswahl", "Auch der Auswahlpfeil lässt das Menü intakt."),
        ]),
        group("Ein Feld Unterschied am Nordtor", [
            (PRE / "Nordtourist-216049.png", "Vor der Grafikänderung", "Alex steht auf Feld 6, 5."),
            (OUT / "nordtor-rc3/zusatz-alph-rc3/Nordtourist-216049.png", "Nach der Grafikänderung", "Alex steht auf Feld 5, 5. Der Besucher läuft umher."),
            (OUT / "nordtor-rc3/zusatz-alph-rc3/Nordtourist-216625.png", "Letzte Seite", "Alle Gesprächsseiten im unteren Bildbereich sind pixelgleich."),
        ]),
        group("Hauptreise in RC2", [
            (TRIP / "324-pass.png", "Johto", "Alle acht Orden."),
            (TRIP / "325-pass.png", "Kanto", "Alle acht weiteren Orden."),
            (TRIP / "326-pass.png", "Trainerpass", "Zwölf Stunden und 57 Minuten Spielzeit."),
            (TRIP / "Duell-2350645.png", "Silberberg", "Nach dem Sieg über Rot gibt es das Geheimticket."),
            (TRIP / "173-gruen-sieg.png", "Nabelfels", "Der Sieg über Grün führt zum dritten Abspann."),
            (TRIP / "Szene-2685560.png", "Zeitreise", "Nach Giovanni und Mewtu übergibt Lyra die Rüstung."),
        ]),
    ]
    doc = """<!doctype html><html lang="de"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Polished Crystal · Deutsche Spielprüfung</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#181e32;background:#f4f4f0;font:16px/1.53 system-ui,sans-serif}
main{width:min(1100px,94%);margin:2em auto}header,footer{background:#192744;color:white;padding:clamp(20px,4vw,48px);border-radius:16px}
h1,h2{line-height:1.15;letter-spacing:-.03em}h1{font-size:clamp(32px,5vw,58px);margin:.3em 0}
h2{font-size:clamp(24px,3vw,32px);margin:1.4em 0 .62em}header p{max-width:76ch}
small{color:#9fe6d3;font-weight:bold;letter-spacing:.08em}a{color:inherit;text-underline-offset:.2em}
nav{display:flex;flex-wrap:wrap;gap:12px 25px;margin-top:1.5em;color:#9fe6d3}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
figure{background:white;border:1px solid #d5dadf;margin:0;padding:13px;border-radius:12px}
img{image-rendering:pixelated;width:100%;height:auto;max-width:320px;display:block;margin:auto}
figcaption{padding:10px 4px 4px;font-size:15px}b{display:block;font-size:18px}
footer{margin-top:30px;overflow-wrap:anywhere}code{color:#9fe6d3}
@media(max-width:740px){.grid{grid-template-columns:1fr}figure{max-width:355px;width:100%;margin:auto}}
</style><main><header><small>POLISHED CRYSTAL &nbsp; / &nbsp; 3.3.0 DE RC3</small>
<h1>Spielprüfung in Bildern</h1>
<p>Die vollständige Hauptreise mit Alex entstand in RC2. Für die korrigierte RC3 wurden die hier gezeigten Strecken ab „Neues Spiel“ mit Tasten und Wartepausen geprüft. Jede Aufnahme zeigt den unveränderten Bildschirm des Emulators.</p>
""" + f"""<p>{runs} Tastenfolgen mit {total:,} emulierten Bildern. Von {same+labels+gate:,} Bildpaaren stimmen {same:,} pixelgenau überein. {labels} zeigen die neue Beschriftung und {gate} einen Positionsunterschied am Nordtor.</p>""".replace(",", ".") + """
<nav><a href="reise-rc2/chronik.html">Zur Hauptreise</a><a href="../docs/spielpruefung.md">Prüfbericht</a>
<a href="dialogabdeckung-rc3.tsv">Dialogbelege</a><a href="abnahme-rc3/gesamt.tsv">Bildvergleich</a></nav></header>
""" + "".join(checks) + f"""<footer>SHA-256 der deutschen RC3<br><code>{sha256(ROM.read_bytes()).hexdigest()}</code></footer></main></html>"""
    dest = OUT / "Spielpruefung.html"
    dest.write_text(doc, encoding="utf8")
    print(dest, doc.count("<figure>"), "Bilder")


if __name__ == "__main__":
    main()
