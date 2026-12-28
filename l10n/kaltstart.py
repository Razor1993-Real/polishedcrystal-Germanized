"""Spiele die RC3-Eingabeprotokolle erneut und vergleiche jede Bildaufnahme.

Erfordert die deutschen ROM- und Symboldateien sowie die unveränderten
Laufordner aus dem Prüfpaket in out. Verwendet keine Zustandsabbilder.
"""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import argparse
import csv
import json
import re
import time

from PIL import Image, ImageChops
from pyboy import PyBoy

OUT = Path(__file__).resolve().parent / "out"
BEFORE = "c200ff235ccff2d61f207006d04d104e371e84680af30aa287fb432faf447d4b"
ROM = OUT / "polishedcrystal-3.3.0-de-rc3.gbc"
BUTTONS = {"a", "b", "start", "select", "up", "down", "left", "right"}
VALUES = ("wMapGroup", "wMapNumber", "wXCoord", "wYCoord", "wBattleMode",
          "wPartyMon1Level", "wJohtoBadges", "wKantoBadges")


def compare(args):
    folder, dest = args
    name = folder.relative_to(OUT).as_posix()
    inputs = folder / "eingaben.jsonl"
    log = iter(map(json.loads, inputs.read_text(encoding="utf8").splitlines()))
    header = next(log)
    if header["sha256"] != BEFORE or header["start"] != "Kaltstart":
        raise ValueError(f"{name} hat eine andere Ausgangsfassung")
    raw = ROM.read_bytes()
    target = dest / name
    target.mkdir(parents=True, exist_ok=True)
    symbols = {label: (int(bank, 16), int(addr, 16)) for bank, addr, label in re.findall(
        r"^(\w+):(\w+) (\S+)$", ROM.with_suffix(".sym").read_text("utf8"), re.M)}
    positions = [symbols[k] for k in VALUES]
    game = PyBoy(BytesIO(raw), window="null", sound_emulated=False, log_level="ERROR")
    game.set_emulation_speed(0)
    mem = game.memory
    steps = count = frame = nr = changes = 0
    deviation = ""
    try:
        with (target / "eingaben.jsonl").open("x", encoding="utf8") as rec, \
                (target / "bilder.tsv").open("x", encoding="utf8", newline="") as file:
            table = csv.writer(file, delimiter="\t", lineterminator="\n")
            table.writerow(["Frame", "Bild", "Geänderte Pixelregion", "SHA-256 RGB"])
            print(json.dumps(dict(rom=ROM.name, sha256=sha256(raw).hexdigest(),
                                  start="Kaltstart", time=time.time(),
                                  quelle=sha256(inputs.read_bytes()).hexdigest())), file=rec)
            for item in log:
                if isinstance(item, list):
                    end, buttons, duration, hold, *expected = item
                    if frame + duration != end or not 1 <= duration <= 7200:
                        raise ValueError(f"Zeitlücke bei {end}")
                    if buttons:
                        for button in buttons.split("+"):
                            if button not in BUTTONS:
                                raise ValueError(button)
                            game.button(button, delay=hold)
                            count += 1
                    game.tick(duration, True, False)
                    frame = end
                    steps += 1
                    actual = [mem[b, a] if 0xd000 <= a < 0xe000 else mem[a] for b, a in positions]
                    print(json.dumps([frame, buttons, duration, hold, *actual]), file=rec)
                    if actual != expected and not deviation:
                        deviation = f"Bild {frame} erwartet {expected}, erreicht {actual}"
                        game.screen.image.save(target / "Abweichung.png")
                        # Eine versetzte Person kann sich weiterhin ansprechen lassen.
                        # Weitere Bilder vergleichen und die Abweichung melden.
                elif "bild" in item:
                    label = item["bild"]
                    if not re.fullmatch(r"[\w-]+", label) or item["frame"] != frame:
                        raise ValueError(f"Unpassender Bildverweis {label} bei {frame}")
                    path = label + ".png"
                    with Image.open(folder / path) as old:
                        image = game.screen.image.convert("RGB")
                        area = ImageChops.difference(old.convert("RGB"), image).getbbox()
                    table.writerow([frame, label, area or "", sha256(image.tobytes()).hexdigest()])
                    image.save(target / path)
                    print(json.dumps(dict(frame=frame, bild=label), ensure_ascii=False), file=rec)
                    nr += 1
                    changes += int(bool(area))
    finally:
        game.stop(save=False)
    result = (name, frame, steps, count, nr, changes, deviation)
    print(*result, flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ziel", type=Path, default=OUT / "abnahme-rc3")
    parser.add_argument("--prozesse", type=int, default=4)
    parser.add_argument("--lauf", action="append", help="Nur den angegebenen Unterordner abspielen")
    args = parser.parse_args()
    folders = [p for pattern in ("zusatz-*-rc3", "release-*-rc3", "x-neu-rc3")
               for p in OUT.glob(pattern) if (p / "eingaben.jsonl").exists()]
    folders.append(OUT / "release-feuer-rc3/labor")
    if args.lauf:
        folders = [p for p in folders if p.relative_to(OUT).as_posix() in args.lauf]
        if len(folders) != len(set(args.lauf)):
            raise SystemExit("Mindestens ein Lauf fehlt.")
    folders.sort(key=lambda p: -(p / "eingaben.jsonl").stat().st_size)
    # Niemals bestehende Fortschritts- oder Bildprotokolle überschreiben.
    args.ziel.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=args.prozesse) as pool:
        results = list(pool.map(compare, [(p, args.ziel) for p in folders]))
    with (args.ziel / "vergleich.tsv").open("x", encoding="utf8", newline="") as file:
        table = csv.writer(file, delimiter="\t", lineterminator="\n")
        table.writerow(["Lauf", "Frames", "Intervalle", "Tasten", "Bilder",
                        "Geänderte Bilder", "Abweichung der Spielwerte"])
        table.writerows(sorted(results))
    if any(r[-1] for r in results):
        raise SystemExit("Mindestens ein Verlauf unterscheidet sich.")


if __name__ == "__main__":
    main()
