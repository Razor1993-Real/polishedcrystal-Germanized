#!/usr/bin/env python3
"""Build a German copy of a committed Polished Crystal tree without touching upstream."""

import argparse
import difflib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess as sp
import sys
import tarfile
import tempfile
from collections import Counter
from pathlib import Path

from overlay import TEXT, apply, changes, labels

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "out"
REVIEW = HERE / "pruefung"
BASE = HERE / "basis.txt"
REFERENCE = "6404f67c8130240264456de99519c806e375f7b10e7a54026a92109a182dd2b2"
ROM = "polishedcrystal-3.3.0.gbc"
MODEL = "data/text/huffman_model.inc"
GAME_PATHS = (
    ".",
    ":(exclude)l10n",
    ":(exclude).github/README.md",
    ":(exclude).github/workflows/de-patch.yml",
)


def model_seed(text):
    """Keep initial pair-code bytes valid if the English model is regenerated."""
    for ligature, german in zip("dlmrstv", "ÄÖÜäöüß"):
        text = text.replace("'\\'" + ligature + "'", "'" + german + "'")
    return text


def reviewed_graphics(issues, paths):
    unknown = {p for p in paths if issues.get(p) != "GRAFIK"}
    if unknown:
        raise ValueError(f"Keine betroffene Grafik: {sorted(unknown)}")
    return {p: k for p, k in issues.items() if p not in paths}


def git(*args):
    return sp.check_output(["git", *args], cwd=ROOT)


def rev(ref):
    return git("rev-parse", "--verify", ref + "^{commit}").decode().strip()


def game_changes(base, target):
    return git("diff", "--name-only", "--no-renames", base, target, "--", *GAME_PATHS)


def source_revision(ref):
    """Treat translation-only commits in the fork as the same game revision."""
    target = rev(ref)
    base = read(BASE).strip()
    if target != base and game_changes(base, target):
        return target
    return base


def safe(path):
    if (
        not path
        or re.search(r"[\\:\x00-\x1f]", path)
        or any(t.lower() in ("", ".", "..", ".git") for t in path.split("/"))
    ):
        raise ValueError(f"Ungültiger Pfad {path!r}")
    return path


def read(p):
    return p.read_text(encoding="utf-8")


def write(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


def catalog(name):
    return HERE / "de" / (safe(name) + ".json")


def save_entries(name, entries):
    # One object per line. Each German line is an RGBDS statement.
    write(
        catalog(name),
        "[\n" + ",\n".join("  " + json.dumps(e, ensure_ascii=False) for e in entries) + "\n]\n",
    )


def load_catalog():
    if (HERE / ".git").exists() or (HERE.parent / ".git").exists():
        missing = sp.check_output(["git", "ls-files", "-d", "--", "de", "dateien"], cwd=HERE)
        if missing:
            print(
                "Achtung, gelöschte Dateien im deutschen Repository. Git-Status prüfen.\n"
                + missing.decode("utf-8"),
                file=sys.stderr,
            )
    return {
        p.relative_to(HERE / "de").as_posix()[:-5]: json.loads(read(p))
        for p in (HERE / "de").rglob("*.json")
    }


def binary(name):
    return HERE / "dateien" / safe(name)


def extra_files():
    return {
        p.relative_to(HERE / "dateien").as_posix(): p.read_bytes()
        for p in (HERE / "dateien").rglob("*")
        if p.is_file()
    }


def dialog_delta(a, b):
    parameter = re.compile(r"^\s*(?:[\w.]+::?\s*)?text_(?:ram|decimal|today|far|farend)\b", re.I)

    def index(s):
        lines = s.splitlines()
        return [
            (k, x.strip())
            for k, x in zip(labels(lines), lines)
            if TEXT.match(x) or parameter.match(x)
        ]

    return index(a) != index(b)


def check_resolved(text):
    if re.search(r"^(<<<<<<<|=======|>>>>>>>|\|{7})", text, re.M):
        raise ValueError("Offene Konfliktmarkierung in der Prüfdatei.")


def ips(old, new):
    if len(old) != len(new) or len(new) > 0x454F46:
        raise ValueError("Für diesen IPS-Bau werden gleich große ROMs bis 4 MiB benötigt.")
    out = bytearray(b"PATCH")
    i = 0
    while i < len(old):
        if old[i] == new[i]:
            i += 1
            continue
        a = i
        last = i
        while i < len(old) and i - a < 65535 and i - last <= 5:
            if old[i] != new[i]:
                last = i
            i += 1
        i = last + 1
        out += a.to_bytes(3, "big") + (i - a).to_bytes(2, "big") + new[a:i]
    return bytes(out) + b"EOF"


def patched(old, patch):
    if not patch.startswith(b"PATCH"):
        raise ValueError("IPS-Kopf fehlt")
    out = bytearray(old)
    i = 5
    while patch[i : i + 3] != b"EOF":
        if i + 5 > len(patch):
            raise ValueError("Unvollständiger IPS-Eintrag")
        a = int.from_bytes(patch[i : i + 3], "big")
        n = int.from_bytes(patch[i + 3 : i + 5], "big")
        i += 5
        if n:
            data = patch[i : i + n]
            i += n
        else:
            n = int.from_bytes(patch[i : i + 2], "big")
            data = patch[i + 2 : i + 3] * n
            i += 3
        if len(data) != n:
            raise ValueError("IPS-Daten fehlen")
        out[a : a + n] = data
    return bytes(out)


def texts_at(ref, files):
    """Read many original blobs with a single git process, including deleted files."""
    names = sorted(files)
    body = "".join(f"{ref}:{safe(p)}\n" for p in names).encode()
    streams = io.BytesIO(sp.check_output(["git", "cat-file", "--batch"], input=body, cwd=ROOT))
    result = {}
    for name in names:
        header = streams.readline().split()
        if header[-1] == b"missing":
            continue
        size = int(header[-1])
        result[name] = streams.read(size).decode("utf-8")
        streams.read(1)
    return result


def inspect(ref, entries=None):
    base = read(BASE).strip()
    if entries is None:
        entries = load_catalog()
    modified = set(game_changes(base, ref).decode().splitlines())
    relevant = {x for x in modified if x.endswith((".asm", ".inc"))}
    old = texts_at(base, relevant)
    new = texts_at(ref, relevant | entries.keys() | {MODEL})
    issues = {}
    outputs = {}
    report = []
    for p in sorted(entries.keys() | relevant):
        out, errors = apply(new.get(p, ""), entries.get(p, []))
        if p in entries:
            outputs[p] = out.encode()
        if p in relevant and dialog_delta(old.get(p, ""), new.get(p, "")):
            if p not in old:
                kind = "NEU"
            elif p not in new:
                kind = "ENTFALLEN"
            else:
                kind = "TEXT"
            issues[p] = kind
        if errors:
            issues[p] = "ANKER" if p not in issues else issues[p]
        if p in issues:
            report.append(f"\n## {issues[p]}  {p}\n")
            for k, line, msg in errors:
                report.append(f"{line} {k}  {msg}\n")
            report.extend(
                difflib.unified_diff(
                    old.get(p, "").splitlines(True),
                    new.get(p, "").splitlines(True),
                    fromfile="alt/" + p,
                    tofile="neu/" + p,
                    n=3,
                )
            )
    more = extra_files()
    for p in sorted(modified):
        if p in more or (p.startswith("gfx/") and p.endswith(".png") and p[4:-4] in tile_sources()):
            issues[p] = "GRAFIK"
            report.append(f"\n## GRAFIK  {p}  Ausgangsdaten geändert. Kachelpositionen prüfen.\n")
    outputs.update(more)
    if MODEL in new:
        outputs[MODEL] = model_seed(new[MODEL]).encode()
    header = (
        f"Basis {base}\nZiel  {ref}\n{len(modified)} geänderte Dateien, {len(issues)} zu prüfen.\n"
    )
    write(OUT / "aenderungen.diff", header + "".join(report))
    print(header.strip())
    for name, kind in issues.items():
        print(kind, name)
    return outputs, issues


def tile_sources():
    from font.prepare import FILES

    return FILES


def edit(ref, paths):
    if ref != read(BASE).strip():
        raise ValueError("Vor der Redaktion zuerst update für den neuen Stand ausführen.")
    names = {safe(p): "REDAKTION" for p in paths}
    if not names or any(not p.endswith((".asm", ".inc")) for p in names):
        raise ValueError("Mindestens eine englische Quelldatei mit --file maps/NAME.asm angeben.")
    missing = names.keys() - texts_at(ref, names).keys()
    if missing:
        raise ValueError(f"Keine Quelldatei im Original: {sorted(missing)}")
    update(ref, names)


def already_translated(name, old, new):
    # These two upstream corrections were independently made in German.
    # Require exact source files on both sides, including all non-text code.
    known = HERE / "abgeglichen.json"
    if not known.exists():
        return False
    pair = json.loads(read(known)).get(name, {})
    return all(
        hashlib.sha256(s.encode()).hexdigest() == pair.get(key)
        for key, s in [("alt", old), ("neu", new)]
    )


def update(ref, issues):
    if REVIEW.exists():
        raise SystemExit("Eine Prüfung existiert bereits. Bearbeitungen bleiben erhalten.")
    if not issues:
        write(BASE, ref + "\n")
        return
    if "GRAFIK" in issues.values():
        raise SystemExit(
            "Die betroffenen Grafikquellen in dateien/ oder font/ prüfen. Dann update mit --grafik-geprueft PFAD je betroffener Grafik wiederholen."
        )
    old = texts_at(read(BASE).strip(), issues)
    new = texts_at(ref, issues)
    entries = load_catalog()
    for p in issues:
        en = old.get(p, "")
        de, errs = apply(en, entries.get(p, []))
        if errs:
            raise ValueError(f"Katalog passt nicht zur Basis von {p}: {errs}")
        translated, errs = apply(new.get(p, ""), entries.get(p, []))
        if errs and p in new and already_translated(p, en, new[p]):
            translated = de
            print(f"{p}  Die bekannte englische Korrektur ist im deutschen Text berücksichtigt.")
        elif errs and p in new:
            with tempfile.TemporaryDirectory() as d:
                files = [Path(d) / x for x in ["upstream", "vorher", "deutsch"]]
                for f, s in zip(files, [new[p], en, de]):
                    write(f, s)
                merged = sp.run(
                    [
                        "git",
                        "merge-file",
                        "-p",
                        "--diff3",
                        "-L",
                        "Upstream",
                        "-L",
                        "Englisch vorher",
                        "-L",
                        "Deutsch",
                        *files,
                    ],
                    stdout=sp.PIPE,
                    cwd=ROOT,
                )
                if merged.returncode not in range(128):
                    raise ValueError(f"Zusammenführen fehlgeschlagen: {p}")
                translated = merged.stdout.decode("utf-8")
        write(REVIEW / "alt" / p, en)
        write(REVIEW / "neu" / p, new.get(p, ""))
        write(REVIEW / "bisher" / p, de)
        if p in new:
            write(REVIEW / "bearbeiten" / p, translated)
    write(
        REVIEW / "auftrag.json",
        json.dumps(
            {
                "ref": ref,
                "base": read(BASE).strip(),
                "files": issues,
                "versions": {n: catalog_hash(n) for n in issues},
            },
            indent=2,
        ),
    )
    print("In pruefung/bearbeiten die betroffenen Texte bearbeiten, dann resolve ausführen.")


def catalog_hash(name):
    return (
        hashlib.sha256(catalog(name).read_bytes()).hexdigest() if catalog(name).exists() else None
    )


def untranslated(previous, current, translated):
    """Report new English literals still present in the proposed German file."""

    def literals(text):
        return Counter(
            s
            for line in text.splitlines()
            if TEXT.match(line)
            for s in re.findall(r'"([^"]+)"', line)
            if re.search("[A-Za-z]{2}", re.sub(r"<\w+>|\{[^}]*\}", "", s))
        )

    old = literals(previous)
    return list((literals(current) - old) & (literals(translated) - old))


def resolve(ref, keep=()):
    plan = json.loads(read(REVIEW / "auftrag.json"))
    if plan["ref"] != ref or plan["base"] != read(BASE).strip():
        raise ValueError("Prüfung und Revision stimmen nicht überein.")
    originals = texts_at(ref, plan["files"])
    patch = {}
    for name in plan["files"]:
        if catalog_hash(name) != plan["versions"][name]:
            raise ValueError(f"{name} wurde während der Prüfung im Katalog geändert.")
        if name not in originals:
            patch[name] = []
            continue
        target = read(REVIEW / "bearbeiten" / name)
        check_resolved(target)
        if name not in keep and plan["files"][name] in ("NEU", "TEXT"):
            unchanged = untranslated(read(REVIEW / "alt" / name), originals[name], target)
            if unchanged:
                raise ValueError(
                    f"{name} enthält neue, unveränderte Originaltexte {unchanged[:5]}. "
                    f"Bei Absicht resolve mit --original-behalten {name} wiederholen."
                )
        data = changes(originals[name], target)
        if apply(originals[name], data) != (target, []):
            raise ValueError(f"Kein verlustfreier Abgleich möglich: {name}")
        patch[name] = data
    for name, changeset in patch.items():
        if changeset:
            save_entries(name, changeset)
        elif catalog(name).exists():
            catalog(name).unlink()
    write(BASE, ref + "\n")
    OUT.mkdir(exist_ok=True)
    shutil.move(REVIEW, tempfile.mkdtemp(dir=OUT, prefix="abgeschlossen-") + "/pruefung")
    print("Änderungen in den Katalog übernommen. Die Prüfkopie liegt unter out/.")


def archive(ref, files):
    OUT.mkdir(exist_ok=True)
    target = OUT / "input.tar"
    with target.open("wb") as f:
        sp.run(
            ["git", "archive", "--format=tar", ref, "--", *GAME_PATHS],
            stdout=f, check=True, cwd=ROOT,
        )
    with tarfile.open(target, "a") as f:
        for path, data in files.items():
            entry = tarfile.TarInfo(safe(path))
            entry.size = len(data)
            entry.mtime = 0
            f.addfile(entry, io.BytesIO(data))
        for sub in [
            "font",
            "battle",
            "dex",
            "glossary",
            "intro",
            "items",
            "moves",
            "world",
            "tests",
        ]:
            for p in sorted((HERE / sub).rglob("*")):
                if p.is_file() and p.suffix in {".py", ".tsv"}:
                    f.add(p, "l10n/" + p.relative_to(HERE).as_posix())
        for name in ["compile.sh", "overlay.py"]:
            f.add(HERE / name, "l10n/" + name)
    return target


def test_sources(ref, archive_path, emulate=False):
    with tempfile.TemporaryDirectory(dir=OUT) as d:
        tree = Path(d)
        # Later entries override the English blobs in the archive.
        with tarfile.open(archive_path) as f:
            members = {
                m.name: m
                for m in f
                if m.isfile()
                and m.name.endswith(
                    (".asm", ".inc", ".tsv", ".png", ".py", ".tilemap", ".attrmap", ".link", ".pal")
                )
            }
            f.extractall(tree, members=members.values(), filter="data")
        env = dict(
            os.environ,
            GIT_DIR=str((ROOT / ".git").resolve()),
            GIT_WORK_TREE=str(tree),
            PYTHONUTF8="1",
        )
        tasks = [
            ["intro/check.py", "--against", ref],
            ["battle/check.py", "--base", ref],
            ["moves/check.py"],
            ["items/pruefen.py", "--vwf"],
            ["world/check.py"],
            ["dex/check.py", "--vwf"],
            ["tests/dialog.py"],
        ]
        if emulate:
            rom = OUT / (rom_name(ref) + ".gbc")
            refrom = OUT / "referenz.gbc"
            screens = OUT / "bilder"
            if not rom.exists():
                raise ValueError("Zuerst build ausführen.")
            if not refrom.exists() or hashlib.sha256(refrom.read_bytes()).hexdigest() != REFERENCE:
                raise ValueError("Zuerst reference für die englische 3.3.0 ausführen.")
            tasks = [
                ["font/check.py", refrom, rom],
                ["font/emulator.py", rom, "--screens", screens / "schrift"],
                ["world/check.py", "--rom", rom, "--emulate", "--reference", refrom],
                ["dex/smoke.py", rom, screens / "dex", "--all", "."],
                ["tests/abnahme.py", refrom, rom, screens],
            ]
        def execute(cmd):
            sp.run(
                [sys.executable, "-X", "utf8", "l10n/" + cmd[0], *cmd[1:]],
                check=True,
                cwd=tree,
                env=env,
            )

        if emulate:
            # Unabhängige PyBoy-Prozesse verwenden getrennte Bildverzeichnisse.
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=5) as pool:
                list(pool.map(execute, tasks))
        else:
            for cmd in tasks:
                execute(cmd)


def rom_name(ref):
    return "polishedcrystal-" + ("3.3.0-de-rc3" if ref == rev("v3.3.0") else ref[:10] + "-de")


def compile_rom(ref, reference=False, *, legacy_ips=False):
    year = git("show", "-s", "--format=%cs", ref).decode()[:4]
    shell = r"""set -euo pipefail
out="$PWD/out"
mkdir -p "$HOME/.cache/polished-330-de"
dir=$(mktemp -d "$HOME/.cache/polished-330-de/bau.XXXXXXXX")
trap 'rm -rf -- "$dir"' EXIT
cd "$dir"
tar xf "$out/input.tar"
bash l10n/compile.sh "$1" "$2" 2>&1 | tee "$out/$2.log"
if grep -q 'warning:.*truncation' "$out/$2.log"; then exit 1; fi
if [[ "$2" == reference ]]; then
    python3 -B -c 'from l10n.font.prepare import build_targets; print(*build_targets(), sep="\n")' > tiles.txt
    printf '%s\n' gfx/type_chart/{type_chart.tilemap,type_chart.attrmap,bg0.2bpp,bg.2bpp.vram2p} >> tiles.txt
    tar cf "$out/referenz-grafik.tar" -T tiles.txt
elif [[ "$3" == release && -e "$out/referenz-grafik.tar" ]]; then
    mkdir en
    tar xf "$out/referenz-grafik.tar" -C en
    python3 -B l10n/font/check_tiles.py en | tee -a "$out/$2.log"
fi
cp polishedcrystal-*.gbc "$out/neu.gbc"
cp polishedcrystal-*.sym "$out/neu.sym"
cp polishedcrystal-*.map "$out/neu.map"
"""
    cmd = [
        "bash",
        "-c",
        shell,
        "build",
        year,
        "reference" if reference else "build",
        "release" if ref == rev("v3.3.0") else "upstream",
    ]
    if os.name == "nt":
        cmd = ["wsl", "-e", *cmd]
    sp.run(cmd, cwd=HERE, check=True)
    rom = (OUT / "neu.gbc").read_bytes()
    if len(rom) != 2097152:
        raise ValueError("ROM liegt außerhalb der MBC3-Kapazität.")
    if (sum(rom[:0x14E]) + sum(rom[0x150:])) % 65536 != int.from_bytes(rom[0x14E:0x150], "big"):
        raise ValueError("Globale ROM-Prüfsumme ungültig.")
    if reference and hashlib.sha256(rom).hexdigest() != REFERENCE:
        raise ValueError("Der englische Bau stimmt nicht mit v3.3.0 überein.")
    prefix = "referenz" if reference else rom_name(ref)
    for suffix in ("gbc", "map", "sym"):
        (OUT / f"neu.{suffix}").replace(OUT / f"{prefix}.{suffix}")
    original = ROOT.parent / ROM
    if not original.is_file():
        original = OUT / "referenz.gbc"
    if legacy_ips:
        if ref != rev("v3.3.0") or not original.is_file():
            raise ValueError("Der alte IPS-Patch benötigt die englische Referenz 3.3.0.")
        source = original.read_bytes()
        if hashlib.sha256(source).hexdigest() != REFERENCE:
            raise ValueError("Falsche englische Ausgangs-ROM")
        patch = ips(source, rom)
        if patched(source, patch) != rom:
            raise ValueError("Patch-Rückprüfung fehlgeschlagen")
        (OUT / f"{prefix}.ips").write_bytes(patch)
        print(f"IPS von {ROM} geprüft.")
    print(OUT / f"{prefix}.gbc")


def direct_patch(ref):
    stem = rom_name(ref)
    target = f"out/{stem}-usa.bps"
    command = ["bash", "usa/release.sh", "out/referenz.gbc", f"out/{stem}.gbc", target]
    if os.name == "nt":
        command = ["wsl", "-e", *command]
    sp.run(command, cwd=HERE, check=True)
    print(HERE / target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=[
            "check",
            "update",
            "edit",
            "resolve",
            "source",
            "test",
            "build",
            "bps",
            "ips",
            "reference",
            "emulate",
            "ansicht",
        ],
    )
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument("--file", action="append", default=[])
    parser.add_argument("--grafik-geprueft", action="append", default=[])
    parser.add_argument("--original-behalten", action="append", default=[])
    args = parser.parse_args()
    if args.action == "reference":
        ref = rev("v3.3.0")
        archive(ref, {})
        compile_rom(ref, True)
        return
    ref = source_revision(args.ref)
    if args.action == "edit":
        edit(ref, args.file)
        return
    if args.action == "resolve":
        resolve(ref, args.original_behalten)
        return
    if REVIEW.exists() and args.action in ("build", "bps", "ips", "source", "test", "emulate"):
        raise SystemExit("Offene Bearbeitung in pruefung/. Zuerst mit resolve abschließen.")
    files, issues = inspect(ref)
    if args.action == "ansicht":
        from ansicht import render

        render(
            HERE, read(BASE).strip(), ref, load_catalog(), issues, read(OUT / "aenderungen.diff")
        )
        return
    if args.action == "update":
        update(ref, reviewed_graphics(issues, args.grafik_geprueft))
        return
    if issues:
        raise SystemExit("Offene Fälle in out/aenderungen.diff. Der Katalog bleibt unverändert.")
    if args.action == "check":
        return
    if args.action in ("bps", "ips"):
        english = rev("v3.3.0")
        archive(english, {})
        compile_rom(english, True)
    path = archive(ref, files)
    if args.action == "source":
        print(path)
        return
    if args.action in ("test", "emulate"):
        test_sources(ref, path, args.action == "emulate")
        return
    compile_rom(ref, legacy_ips=args.action == "ips")
    if args.action == "bps":
        direct_patch(ref)


if __name__ == "__main__":
    main()
