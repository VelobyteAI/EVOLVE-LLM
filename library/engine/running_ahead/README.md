# A back that keeps two calls going, guesses, and cuts long prompts

`running_ahead` sends the next call while the last one is still being computed, as [`overlapped`](../overlapped) does. In addition, a question may send guesses for its next tokens, and the model checks them all in one call.

A question does one or the other at each step. A question without a guess goes ahead: it takes part in the next call by naming the token still to come. A question with a guess waits for the check, because the text it goes on from isn't known before. The others in the call go ahead meanwhile.

A long prompt goes in pieces, one in each call, so that the replies already running get their next token in between.

## For whom

* **Replies that repeat much of their prompt or of themselves**, such as edits, mixed with replies to fresh texts. Each question goes the way that suits it.
* **Long prompts beside running replies.** `overlapped` sends a prompt whole, and the replies stand still while it is computed.
* **Only short, fresh texts:** without guesses, with `reach` at `0` and with a rule that always starts the next call, it works like `overlapped`. One thing is different: `overlapped` takes any free sequence for a new question, also one whose question isn't finished. `running_ahead` [leaves it to its question](#who-keeps-a-sequence).
* **Questions that begin like a reply that is still running**, for example with the same instructions. With `reach` above `0` they take over what is already computed. `overlapped` can only do that with a sequence at rest.
* **A callable that doesn't take names for tokens to come** (`later`): take [`cut_guessing`](../cut_guessing). `running_ahead` would send one call at a time there.

## When a guess pays

A question with a guess sits out the next call, in which it would have got a token without one. So a check has to bring **more than two tokens** on average: the token every call gives, and more than one right guess. In `cut_guessing`, where calls don't overlap, every right guess is a gain, as long as the check itself is cheap.

The engine doesn't weigh this itself. The guesser and the count do:

* **[`sure_match`](../sure_match)** guesses only where the text has a match, so other questions go ahead undisturbed.
* **[`worthwhile`](../worthwhile)** with a gain of `100` lets a question guess only while its guesses have brought more than one right token on average.
* **[`earning`](../earning) doesn't fit.** It decides for the whole call and doesn't count the call that a guess costs. Up to `free` tokens it lets every guess through, so with few questions bad guesses keep them all from going ahead, for good.

**A second chance.** `worthwhile` lets all questions guess once more after a while, for one ask of the guesser. Here that try is lost for a question that goes ahead. It is asked for a guess while its last answer is still out and sits out one call for it. By the time the answer is there, the rule says no again. So take [`second_chance`](../second_chance) with `tries` at `2` instead: it is the same rule with a longer try, and the guess goes out at the second ask. For questions that never repeat themselves, a try then costs two calls instead of one, which is little with `often` at `64`. The second try of `earning` is lost in the same way, and with `often` at `1` nobody would ever go ahead.

## Who keeps a sequence

A question that waited for the check of its guess isn't in any call for a moment, and its sequence is free. So is that of a long prompt between two pieces. A new question could take it. Then the first one would have to be computed again from its beginning, and every shorter question could pass it meanwhile. So the engine settles first who keeps a sequence, and the adviser orders the others:

* **A sequence belongs to the question that last went into it,** until that question ends or its client leaves. What is stored there doesn't matter. If a call fails, the sequence stays with its question, only empty, and the question starts again there. There is one exception: if a reply rides in two calls and the older one fails, it may take a second free sequence while the younger call is out. Then it has both until it ends.
* **What belongs to somebody is closed to everybody else,** also while its owner is in a call and not choosing. Others may copy from it.
* **Whoever owns one always goes,** as far as the rules for pieces give it tokens. The adviser has no last word about it.
* **One sequence is always there for the oldest question:** it owns one, or one belongs to nobody. So if it owns none, it goes first in a call and takes that one before any other new question. If the free ones are busy, the next call waits until the one that is out has landed.
* **A new question that goes on from a finished one,** such as the next turn of a chat, gets a sequence that belongs to nobody if all that is stored there is the beginning of its text, the longest one first. Then it goes too, ahead of older new questions but not of the oldest one. That is only a preference: if the oldest question has no other place, it gets this one.
* **Any other new question** gets the sequence that the adviser names, if it is free and belongs to nobody and nobody prefers it, and otherwise the first such one.

These theorems guard this, for any adviser, any guesser and any rules:

* `house_first` and `house_step`: from the start, and after every step of the engine, the oldest question owns a sequence or one belongs to nobody, and every question owns one or waits.
* `keeps_its_own_always`: whoever owns or prefers a free sequence finds it still free when its turn comes, and goes there if it goes.
* `keepers_go`: whoever owns or prefers one is told to go, whatever the adviser says. After that, `feed` may still give it nothing in a call.
* `writers_go_here`: if it lacks at most one token, it is told to go whatever `feed` says, too. Only the limits of a call's size can still leave it out.

If another call is out, whoever stands first has a place of its own, or a start waits. Sometimes every reply that could go ahead has a guess and would wait for its check. If nobody else has a place then, the first of them does without its guess once and goes ahead by one token.

## Who goes when a call is full

A call can only take so many words, so with long prompts not every reply that is being written fits into it. Then the order decides who is left out:

1. The oldest question.
2. Whoever owns a sequence and waits, the longest waiting first. So whoever was left out of the last call comes before those who have just landed.
3. The replies that go ahead. They are in the call that is out, so leaving them out costs them less.
4. New questions.

Whoever had a turn stands behind everybody who was left out, also a question that is read in pieces and got only the next piece. The likely price: a long question may get its first token somewhat later when the calls are full.

Nobody has to remember who was left out: the order of the waiting questions tells it. The rules for pieces work through the same order, but what a rule makes of it is its own matter. [`shared_budget`](../shared_budget), for example, serves whoever lacks a single token first.

How long a running reply can go without a token is counted in [`pauses`](../pauses), and `never_silent_for_long` proves it for this engine, whatever the rules are. For the default's limits it gets a token from at least every second call, as long as its own call doesn't fail and calls come back in order.

## One group or two

A question that guesses waits for the call that is out. The others don't. So the questions can fall into two groups whose calls take turns, each of them half empty, and that may take longer than one full call.

The rule `gather` decides about it. While one call is out, it says whether the next may start beside it. It sees how many questions of that call would go on in the next one, how many entries are out, and how many questions wait. [`enough_ahead`](../enough_ahead) starts the next call only if enough of them go on. With `0` it always does.

A call that is held back starts as soon as the other has landed, and then the groups are together again. A rule that always says no gives one call at a time. It can't stop the engine, because it isn't asked while nothing is out.

## Pieces of long prompts

Two rules say how large a piece may be. Both count the tokens that still have to be computed, without those that some sequence already holds.

* **`first`** is asked about the oldest waiting question alone, for example [`fixed_chunk`](../fixed_chunk) at `256`. If the prompt is longer than that, only a piece goes. With `0` the oldest goes whole.
* **`feed`** is asked about everything that could go in the call, for example [`shared_budget`](../shared_budget) at `512`. It cuts the other new questions. One that gets nothing waits for a later call. A reply that needs only its last token computed goes even then, so `feed` can't stop it.

A question that goes ahead always goes. `feed` can't hold it back or cut it.

**Pieces follow each other without a pause.** The next piece of the oldest question goes into the same sequence while the last one is still being computed there, even if no other sequence is free. Tokens that one piece has computed aren't sent again with the next.

**The oldest gets ahead with every piece.** Only a piece that goes further than the one before is sent. If the rules ask for less, for example because the sequence was lost, the oldest goes whole. That way no rule can keep a question waiting for ever, as is proved.

**After a failure a prompt goes whole.** If a question fails, it is asked once more, and that time in one piece. The running replies wait for that call. If a piece fails, the engine notices only at the end of the prompt, because nobody waits for a piece's answer. The pieces behind it still go out and fail too.

## Starting from a running reply

The number `reach` says how many tokens a new question may take over from a sequence that is still running. A piece needs that too, since it goes on from the piece before it.

* **`4294967295`:** as many as there are. Take this one, unless your callable fails often.
* **`0`:** none, and that also turns pieces off, so long prompts go whole. Only sequences at rest are used, as in `overlapped`.

**The gain:** a beginning that a running reply has already computed isn't computed again.

**The price:** the call that the question starts from may fail, and then the question fails with it. The engine can't always tell whose failure it was. So it passes on no failure of a question that was allowed to start this way, and asks it once more. That time it neither starts from a running sequence nor guesses, and what comes then counts. A question that fails for its own reasons costs one more call because of this. After a failure, a long prompt is also computed anew as far as no sequence at rest has it, and the running replies wait for that call.

## What it needs

* **A callable that takes names for tokens to come**, for example [`process`](../../../callables/process/README.md).
* **One trusted port.** No other port may be trusted.
* **An adviser** that [`Advises`](../advising/specs/Lib.antt), such as [`ranking`](../ranking), **two rules for pieces** that [`Feeds`](../feeding/specs/Lib.antt), as above, **a rule for the next call**, such as [`enough_ahead`](../enough_ahead), **a guesser** and **a count**, such as [`fixed_count`](../fixed_count).

## When something goes wrong

It behaves as `overlapped` does, with these additions:

* **A guess is wrong:** the reply keeps the tokens up to the first wrong one, and the stored text is cut back to them.
* **A question fails that was allowed to start from a running sequence:** it is asked once more, as said above.
* **A call fails for now:** its questions are asked again, without a guess and without starting from a running sequence.

It is proved that every question ends in one of two ways: with its answer, or with word that it failed. That holds for any guesser, any count, any two rules for pieces and any rule for the next call, however bad the guesses or the sizes are. The proof relies on the callable to answer its calls and not to put off the same question for ever.

## What is missing

* **Rules for pieces that measure how long calls take**, such as [`timed_cuts`](../timed_cuts). The engine doesn't tell the rules any times.
* **Both at once:** guesses for a question that also goes ahead.

It has served a real model through vLLM, with the same replies as the default engine, at `float32`.
