export SERVE_CONFIG=configs/qwen3-gpu-vllm-small.json
today=$RUNNER_TEMP/today new=$RUNNER_TEMP/new bad=0; mkdir -p "$today" "$new"
PROBLEM=answering SELECTION=framework/first/answering-log RUN_RESULTS_DIR=$today framework/first/build > "$RUNNER_TEMP/said" 2>&1 || { tail -40 "$RUNNER_TEMP/said"; echo "WORDS today's worker FAILS"; exit 1; }
cp trial/answering trial/answering-log framework/first/; cp trial/Lib.antt framework/first/admits/answering/specs/Lib.antt
s=$SECONDS
PROBLEM=answering SELECTION=framework/first/answering-log RUN_RESULTS_DIR=$new framework/first/build > "$RUNNER_TEMP/said" 2>&1 || { tail -c 9000 "$RUNNER_TEMP/said"; echo "WORDS the new worker FAILS"; exit 1; }
echo "WORDS the worker with completions is proved and built, $((SECONDS-s)) s"
callables/build build/callables
uv venv --quiet --python 3.12 $RUNNER_TEMP/python; uv pip install --quiet --python $RUNNER_TEMP/python/bin/python tokenizers==0.23.3
for damage in "" model text; do $RUNNER_TEMP/python/bin/python trial/completions.py "$today" "$new" $([ "$damage" ] && echo 100 || echo 1500) 7 $damage 2>&1 | tail -c 14000; [ "${PIPESTATUS[0]}" = 0 ] || bad=1; done
echo "WORDS bad $bad"; exit $bad
