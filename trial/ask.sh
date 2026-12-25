export SERVE_CONFIG=configs/qwen3-gpu-vllm-small.json
image=$RUNNER_TEMP/image; mkdir -p "$image"
PROBLEM=answering SELECTION=framework/first/answering-log RUN_RESULTS_DIR=$image framework/first/build > "$RUNNER_TEMP/said" 2>&1 || { tail -c 4000 "$RUNNER_TEMP/said"; exit 1; }
callables/build build/callables
for draw in 0 16; do timeout 600 "$ASSET_PYTHON" -u trial/times.py "$image" $draw || echo "RESULT stopped with $?"; done
