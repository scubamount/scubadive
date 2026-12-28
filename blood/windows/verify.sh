#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p build
work=$(mktemp -d build/check.XXXXXX)
trap 'rm -rf "$work"' EXIT
blood check
blood lint
blood test --engine native src/policy_tests.blood
blood build --release -o "$work/scubadive-link"
inspect() {
    printf '%s\n' "$@" | "$work/scubadive-link" --inspect
}
valid=$(inspect 'LINK/2 TASK 2' 'LINK/1 PING' 'LINK/1 Focus Notepad editor')
[ "$valid" = 'VALID 2' ]
printf '%s\n' "$valid"
if invalid=$(inspect 'LINK/1 Open Notepad file'); then
    echo 'unexpected acceptance of a filename' >&2
    exit 1
else
    [ "$?" = 2 ] && [ "$invalid" = 'INVALID' ] || exit 1
fi
printf '%s\n' "$invalid"
blood build --target x86_64-pc-windows-msvc --emit ir -o "$work/ir"
(
    cd "$work/ir"
    set -- ./*.ll
    clang --target=x86_64-pc-windows-msvc -c "$@"
    printf 'Compiled %s Windows IR shards. SDK adapter and Windows link not checked.\n' "$#"
)
