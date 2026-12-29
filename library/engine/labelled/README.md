# A back that keeps clients apart

`labelled ground label adviser guesser count` is `guessing` that continues a question only from texts with the same `cache_salt`; those without one share among themselves. `label` is the place of that setting in the menu, from 0. It needs a guesser that looks only at its own question, such as `last_match`. Lengths and load of others can still show. It is a stopgap until the one engine covers labels.

`label` is the place of the setting in the menu, counted from 0.

**Today no problem file asks for labels**, so nobody can select this back for that promise yet. It fits wherever an ordinary back is asked for, but there it promises no separation.

For the same reason no worker starts yet with a menu that offers `cache_salt`.

## What it does

* **It remembers one label for each sequence**, that of the question that went in last. For any other question the text of that sequence counts as empty.
* **It chooses what to keep by itself.** The adviser only names a sequence. A strange adviser costs time, but it can't make one client continue from another's text.
* **The adviser sees no text.** An adviser may let a question wait because another one begins alike, and that wait would tell a client what somebody else is sending. So each text is redrawn from numbers: its length, and how many tokens it shares with every other text of the same label. Between different labels that number is always 0. Every adviser runs on unchanged.

## What is proved beyond `Always_backs_apart`

`Others_unseen` compares two calls in which those numbers are the same, while the texts may differ. Then the advice, the number of tokens that may be guessed, and all that adviser and count remember are the same. A question that stands in both gets the same guess, if there were as many calls before. It holds for any adviser and any count.

It says nothing about the finished message: how much room is left there also depends on how long the guesses for others are.

It is a property of this back. A problem that asks only for `Always_backs_apart` may get another back that doesn't have it.

## What it takes

* **A guesser that looks only at its own question**: [`Own_text` and `Own_question`](../own_guesses). `last_match`, `sure_match` and `prompt_lookup` are such guessers, alone or within `worthwhile`. `corpus_lookup` and `ring_corpus` are not.
* **One trusted port.** Any others are never used.

## What it leaves out

* One call at a time, and whole prompts: a long prompt holds up everybody's next token. [`cut_guessing`](../cut_guessing) does better there, but knows no labels.
* No stores.
* Redrawing the texts reads all tokens of all sequences and of all open questions at every call.

It has run with a toy callable, not yet with a real model: a client's own text was reused, another client's never. The default engine reused it.

[`Witness`](specs/Witness.antt) shows that all premises can hold together, and [the examples](specs/Examples.antt) compute what two clients with the same prompt get.
