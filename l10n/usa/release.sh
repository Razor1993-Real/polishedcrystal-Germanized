#!/usr/bin/env bash
# The two pinned tools are built outside the game source and never distributed.
set -euo pipefail
shopt -s inherit_errexit
here=$(cd "$(dirname "$0")" && pwd)
cache="${XDG_CACHE_HOME:-$HOME/.cache}/polished-crystal-bps"
mkdir -p "$cache"
scratch=$(mktemp -d "$cache/work.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT

tool() {
    local project=$1 commit=$2 dest="$cache/$2"
    if [[ ! -d "$dest" ]]; then
        local src="$scratch/$commit"
        git init -q "$src"
        git -C "$src" fetch -q --depth=1 "https://github.com/$project.git" "$commit"
        # Flips reads the local master ref for its version string at compile time.
        git -C "$src" checkout -q -B master FETCH_HEAD
        test "$(git -C "$src" rev-parse HEAD)" = "$commit"
        if [[ "$project" == 'Sir-Walrus/Flips' ]]; then
            make -s -C "$src" -j2 TARGET=cli CFLAGS=-O2 >&2
        fi
        mv -T "$src" "$dest"
    fi
    test "$(git -C "$dest" rev-parse HEAD)" = "$commit"
    printf '%s\n' "$dest"
}

flips=$(tool Sir-Walrus/Flips ff216a75df0987047a67d7923567dc4482ce07ac)
export PYTHONPATH
PYTHONPATH=$(tool tcprescott/python-bps-continued ba67afa7ac22b91f51667f414454389483ff6367)
python3 -B "$here/test_patch.py"
python3 -B "$here/patch.py" --flips "$flips/flips" "$@"
