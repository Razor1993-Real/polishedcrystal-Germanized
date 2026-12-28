"""Create a BPS from original Crystal USA 1.0 to the tagged German build.

Only references to verified USA byte ranges can survive in the distributed
patch. No ROM needs to be stored in this repository or supplied to Actions.
"""
import argparse
import hashlib
import io
import subprocess
import tempfile
from pathlib import Path
from zlib import crc32

from bps import operations as ops
from bps.apply import apply_to_bytearrays, apply_to_files
from bps.io import read_bps, write_bps

INDEX = Path(__file__).with_name("blocks.tsv")
USA_SHA = "d6702e353dcbe2d2c69183046c878ef13a0dae4006e8cdff521cca83dd1582fe"
USA_CRC = 0xEE6F5188
ENGLISH_SHA = "6404f67c8130240264456de99519c806e375f7b10e7a54026a92109a182dd2b2"
DICTIONARY_SHA = "36d00be1770a74651ef07a978951a5ccb9e5f9aaf2623841111e67fc1f07074c"
SIZE = 2097152
HEADER = "usa_offset\tenglish_330_offset\tlength"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_original(rom):
    if sha(rom) != USA_SHA or crc32(rom) != USA_CRC:
        raise ValueError("Benötigt wird Pokémon Crystal USA 1.0 (CRC32 EE6F5188).")


def check_english(rom):
    if sha(rom) != ENGLISH_SHA:
        raise ValueError("Die englische Referenz ist nicht Polished Crystal 3.3.0.")


def dictionary(english):
    check_english(english)
    source = bytearray(SIZE)
    known = bytearray(SIZE)
    header, *rows = INDEX.read_text(encoding="ascii").splitlines()
    if header != HEADER:
        raise ValueError("Ungültiger Blockindex")
    for row in rows:
        a, b, n = map(int, row.split("\t"))
        if min(a, b) < 0 or n < 16 or max(a, b) + n > SIZE:
            raise ValueError("Block außerhalb der ROM")
        source[a:a+n] = english[b:b+n]
        known[a:a+n] = b"\1" * n
    if sha(source + known) != DICTIONARY_SHA:
        raise ValueError("Der Blockindex stimmt nicht mit der geprüften Referenz überein.")
    return source, known


def source_offset(op, position):
    if isinstance(op, ops.SourceRead):
        return position
    if isinstance(op, ops.SourceCopy):
        return op.offset
    return None


def allowed(known, start, size):
    return 0 <= start <= len(known) - size and 0 not in known[start:start+size]


def encode(commands, known, target, original_crc):
    def direct_commands():
        pos = 0
        for op in commands:
            offset = source_offset(op, pos)
            n = op.bytespan
            # A match with filler bytes is not evidence that the actual source
            # contains those bytes. Emit the real target bytes for the whole run.
            if offset is not None and not allowed(known, offset, n):
                yield ops.TargetRead(target[pos:pos+n])
            elif isinstance(op, ops.SourceCRC32):
                yield ops.SourceCRC32(original_crc)
            else:
                yield op
            pos += n

    result = io.BytesIO()
    write_bps(direct_commands(), result)
    return result.getvalue()


def verify(delta, source, known, target, original_crc):
    # Decode the finished file again. Check every source access against the
    # index before replaying it. Only the original ROM has the declared CRC.
    def verified_commands():
        pos = 0
        for op in read_bps(io.BytesIO(delta)):
            if isinstance(op, ops.Header):
                if op.sourceSize != len(source) or op.targetSize != len(target):
                    raise ValueError("Falsche ROM-Größe im BPS")
            offset = source_offset(op, pos)
            if offset is not None and not allowed(known, offset, op.bytespan):
                raise ValueError("BPS liest eine unbekannte Stelle der Original-ROM")
            if isinstance(op, ops.SourceCRC32):
                if op.value != original_crc:
                    raise ValueError("Falsche USA-Prüfsumme")
            elif isinstance(op, ops.TargetCRC32):
                if op.value != crc32(target):
                    raise ValueError("Falsche Zielprüfsumme")
            else:
                yield op
            pos += op.bytespan

    output = bytearray(len(target))
    apply_to_bytearrays(verified_commands(), source, output)
    if output != target:
        raise ValueError("BPS ergibt nicht den deutschen Build")


def delta(flips, source, target):
    with tempfile.TemporaryDirectory() as folder:
        result = Path(folder) / "delta.bps"
        subprocess.run([flips, "--create", "--bps-delta", source, target, result], check=True)
        return result.read_bytes()


def index(flips, original, reference):
    """Reproduce the public list of offsets locally with a verified USA ROM."""
    usa, english = original.read_bytes(), reference.read_bytes()
    check_original(usa)
    check_english(english)
    rows = [HEADER]
    pos = 0
    for op in read_bps(io.BytesIO(delta(flips, original, reference))):
        offset = source_offset(op, pos)
        n = op.bytespan
        if offset is not None and n >= 16:
            if usa[offset:offset+n] != english[pos:pos+n]:
                raise ValueError("Ungleicher Block im Index")
            rows.append(f"{offset}\t{pos}\t{n}")
        pos += n
    return "\n".join(rows) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--flips", required=True)
    parser.add_argument("--original", type=Path)
    parser.add_argument("--check-index", action="store_true")
    parser.add_argument("reference", type=Path)
    parser.add_argument("german", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.check_index:
        if not args.original:
            parser.error("--check-index erfordert --original")
        if index(args.flips, args.original, args.reference) != INDEX.read_text(encoding="ascii"):
            raise ValueError("Abweichende Blockliste")

    source, known = dictionary(args.reference.read_bytes())
    target = args.german.read_bytes()
    if len(target) != SIZE or args.output.suffix != ".bps":
        raise ValueError("Erwartet werden eine 2-MiB-ROM und eine Ausgabedatei mit Endung .bps")
    with tempfile.TemporaryDirectory() as folder:
        auxiliary = Path(folder) / "dictionary.gbc"
        auxiliary.write_bytes(source)
        stream = delta(args.flips, auxiliary, args.german)
    patch = encode(read_bps(io.BytesIO(stream)), known, target, USA_CRC)
    verify(patch, source, known, target, USA_CRC)
    if args.original:
        original = args.original.read_bytes()
        check_original(original)
        output = io.BytesIO()
        apply_to_files(io.BytesIO(patch), io.BytesIO(original), output)
        if output.getvalue() != target:
            raise ValueError("Direktpatch auf USA-ROM fehlgeschlagen")
    args.output.write_bytes(patch)
    print(f"USA SHA-256 {USA_SHA}\nBPS SHA-256 {sha(patch)}\nDE  SHA-256 {sha(target)}")


if __name__ == "__main__":
    main()
