# A back that keeps two calls going, and guesses

`running_ahead` sends the next call while the last one is still being computed, as [`overlapped`](../overlapped) does. In addition, a question may send guesses for its next tokens, and the model checks them all in one call.

A question does one or the other at each step. A question without a guess goes ahead: it takes part in the next call by naming the token still to come. A question with a guess waits for the check, because the text it goes on from isn't known before. The others in the call go ahead meanwhile.

## For whom

* **Replies that repeat much of their prompt or of themselves**, such as edits, mixed with replies to fresh texts. Each question goes the way that suits it.
* **Only fresh texts:** take `overlapped`. Without guesses both do exactly the same, as is proved, and `overlapped` doesn't ask a guesser.
* **Long prompts:** take [`cut_guessing`](../cut_guessing), which cuts them. `running_ahead` sends a prompt whole, and running replies stand still while it is computed.
* **A callable that doesn't take names for tokens to come** (`later`): take `cut_guessing` too. `running_ahead` would send one call at a time there.

## When a guess pays

A question with a guess sits out the next call, in which it would have got a token without one. So a check has to bring **more than two tokens** on average: the token every call gives, and more than one right guess. In `cut_guessing`, where calls don't overlap, every right guess is a gain, as long as the check itself is cheap.

The engine doesn't weigh this itself. The guesser and the count do:

* **[`sure_match`](../sure_match)** guesses only where the text has a match, so other questions go ahead undisturbed.
* **[`worthwhile`](../worthwhile)** with a gain of `100` lets a question guess only while its guesses have brought more than one right token on average.
* **[`earning`](../earning) doesn't fit.** It decides for the whole call and doesn't count the call that a guess costs. Up to `free` tokens it lets every guess through, so with few questions bad guesses keep them all from going ahead, for good.

**A second chance.** `worthwhile` lets all questions guess once more after a while, for one ask of the guesser. Here that try is lost for a question that goes ahead. It is asked for a guess while its last answer is still out and sits out one call for it. By the time the answer is there, the rule says no again. So take [`second_chance`](../second_chance) with `tries` at `2` instead: it is the same rule with a longer try, and the guess goes out at the second ask. For questions that never repeat themselves, a try then costs two calls instead of one, which is little with `often` at `64`. The second try of `earning` is lost in the same way, and with `often` at `1` nobody would ever go ahead.

## What it needs

* **A callable that takes names for tokens to come**, for example [`process`](../../../callables/process/README.md).
* **One trusted port.** No other port may be trusted.
* **An adviser** that [`Advises`](../advising/specs/Lib.antt), such as [`ranking`](../ranking), **a guesser** and **a count**, such as [`fixed_count`](../fixed_count).

## When something goes wrong

It behaves as `overlapped` does, with two additions:

* **A guess is wrong:** the reply keeps the tokens up to the first wrong one, and the stored text is cut back to them.
* **A call fails for now:** its questions are asked again without a guess the first time.

It is proved that every question ends in one of two ways: with its answer, or with word that it failed. That holds for any guesser and any count, however bad the guesses are. The proof relies on the callable to answer its calls and not to put off the same question for ever.

## What is missing

* **Pieces of long prompts**, as said above.
* **Starting from the text of a sequence that is still running.** A new question can only use one that is at rest.
* **Both at once:** guesses for a question that also goes ahead.

It has not run with a model yet.
