root=$PWD w=$RUNNER_TEMP/cases bad=0; mkdir -p "$w"
snapshot() { jq -r .assets "$1" | sed "s#^~#$HOME#"; }
q4=$w/q4; mkdir -p "$q4"
for f in config.json generation_config.json tokenizer_config.json tiktoken.model; do curl -fsSL --retry 5 -o "$q4/$f" "https://huggingface.co/$(jq -r .model models/qwen4.json)/resolve/$(jq -r .revision models/qwen4.json)/$f"; done
jq --arg a "$q4" '.model="qwen4"|.assets=$a' configs/qwen3-cpu.json > "$w/q4.json"
say() { local out code=0; out=$("$ASSET_PYTHON" -I -S framework/tools/profile.py "$2" 2>&1) || code=$?; echo "$out" | tail -n 1 | cut -c1-300
  if [[ $3 == taken && $code == 0 || $3 == refused && $code != 0 && $out == *"opens the model's thoughts"* ]]; then echo "WORDS ok   $1: $3"; else bad=1; echo "WORDS FAIL $1: exit $code, not $3"; fi; }
say 'Qwen3 as it is' configs/qwen3-cpu.json taken
say 'DeepSeek as it is' configs/deepseek-r1-distill-cpu.json taken
say 'Qwen4 as it is, its tags are special, its template closes the thoughts' "$w/q4.json" taken
for family in qwen3:configs/qwen3-cpu.json:taken deepseek:configs/deepseek-r1-distill-cpu.json:refused; do
  IFS=: read -r name config want <<< "$family"
  cp -rL "$(snapshot "$config")" "$w/$name"
  jq -c '(.added_tokens[] | select(.content == "</think>" or .content == "<think>") | .special) = true' "$w/$name/tokenizer.json" > "$w/t" && mv "$w/t" "$w/$name/tokenizer.json"
  jq --arg h "$(sha256sum < "$w/$name/tokenizer.json" | cut -d' ' -f1)" '.inputs["tokenizer.json"] = $h' "models/families/$name.json" > "$w/f" && cp "$w/f" "models/families/$name.json"
  jq --arg a "$w/$name" '.assets=$a' "$config" > "$w/$name.json"
  say "$name with its tags marked as special" "$w/$name.json" "$want"
done
echo "WORDS bad $bad"; exit $bad
