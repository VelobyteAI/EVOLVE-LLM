# learned

**Your model has a published draft head, and your callable runs it.** [vLLM's](../../../../callables/vllm/README.md#a-trained-guesser) does with an EAGLE-3 head. A head is a small network trained to guess the model's next tokens. The callable reports its guesses, and this engine sends them back as guesses when that reply goes again. Without a head, take the default.

**No gain has been shown yet.** It has run once with a real model, Qwen3-0.6B with a small EAGLE-3 head in `float32`, on one card. The replies were the same with the head as without: new text, copied text, beside long prompts that were being read, and up to the last place of the context. A larger model hasn't been tried.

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
