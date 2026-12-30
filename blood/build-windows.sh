#!/bin/sh
set -eu

if [ "$#" -gt 1 ]; then
    echo 'Usage: sh build-windows.sh [new-output-directory]' >&2
    exit 2
fi
root=$(CDPATH='' cd "$(dirname "$0")" && pwd -P)
out=${1:-"$root/build/windows"}
case "$out" in
    /*) ;;
    *) out="$PWD/$out" ;;
esac
mkdir -p "$(dirname "$out")"
if [ -e "$out" ]; then
    echo "Choose a new output directory to avoid mixing old and new objects: $out" >&2
    exit 1
fi
work=$(mktemp -d "$(dirname "$out")/.windows.XXXXXX")
trap 'rm -rf "$work"' EXIT
mkdir "$work/bundle"

stage() (
    cd "$root/$1"
    ir="$work/$2-ir"
    dest="$work/bundle/$2"
    mkdir "$dest"
    "${BLOOD:-blood}" build --target windows-x64 --emit ir -o "$ir"
    flags=$(sed -n 's/^cflags: //p' "$ir/MANIFEST.txt")
    if [ -z "$flags" ]; then
        echo "Missing compiler flags for $2" >&2
        exit 1
    fi
    # The manifest's cflags line is a space-separated list of single-word flags.
    set -f
    set -- $flags
    set +f
    for shard in "$ir"/*.ll; do
        name=${shard##*/}
        "${BLOOD_CC:-clang}" -c "$@" "$shard" -o "$dest/${name%.ll}.obj"
    done
    cp "$ir/blood0.res" "$dest/"
)

stage windows receiver
stage join join
cp "$work/receiver-ir/native/p0000/sdk.c" "$work/bundle/receiver/"
cp "$root/build-windows.cmd" "$work/bundle/"
mv "$work/bundle" "$out"
printf 'Windows link bundle: %s\nRun build-windows.cmd inside the bundle from an x64 VS 2022 developer prompt.\n' "$out"
