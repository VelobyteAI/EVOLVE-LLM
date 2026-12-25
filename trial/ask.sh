export SERVE_CONFIG=configs/qwen3-gpu-vllm-small.json
today=$RUNNER_TEMP/today new=$RUNNER_TEMP/new bad=0; mkdir -p "$today" "$new"
PROBLEM=answering SELECTION=framework/first/answering-log RUN_RESULTS_DIR=$today framework/first/build > "$RUNNER_TEMP/said" 2>&1 || { tail -40 "$RUNNER_TEMP/said"; echo "WORDS today's worker FAILS"; exit 1; }
cp trial/answering trial/answering-log framework/first/; cp trial/Lib.antt framework/first/admits/answering/specs/Lib.antt
s=$SECONDS
PROBLEM=answering SELECTION=framework/first/answering-log RUN_RESULTS_DIR=$new framework/first/build > "$RUNNER_TEMP/said" 2>&1 || { tail -c 9000 "$RUNNER_TEMP/said"; echo "WORDS the new worker FAILS"; exit 1; }
echo "WORDS the worker with completions is proved and built, $((SECONDS-s)) s"
callables/build build/callables
uv venv --quiet --python 3.12 $RUNNER_TEMP/python; uv pip install --quiet --python $RUNNER_TEMP/python/bin/python tokenizers==0.23.3
python=$RUNNER_TEMP/python/bin/python
ask() { $python trial/completions.py "$1" "$2" $([ "$3" ] && echo 100 || echo 1500) 7 $3 2>&1 | tail -c 6000; [ "${PIPESTATUS[0]}" = 0 ] || bad=1; }
for damage in "" model text; do ask "$today" "$new" $damage; done
jq '.template.open = [151644, 8948, 198, 2610, 151645, 198]' models/families/qwen3.json > "$RUNNER_TEMP/family" && cp "$RUNNER_TEMP/family" models/families/qwen3.json
for side in today new; do
  cp -r "$RUNNER_TEMP/$side" "$RUNNER_TEMP/$side-p"; (cd "$RUNNER_TEMP/$side-p"; rm -f tokens.bin callable.conf model.bin forms.json)
  "$ASSET_PYTHON" -I -S framework/tools/profile.py "$SERVE_CONFIG" "$RUNNER_TEMP/$side-p" || bad=1
done
cmp -s "$RUNNER_TEMP/new/model.bin" "$RUNNER_TEMP/new-p/model.bin" && { echo "WORDS the prelude is missing"; bad=1; }
echo "WORDS now with a system turn as the opening, as Qwen4 has"; ask "$today-p" "$new-p" ""
export SERVE_CONFIG=configs/deepseek-r1-distill-cpu.json
for side in today new; do
  cp -r "$RUNNER_TEMP/$side" "$RUNNER_TEMP/$side-d"; (cd "$RUNNER_TEMP/$side-d"; rm -f tokens.bin callable.conf model.bin forms.json)
  "$ASSET_PYTHON" -I -S framework/tools/profile.py "$SERVE_CONFIG" "$RUNNER_TEMP/$side-d" || bad=1
done
for damage in "" model start; do ask "$today-d" "$new-d" $damage; done
echo "WORDS bad $bad"; exit $bad
