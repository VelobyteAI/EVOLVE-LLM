set -o pipefail
unset SELECTION PROBLEM
export SERVE_CONFIG=configs/qwen3-gpu-vllm-small.json
t=$RUNNER_TEMP s=$SECONDS
echo "#### start"
log=framework/first/answering_sharing-log
sed 's/whole_replies\.whole_replies memory/room_kept.room_kept memory 0/' $log > $t/room0-log
grep -c "room_kept.room_kept memory 0" $t/room0-log
built() {
  mkdir -p $t/workers/$1
  PROBLEM=answering_sharing SELECTION=$2 RUN_RESULTS_DIR=$t/workers/$1 framework/first/build > $t/$1.said 2>&1
  [ -f $t/workers/$1/offline.verdict ] || { echo "$1 was not built"; tail -c 3000 $t/$1.said; echo "#### stop"; exit 1; }
  rm -rf $t/workers/$1/engine; cp $2 $t/workers/$1/log
  echo "$1 $(sha256sum < $t/workers/$1/offline.verdict | cut -c1-16) at $((SECONDS-s)) s: $(ls $t/workers/$1 | tr '\n' ' ')"
}
built answering_sharing $log
built room0 $t/room0-log
echo "#### stop"
