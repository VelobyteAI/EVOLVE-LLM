set -o pipefail
unset SELECTION PROBLEM
other=$OTHER_CONFIG
export SERVE_CONFIG=configs/qwen3-gpu-vllm-small.json
new=$RUN_RESULTS_DIR today=$RUNNER_TEMP/today kept=$RUNNER_TEMP/new-files bad=0
mkdir -p "$today" "$kept"
echo "#### start"
s=$SECONDS
PROBLEM=answering SELECTION=framework/first/answering-log framework/first/build 2>&1 | grep -v "^kept" | tail -c 6000
echo "new built $((SECONDS-s)) s"; ls $new; cat $new/needs.json $new/forms.json
if ! [ -f "$new/offline.verdict" ]; then echo "#### stop"; exit 0; fi
files="framework/first/answering framework/first/answering-log framework/first/admits/answering/specs/Lib.antt"
for f in $files; do cp $f "$kept/$(echo $f | tr / _)"; git show origin/framework/answering-completions:$f > $f; done
PROBLEM=answering SELECTION=framework/first/answering-log RUN_RESULTS_DIR=$today framework/first/build 2>&1 | tail -1
for f in $files; do cp "$kept/$(echo $f | tr / _)" $f; done
callables/build build/callables
echo "built $((SECONDS-s)) s"
mkdir $RUNNER_TEMP/deep; "$ASSET_PYTHON" -I -S framework/tools/profile.py "$other" $RUNNER_TEMP/deep && echo "the other model: $(cat $RUNNER_TEMP/deep/forms.json)"
for case in absent "{}" '{"tools": "other"}'; do
  cp -r $new $RUNNER_TEMP/bare; rm $RUNNER_TEMP/bare/forms.json; [ "$case" = absent ] || echo "$case" > $RUNNER_TEMP/bare/forms.json
  ./serve $RUNNER_TEMP/bare $SERVE_CONFIG; echo "forms $case: exit $?"; rm -r $RUNNER_TEMP/bare
done
uv venv --quiet --python 3.12 $RUNNER_TEMP/python; uv pip install --quiet --python $RUNNER_TEMP/python/bin/python jinja2 tokenizers==0.23.3
for damage in "" half model prompt finish rule; do
  s=$SECONDS; echo "== trial $damage"
  $RUNNER_TEMP/python/bin/python trial/tools.py "$today" "$new" $([ "$damage" ] && echo 200 || echo 1500) 7 $damage 2>&1 | tail -c 30000 || bad=1
  echo "$((SECONDS-s)) s"
done
echo "bad $bad"
echo "#### stop"
exit 0
