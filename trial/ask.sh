echo "#### start"
p=models/qwen3.json; f=models/families/qwen3.json
mkdir -p $RUNNER_TEMP/m
for n in tokenizer.json tokenizer_config.json; do curl -fsSL --retry 5 -o $RUNNER_TEMP/m/$n "https://huggingface.co/$(jq -r .model $p)/resolve/$(jq -r .revision $p)/$n"; done
command -v uv > /dev/null || { python3 -m venv $RUNNER_TEMP/uv && $RUNNER_TEMP/uv/bin/pip install --quiet uv; export PATH=$RUNNER_TEMP/uv/bin:$PATH; }
uv venv --quiet --python 3.12 $RUNNER_TEMP/py
uv pip install --quiet --python $RUNNER_TEMP/py/bin/python --index-strategy unsafe-best-match --extra-index-url https://download.pytorch.org/whl/cpu xgrammar==0.2.8 "transformers>=5,<6" jinja2
$RUNNER_TEMP/py/bin/python trial/rule.py $RUNNER_TEMP/m 2>&1 | tail -40
echo "#### stop"
