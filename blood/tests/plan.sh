#!/bin/sh
set -eu
sender=$1
inspector=$2
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
(
    cd "$work"
    "$sender" --plan windows:desk --check 'Open Notepad' 'Focus Notepad editor' >plan
    printf '%s\n' 'LINK/2 TASK 3' 'LINK/1 PING' 'LINK/1 Open Notepad' 'LINK/1 Focus Notepad editor' | cmp - plan
    result=$("$inspector" --inspect <plan)
    test "$result" = 'VALID 3'

    # An invalid final step must not leak a sendable prefix.
    status=0
    "$sender" --plan windows:desk --check 'Open Notepad file' >plan 2>error || status=$?
    test "$status" = 2
    test ! -s plan
    status=0
    result=$(printf 'LINK/1 Open Notepad file\n' | "$inspector" --inspect) || status=$?
    test "$status" = 2
    test "$result" = INVALID

    status=0
    result=$(printf '0\tLINK/1 Open Mail\n1\tLINK/1 DENIED\n' | "$sender" --audit mac) || status=$?
    test "$status" = 1
    test "$result" = trace=denied
)
echo 'Offline Link plan, inspection and refusal checks passed.'
