#!/usr/bin/env bash
# run.sh REPO WORKER OUT: does `answering` with a store find the texts of chats with tools and schemas, and give the same replies as without? Needs no card.
# WORKER is the worker of the selection in selection/ here (its file `back` is still to come), whole: with model.bin, tokens.bin and forms.json, as a build/ run makes it.
# The same worker is started with `places` and without, and nothing else differs. python3 needs the package tokenizers. PORT=18390 and the two after it.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
usage='run.sh REPO WORKER OUT     PORT=18390'
repo=$(realpath "${1:?$usage}") worker=$(realpath "${2:?$usage}") out=$(realpath -m "${3:?$usage}")
[[ ! -e $out ]] || { echo "$out is there already" >&2; exit 2; }
for file in offline.verdict model.bin tokens.bin forms.json; do [[ -f $worker/$file ]] || { echo "$worker has no $file" >&2; exit 2; }; done
python3 -c 'import tokenizers' || { echo 'python3 has no tokenizers' >&2; exit 2; }
source "$here/../lived.sh"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export PYTHONDONTWRITEBYTECODE=1
"$repo/callables/build" "$work/lib"
code=0
timeout -k 10 900 python3 "$here/play.py" "$repo" "$worker" "$work/lib/process.so" "$out" || code=$?
for name in plain store; do lived "$out/$name.err" || { echo "NOT RIGHT: the callable of $name did not live through it"; code=1; }; done
exit "$code"
