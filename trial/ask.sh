echo "#### start"
p=models/qwen3.json; f=models/families/qwen3.json
mkdir -p $RUNNER_TEMP/m
for n in config.json tokenizer.json tokenizer_config.json; do curl -fsSL --retry 5 -o $RUNNER_TEMP/m/$n "https://huggingface.co/$(jq -r .model $p)/resolve/$(jq -r .revision $p)/$n"; done
command -v uv > /dev/null || { python3 -m venv $RUNNER_TEMP/uv && $RUNNER_TEMP/uv/bin/pip install --quiet uv; export PATH=$RUNNER_TEMP/uv/bin:$PATH; }
uv venv --quiet --python 3.12 $RUNNER_TEMP/py
s=$SECONDS
uv pip install --quiet --python $RUNNER_TEMP/py/bin/python vllm==0.34.0 2>&1 | tail -5
echo "installed in $((SECONDS-s)) s"; df -h . | tail -1
export PYTHONPATH=$PWD/trial HF_HUB_OFFLINE=1
$RUNNER_TEMP/py/bin/python trial/end.py $RUNNER_TEMP/m 2>&1 | grep -v "INFO\|WARNING" | tail -60
$RUNNER_TEMP/py/bin/python trial/rule.py $RUNNER_TEMP/m 2>&1 | tail -4
cp trial/tags_test.py callables/vllm/tags_test.py
$RUNNER_TEMP/py/bin/python callables/vllm/tags_test.py $RUNNER_TEMP/m 2>&1 | grep -v "INFO\|WARNING" | tail -8
echo "#### stop"
