set -o pipefail
unset SELECTION PROBLEM
export SERVE_CONFIG=configs/qwen3-gpu-vllm-small.json
t=$RUNNER_TEMP bad=0 s=$SECONDS
echo "#### start"
log=framework/first/answering_sharing-log
sed 's/whole_replies\.whole_replies memory/room_kept.room_kept memory 0/' $log > $t/room0-log
grep -c "room_kept.room_kept memory 0" $t/room0-log
built() { # name problem selection
  mkdir -p $t/$1
  PROBLEM=$2 SELECTION=$3 RUN_RESULTS_DIR=$t/$1 framework/first/build > $t/$1.said 2>&1
  [ -f $t/$1/offline.verdict ] || { echo "$1 was not built"; tail -c 3000 $t/$1.said; echo "#### stop"; exit 1; }
  echo "$1 $(sha256sum < $t/$1/offline.verdict | cut -c1-16) at $((SECONDS-s)) s"
}
built plenty answering framework/first/answering-log
built whole answering_sharing $log
built room0 answering_sharing $t/room0-log
callables/build build/callables
uv venv --quiet --python 3.12 $t/python; uv pip install --quiet --python $t/python/bin/python jinja2 tokenizers==0.23.3
play() { echo "== $*"; $t/python/bin/python trial/shared.py $t/plenty "$t/$1" "${@:2}" 2>&1 | tail -c 12000 || bad=1; echo "at $((SECONDS-s)) s"; }
play whole 4000 8 idle
play room0 4000 8 middle
play room0 500 8 middle damage
echo "bad $bad"
echo "#### stop"
exit $bad
