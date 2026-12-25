export SERVE_CONFIG=configs/qwen3-gpu-vllm-small.json
today=$RUNNER_TEMP/today new=$RUNNER_TEMP/new bad=0; mkdir -p "$today" "$new"
PROBLEM=answering SELECTION=framework/first/answering-log RUN_RESULTS_DIR=$today framework/first/build > "$RUNNER_TEMP/said" 2>&1 || { tail -40 "$RUNNER_TEMP/said"; echo "WORDS today's worker FAILS"; exit 1; }
cp trial/answering trial/answering-log framework/first/; cp trial/Lib.antt framework/first/admits/answering/specs/Lib.antt
s=$SECONDS
PROBLEM=answering SELECTION=framework/first/answering-log RUN_RESULTS_DIR=$new framework/first/build > "$RUNNER_TEMP/said" 2>&1 || { tail -c 9000 "$RUNNER_TEMP/said"; echo "WORDS the new worker FAILS"; exit 1; }
echo "WORDS the worker with completions is proved and built, $((SECONDS-s)) s"
mkdir "$RUNNER_TEMP/wrong"; cp trial/wrong-log framework/first/wrong-log
PROBLEM=answering SELECTION=framework/first/wrong-log RUN_RESULTS_DIR=$RUNNER_TEMP/wrong timeout 300 framework/first/build > "$RUNNER_TEMP/wrong-said" 2>&1 && { echo "WORDS the wrong order was TAKEN"; bad=1; }
echo "WORDS the wrong order: $(grep -o '(refused [0-9]* (unproved (completions_ids.Straight dialect book menu ([a-z_.]*' "$RUNNER_TEMP/wrong-said" | head -1)"; grep -q 'unproved (completions_ids.Straight' "$RUNNER_TEMP/wrong-said" || { bad=1; tail -c 1500 "$RUNNER_TEMP/wrong-said"; }
rm framework/first/wrong-log
callables/build build/callables
uv venv --quiet --python 3.12 $RUNNER_TEMP/python; uv pip install --quiet --python $RUNNER_TEMP/python/bin/python tokenizers==0.23.3 jinja2==3.1.6
python=$RUNNER_TEMP/python/bin/python
ask() { $python trial/completions.py "$1" "$2" $([ "$3" ] && echo 100 || echo 1500) 7 $3 2>&1 | tail -c 90000; [ "${PIPESTATUS[0]}" = 0 ] || bad=1; }
for damage in "" model text; do ask "$today" "$new" $damage; done
own=$(jq -r .assets "$SERVE_CONFIG" | sed "s#^~#$HOME#") copy=$RUNNER_TEMP/special
cp -rL "$own" "$copy"; jq -c '(.added_tokens[] | select(.content == "</think>" or .content == "<think>") | .special) = true' "$own/tokenizer.json" > "$copy/t" && mv "$copy/t" "$copy/tokenizer.json"
cp models/families/qwen3.json "$RUNNER_TEMP/family"; jq --arg h "$(sha256sum < "$copy/tokenizer.json" | cut -d' ' -f1)" '.inputs["tokenizer.json"] = $h' "$RUNNER_TEMP/family" > models/families/qwen3.json
jq --arg a "$copy" '.assets = $a' "$SERVE_CONFIG" > "$RUNNER_TEMP/special.json"
for side in today new; do
  cp -r "$RUNNER_TEMP/$side" "$RUNNER_TEMP/$side-s"; (cd "$RUNNER_TEMP/$side-s"; rm -f tokens.bin callable.conf model.bin forms.json whole.json)
  "$ASSET_PYTHON" -I -S framework/tools/profile.py "$RUNNER_TEMP/special.json" "$RUNNER_TEMP/$side-s" || bad=1
done
SPECIAL=1 SERVE_CONFIG=$RUNNER_TEMP/special.json $python trial/completions.py "$today-s" "$new-s" 1 7 2>&1 | tail -c 1500; [ "${PIPESTATUS[0]}" = 0 ] || bad=1
cp "$RUNNER_TEMP/family" models/families/qwen3.json
export SERVE_CONFIG=configs/deepseek-r1-distill-cpu.json
for side in today new; do
  cp -r "$RUNNER_TEMP/$side" "$RUNNER_TEMP/$side-d"; (cd "$RUNNER_TEMP/$side-d"; rm -f tokens.bin callable.conf model.bin forms.json whole.json)
  "$ASSET_PYTHON" -I -S framework/tools/profile.py "$SERVE_CONFIG" "$RUNNER_TEMP/$side-d" || bad=1
done
for damage in "" model text; do ask "$today-d" "$new-d" $damage; done
echo "WORDS bad $bad"; exit $bad
