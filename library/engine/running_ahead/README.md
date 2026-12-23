# A back that keeps two calls going, and guesses

`running_ahead` sends the next call while the last one is still being computed, as [`overlapped`](../overlapped) does. In addition, a question may send guesses for its next tokens, and the model checks them all in one call.

A question does one or the other at each step. A question without a guess goes ahead: it takes part in the next call by naming the token still to come. A question with a guess waits for the check, because the text it goes on from isn't known before. The others in the call go ahead meanwhile.

## For whom

* **Replies that repeat much of their prompt or of themselves**, such as edits, mixed with replies to fresh texts. Each question goes the way that suits it.
* **Only fresh texts:** take `overlapped`. Without guesses, and with `reach` at `0`, both do exactly the same, as is proved, and `overlapped` doesn't ask a guesser.
* **Questions that begin like a reply that is still running**, for example with the same instructions. With `reach` above `0` they take over what is already computed. `overlapped` can only do that with a sequence at rest.
* **Long prompts:** take [`cut_guessing`](../cut_guessing), which cuts them. `running_ahead` sends a prompt whole, and running replies stand still while it is computed.
* **A callable that doesn't take names for tokens to come** (`later`): take `cut_guessing` too. `running_ahead` would send one call at a time there.

## When a guess pays

A question with a guess sits out the next call, in which it would have got a token without one. So a check has to bring **more than two tokens** on average: the token every call gives, and more than one right guess. In `cut_guessing`, where calls don't overlap, every right guess is a gain, as long as the check itself is cheap.

The engine doesn't weigh this itself. The guesser and the count do:

* **[`sure_match`](../sure_match)** guesses only where the text has a match, so other questions go ahead undisturbed.
* **[`worthwhile`](../worthwhile)** with a gain of `100` lets a question guess only while its guesses have brought more than one right token on average.
* **[`earning`](../earning) doesn't fit.** It decides for the whole call and doesn't count the call that a guess costs. Up to `free` tokens it lets every guess through, so with few questions bad guesses keep them all from going ahead, for good.

**No second chance.** Both rules let all questions guess once more after a while. Here that try is lost for a question that goes ahead. It is asked for a guess while its last answer is still out, sits out one call for it, and by the time the answer is there the rule says no again. So a question that `worthwhile` has stopped doesn't guess again, even if its text begins to repeat itself later. The try costs it one call each time, which is little with `often` at `64`. With `earning` and `often` at `1` nobody would ever go ahead.

## Starting from a running reply

The number `reach` says how many tokens a new question may take over from a sequence that is still running.

* **`4294967295`:** as many as there are. Take this one, unless your callable fails often.
* **`0`:** none. Only sequences at rest are used, as in `overlapped`.

**The gain:** a beginning that a running reply has already computed isn't computed again.

**The price:** the call that the question starts from may fail, and then the question fails with it. The engine can't always tell whose failure it was. So it passes on no failure of a question that was allowed to start this way, and asks it once more. That time it neither starts from a running sequence nor guesses, and what comes then counts. A question that fails for its own reasons costs one more call because of this. After a failure, a long prompt is also computed anew as far as no sequence at rest has it, and the running replies wait for that call.

## What it needs

* **A callable that takes names for tokens to come**, for example [`process`](../../../callables/process/README.md).
* **One trusted port.** No other port may be trusted.
* **An adviser** that [`Advises`](../advising/specs/Lib.antt), such as [`ranking`](../ranking), **a guesser** and **a count**, such as [`fixed_count`](../fixed_count).

## When something goes wrong

It behaves as `overlapped` does, with these additions:

* **A guess is wrong:** the reply keeps the tokens up to the first wrong one, and the stored text is cut back to them.
* **A question fails that was allowed to start from a running sequence:** it is asked once more, as said above.
* **A call fails for now:** its questions are asked again, without a guess and without starting from a running sequence.

It is proved that every question ends in one of two ways: with its answer, or with word that it failed. That holds for any guesser and any count, however bad the guesses are. The proof relies on the callable to answer its calls and not to put off the same question for ever.

## What is missing

* **Pieces of long prompts**, as said above.
* **Both at once:** guesses for a question that also goes ahead.

It has not run with a model yet.
