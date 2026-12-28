#!/bin/sh
set -eu
archive=${1:?Expected a zip path}
work=$(mktemp -d build/package.XXXXXX)
trap 'rm -rf "$work"' EXIT
sh install.sh "$work/stage" >/dev/null
# The signed executables have no resource forks. Avoid AppleDouble files on network volumes.
ditto -c -k --norsrc "$work/stage" "$work/link.zip"
ditto -x -k "$work/link.zip" "$work/unpacked"
codesign --verify --deep --strict "$work/unpacked/Applications/Scubadive-Link.app"
test -x "$work/unpacked/bin/scubadive-link"
mv "$work/link.zip" "$archive"
printf 'Mac package: %s\n' "$archive"
