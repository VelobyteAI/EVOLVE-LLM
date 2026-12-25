set -o pipefail
unset SELECTION PROBLEM
export SERVE_CONFIG=configs/qwen3-gpu-vllm-small.json
new=$RUN_RESULTS_DIR today=$RUNNER_TEMP/today bad=0
mkdir -p "$today"
echo "#### start"
s=$SECONDS
PROBLEM=answering SELECTION=framework/first/answering-log RUN_RESULTS_DIR=$today framework/first/build 2>&1 | tail -1
PROBLEM=tooling SELECTION=framework/first/tooling-log framework/first/build 2>&1 | grep -v "^kept" | tail -3
callables/build build/callables
echo "built $((SECONDS-s)) s"; ls -la $new | head -20
uv venv --quiet --python 3.12 $RUNNER_TEMP/python; uv pip install --quiet --python $RUNNER_TEMP/python/bin/python jinja2 tokenizers==0.23.3
for damage in "" model prompt finish; do
  s=$SECONDS; echo "== trial $damage"
  $RUNNER_TEMP/python/bin/python trial/tools.py "$today" "$new" $([ "$damage" ] && echo 200 || echo 1500) 7 $damage 2>&1 | tail -c 30000 || bad=1
  echo "$((SECONDS-s)) s"
done
echo "bad $bad"
echo "#### stop"
exit 0
