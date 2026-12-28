#!/bin/sh
set -eu
prefix=${1:?Expected an installation prefix}
app="$prefix/Applications/Scubadive-Link.app"
cli="$prefix/bin/scubadive-link"
for target in "$app" "$cli"; do
    if [ -e "$target" ] || [ -L "$target" ]; then
        echo "Already installed: $target. Move it aside or choose another PREFIX." >&2
        exit 1
    fi
done
mkdir -p "$prefix/Applications" "$prefix/bin"
ditto build/Scubadive-Link.app "$app"
codesign --verify --deep --strict "$app"
ln -s ../Applications/Scubadive-Link.app/Contents/MacOS/link "$cli"
printf 'App: %s\nCLI: %s\n' "$app" "$cli"
