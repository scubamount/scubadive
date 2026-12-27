#!/bin/sh
set -eu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
ditto -x -k "$1" "$work/Link package"
codesign --verify --deep --strict "$work/Link package/Applications/Scubadive-Link.app"
cli="$work/Link package/bin/scubadive-link"
sh tests/plan.sh "$cli" "$PWD/build/inspect"
(
    cd "$work"
    unset SSH_CONNECTION
    status=0
    "$cli" --receive </dev/null >reply 2>error || status=$?
    test "$status" = 1
    test ! -s reply
    grep -q 'requires the SSH connection metadata' error
)
