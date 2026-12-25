# learned

**Your callable has a trained guesser.** It reports its guesses for the next tokens, and this engine sends them back as guesses when that reply goes again. With a callable that reports none, take the default.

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

## What your callable is trusted with

A guess may depend only on its own entry: that entry's text and its settings. If it depended on another client's text, the time a reply takes could tell of it. Nothing here checks that.

## What it doesn't do

* It doesn't say that guessing pays. That depends on how often your guesser is right. Compare it with the default on your own load.
* It serves one device and shares no memory between sequences.

It has only run against a made-up callable so far, never with a real model.
