# learned

**Your model has a published draft head, and your callable runs it.** [vLLM's](../../../../callables/vllm/README.md#a-trained-guesser) does with an EAGLE-3 head. A head is a small network trained to guess the model's next tokens. The callable reports its guesses, and this engine sends them back as guesses when that reply goes again. Without a head, take the default.

**No gain has been shown yet:** nobody has measured how fast this engine is with a head. It has run once with a real model, Qwen3-0.6B with a small EAGLE-3 head in `float32`, on one card. The replies were the same with the head as without: new text, copied text, beside long prompts that were being read, and up to the last place of the context. A larger model hasn't been tried.

## From a checkout to a server

This serves Qwen3-8B with the head that RedHatAI has published for it. **We haven't run these steps with this model yet.** By reckoning they take about 25 GB of the card, and some more for vLLM itself: 16.4 for the model, 2 for the head and 6 for the texts.

**1. Do [step 1 of START.md](../../../../START.md#1-fetch),** and stay in that shell.

**2. Fetch the model and its head,** about 18 GB:

```bash
hf download Qwen/Qwen3-8B --revision b968826d9c46dd6066d109eabc6255188de91218
hf download RedHatAI/Qwen3-8B-speculator.eagle3 --revision 1bd6def50bb39f63760358017b4ce070929a5fb7
```

**3. Write the configuration.** It has 16 places of 2,048 tokens each:

```bash
jq '.model = "qwen3-8b"
  | .assets = "~/.cache/huggingface/hub/models--Qwen--Qwen3-8B/snapshots/b968826d9c46dd6066d109eabc6255188de91218"
  | .callable.config.engine += {
      "kv_cache_memory_bytes": 6000000000,
      "speculative_config": {
        "method": "eagle3",
        "model": "RedHatAI/Qwen3-8B-speculator.eagle3",
        "revision": "1bd6def50bb39f63760358017b4ce070929a5fb7",
        "num_speculative_tokens": 3}}' configs/qwen3-gpu-vllm-16.json > configs/qwen3-8b-eagle3.json
```

**4. Build this engine:**

```bash
mkdir "$WORK/learned"
PROBLEM=conversing SELECTION=framework/first/selections/learned/log RUN_RESULTS_DIR=$WORK/learned framework/first/build
./prepare "$WORK/learned" configs/qwen3-8b-eagle3.json "$WORK/learned-image"
```

**5. Serve:**

```bash
./serve "$WORK/learned-image" configs/qwen3-8b-eagle3.json
```

Before `ready`, vLLM's callable prints `the drafter ... was made for ..., and the model is ...`. If that line is missing, no head runs. [Then ask](../../../../START.md#4-ask), with `Qwen/Qwen3-8B` as the model.

| In `speculative_config` | Meaning |
| --- | --- |
| `method` | `eagle3`. The callable refuses every other kind of head. |
| `model`, `revision` | The head's name on Hugging Face, or its folder |
| `num_speculative_tokens` | How many tokens it guesses at once. The head's own `config.json` says how many it was trained for, here 3. |

**With another model** you need a head that was trained for just that one. [RedHatAI](https://huggingface.co/RedHatAI) has published EAGLE-3 heads for more sizes of Qwen3 and for some Llama models, among others. We have tried none of them. If the model has no profile here, [derive one](../../../../START.md#a-model-without-a-profile) first. For each token of a text the head needs one layer more of the cache, so reckon a little more than without. [`share`](../../../../callables/vllm/README.md#shared-memory) doesn't go with a head yet.

## What it does differently

The default guesses only from the text. This engine takes the callable's guess first, and guesses from the text where the callable reported nothing that fits. The model checks every guess, so a wrong, late, foreign or broken report costs at most a guess. Every client still gets the model's own reply, and that is proved.

It sends one call at a time, where the default keeps two going: the next guesses only come with the answers.

This engine keeps no sequence for a question. So replies that have begun go before new questions ([`begun_first`](../../../../library/engine/begun_first)), as the log says already. You don't have to set anything.

## What your callable has to report

Behind the answers, for each entry it has guesses for:

```text
5, query, from, n, then n tokens
```

`query` is the entry's place in the call, counted from 0. `from` is the length of the text the guesses continue: the entry's text with every guess that was right, and the model's own next token. A report with another `from` isn't used.

These lines come after any report of kinds 1 to 4. The engine stops reading at a kind it doesn't know.

## If nothing is reported

Then the engine guesses only from the text, one call at a time, and every reply is still right. The engine can't notice that a head is missing. vLLM's callable does: it refuses to open if the head it was told of isn't there or doesn't fit the model, and otherwise names the head at the start. If you never named one, nobody says so. With a callable of your own, look once whether its reports have lines that begin with 5.

## What to look at

| `measure` prints | Expect |
| --- | --- |
| `wall`, the time for the whole load | shorter if the head is often right, longer if it isn't |

Behind the [meter](../../../../callables/meter/README.md), `steps` counts the calls. Right guesses make them fewer.

## Another number of guesses

The 4 in the [log](log), after `fixed_count`, is the most guesses a reply sends at once. A head that guesses fewer sets the limit itself. To have a search try other numbers, build a worker with open numbers from [the same log](../../opened/asked/conversing/learned): push a branch called `build/asked/conversing/learned`.

## What your callable is trusted with

A guess may depend only on its own entry: that entry's text and its settings. If it depended on another client's text, the time a reply takes could tell of it. Nothing here checks that.

## What it doesn't do

* It doesn't say that guessing pays. That depends on how often your guesser is right. Compare it with the default on your own load.
* It serves one device and shares no memory between sequences.
