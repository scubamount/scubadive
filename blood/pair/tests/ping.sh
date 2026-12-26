#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
# Compile only the fixture and the real library sources, outside the parent workspace.
mkdir "$work/src"
cp package.blood "$work/"
cp src/pair.blood src/frames.blood tests/ping.blood "$work/src/"
cd "$work"
blood build pair.ping.main --dev -o ./ping
mkfifo ready
label="ping$$"
./ping sender "$label" 2>ready &
sender=$!
read -r status <ready
[ "$status" = ready ]
mkfifo replies requests
./ping console "$label" <replies >requests &
console=$!
exec 3>replies 4<requests
IFS= read -r header <&4
[ "$header" = 'LINK/2 TASK 2' ]
for step in 1 2; do
    IFS= read -r request <&4
    [ "$request" = 'LINK/1 PING' ]
    printf 'LINK/1 CONSOLE\n' >&3
done
exec 3>&-
if IFS= read -r extra <&4; then exit 1; fi
exec 4<&-
wait "$console"
wait "$sender"
