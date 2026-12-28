#!/usr/bin/env bash
# Run only inside the disposable work tree prepared by build.py.
set -euo pipefail
export LC_ALL=C.UTF-8
dir="$HOME/.cache/polished-330-de"
tool=$(tr -d '[:space:]' < .rgbds-version)
case "$tool" in
    1.0.4) digest=3e19e50ea602e316be709160acaf0a708b1fa6d32d219ec541f244442895dbb7 ;;
    1.0.5) digest=442bcfc3c18e0ca8c1746640a4808cee3f4c5b234c2965d5f8d648aba1b9dba8 ;;
    *) echo "Neue RGBDS-Version $tool in compile.sh prüfen." >&2; exit 1 ;;
esac
tool_dir="$dir/rgbds-$tool"
export PATH="$tool_dir:$PATH"
if ! command -v rgbasm >/dev/null || [[ "$(rgbasm -V)" != "rgbasm v$tool" ]]; then
    mkdir -p "$tool_dir"
    curl -fsSL --retry 3 "https://github.com/gbdev/rgbds/releases/download/v$tool/rgbds-linux-x86_64.tar.xz" -o rgbds.tar.xz
    echo "$digest  rgbds.tar.xz" | sha256sum -c
    tar xf rgbds.tar.xz -C "$tool_dir"
fi
rgbasm -V
jobs=$(nproc)
if [[ $jobs -gt 12 ]]; then jobs=12; fi
version=$(awk '/^VERSION :=/{print $3}' Makefile)
if [[ "${2:-}" == reference ]]; then
    make -s -j"$jobs" "COPYRIGHT=@$1 RANGI42 v$version" crystal
    exit 0
fi
python3 -B l10n/font/prepare.py
# Use original compiler and symbols for BOTH passes. Separate each object's
# stdout to prevent make -j from interleaving individual PAIR lines.
cat > de.mk <<'EOF'
include Makefile
RGBLINKFLAGS += -Werror=truncation
.PHONY: objects
objects: $(rom_obj)
EOF
cat > capture.sh <<'EOF'
#!/bin/bash
set -eu
args=("$@")
src="${args[-1]}"
if [[ "$src" != *.asm || "$src" == rgbdscheck.asm ]]; then exec rgbasm "$@"; fi
rgbasm -DHUFFMAN "$@" > "$src.pairs"
EOF
chmod +x capture.sh
runmake() {
    make -j"$jobs" -s -f de.mk RGBASM=./capture.sh "COPYRIGHT=@$1 RANGI42 v$version" "$2"
}
if [[ ! -e .trained || "${RETRAIN:-1}" == 1 ]]; then
    echo "Korpus aus den RGBDS-Objekten erfassen"
    runmake "$1" objects
    find . -name '*.asm.pairs' -print0 | sort -z | xargs -0 cat > all.pairs
    python3 utils/huffman.py all.pairs model.new
    if ! cmp -s data/text/huffman_model.inc model.new; then
        cp model.new data/text/huffman_model.inc
    fi
    touch .trained
fi
echo "ROM linken und Text prüfen"
runmake "$1" crystal
find . -name '*.asm.pairs' -print0 | sort -z | xargs -0 cat > all.pairs
name="polishedcrystal-$version"
python3 utils/verify_huffman.py "$name.gbc" "$name.sym" all.pairs
head -7 "$name.map"
sha256sum "$name.gbc"
