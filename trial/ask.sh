set -o pipefail
unset SELECTION PROBLEM
export SERVE_CONFIG=configs/qwen3-gpu-vllm-small.json
t=$RUNNER_TEMP s=$SECONDS bad=0
echo "#### start"
sed 's/whole_replies\.whole_replies memory/room_kept.room_kept memory 0/' framework/first/answering_sharing-log > $t/room0-log
mkdir -p $t/workers/room0
PROBLEM=answering_sharing SELECTION=$t/room0-log RUN_RESULTS_DIR=$t/workers/room0 framework/first/build > $t/room0.said 2>&1
[ -f $t/workers/room0/offline.verdict ] || { tail -c 3000 $t/room0.said; echo "#### stop"; exit 1; }
rm -rf $t/workers/room0/engine
echo "room0 $(sha256sum < $t/workers/room0/offline.verdict | cut -c1-16) at $((SECONDS-s)) s"
callables/build build/callables
p=models/qwen3.json; mkdir -p $t/m
for n in config.json tokenizer.json tokenizer_config.json; do curl -fsSL --retry 5 -o $t/m/$n "https://huggingface.co/$(jq -r .model $p)/resolve/$(jq -r .revision $p)/$n"; done
uv venv --quiet --python 3.12 $t/py
uv pip install --quiet --python $t/py/bin/python vllm==0.34.0 jinja2 jsonschema 2>&1 | tail -5
export HF_HUB_OFFLINE=1
$t/py/bin/python trial/controls.py $t/m 2>&1 | grep "may come\|Error" 
for more in "" anew; do echo "== $more"; $t/py/bin/python trial/json_only.py $t/workers/room0 $t/m $more 2>&1 | tail -c 9000 || bad=1; echo "at $((SECONDS-s)) s"; done
echo "bad $bad"
echo "#### stop"
exit $bad
