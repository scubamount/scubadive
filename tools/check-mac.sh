#!/bin/sh
# Test the last commit on a Mac before merging or tagging it. Uncommitted
# edits are not tested. Each run has a clean checkout, home and uv environment.
#
#   tools/check-mac.sh            keep the result local
#   tools/check-mac.sh --report   also show the result on GitHub for that commit
set -eu

case "${1:-}" in
"" | --report) ;;
*)
    echo "usage: tools/check-mac.sh [--report]" >&2
    exit 2
    ;;
esac
if [ "$(uname -s)" != Darwin ]; then
    echo "check-mac: this needs a Mac" >&2
    exit 2
fi

repo=$(cd "$(dirname "$0")/.." && pwd)
commit=$(git -C "$repo" rev-parse HEAD)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
dist=$work/dist

py() {
    env -i HOME="$job/home" PATH="$job/venv/bin:$PATH" python "$@"
}

smoke_install() {
    (cd "$job" && py -I src/tools/smoke_install.py)
}

build_dist() {
    py -c 'import scubadive, tomllib; assert scubadive.__version__ == tomllib.load(open("pyproject.toml", "rb"))["project"]["version"]'
    py -m pip install --disable-pip-version-check build==1.3.0 twine==6.2.0
    py -m build --outdir "$dist" .
    py tools/build_zipapp.py --out "$dist"
    cd "$dist"
    py -m twine check --strict ./*.whl ./*.tar.gz
    shasum -a 256 ./* > SHA256SUMS
}

test_dist() {
    (cd "$dist" && shasum -a 256 -c SHA256SUMS)
    py -m pip install --disable-pip-version-check --no-deps "$dist"/*.whl
    smoke_install
    cd "$job"
    set -- "$dist"/*.pyz
    py "$1" --version
    out=$(printf "move 10,10\nclick\ntext it's done\n" | py "$1" exec --platform memory)
    test "$(printf '%s\n' "$out" | grep -c '^ok')" = 3
    prompt=$(py "$1" prompt --platform windows)
    printf '%s\n' "$prompt" | grep -q 'ctrl+c'
    py "$1" doctor --json > doctor.json || test "$?" = 1
    py -c 'import json; d=json.load(open("doctor.json")); assert d["version"] and d["checks"]'
}

run() {
    job=$work/$1
    mkdir -p "$job/home"
    git clone --quiet --no-local --no-checkout "$repo" "$job/src"
    cd "$job/src"
    git -c core.autocrlf=false checkout --quiet --detach "$commit"
    test "$(git rev-parse HEAD)" = "$commit"
    uv venv --quiet --seed --python "${1##*-}" "$job/venv"
    case "${1%-*}" in
    native)
        [ ! -d "$HOME/.blood" ] || ln -s "$HOME/.blood" "$job/home/.blood"
        env -i HOME="$job/home" PATH="$job/venv/bin:$PATH" make check-blood
        ;;
    ci)
        py -m pip install --no-deps .
        smoke_install
        py -m pip install pytest
        py -m compileall -q scubadive
        py -m pytest scubadive/tests -q
        py tools/build_wiki.py --check
        py tools/build_site.py --check
        ;;
    build) build_dist ;;
    test-dist) test_dist ;;
    esac
    touch "$job/passed"
}

# As in the release workflow, test the same files on all three interpreters.
echo "Testing $commit"
run build-3.12 >build-3.12.log 2>&1 &
builder=$!
checks="native-3.12 ci-3.11 ci-3.12"
for name in $checks; do
    run "$name" >"$name.log" 2>&1 &
done
runs="$checks build-3.12"
if wait "$builder"; then
    for name in test-dist-3.11 test-dist-3.12 test-dist-3.13; do
        runs="$runs $name"
        run "$name" >"$name.log" 2>&1 &
    done
fi
wait

state=success
for name in $runs; do
    if [ -e "$name/passed" ]; then
        echo "pass  $name"
    else
        echo "FAIL  $name"
        tail -n 40 "$name.log"
        state=failure
    fi
done

if [ "${1:-}" = --report ]; then
    cd "$repo"
    gh api --silent "repos/{owner}/{repo}/statuses/$commit" -f state="$state" \
        -f context="macOS (run locally)" -f description="make check-blood, Python 3.11 and 3.12, release files on 3.11 to 3.13"
    echo "Reported to GitHub: $state"
fi
[ "$state" = success ]
