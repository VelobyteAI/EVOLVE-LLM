# A back that keeps two calls going, guesses, and cuts long prompts

`running_ahead` sends the next call while the last is still being computed. A reply with a guess sits out a call until it is checked, so a check has to bring over two tokens. Prompts go in pieces by `first` and `feed`, which learn no times here. The oldest question always goes, and who has a place keeps it. It takes an adviser, `first`, `feed`, `gather`, a guesser, a count and `reach`, and shares no memory.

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

* **A sequence belongs to the question that last went into it,** until that question ends or its client leaves. What is stored there doesn't matter. If a call fails, the sequence stays with its question, only empty, and the question starts again there. If a reply rides in two calls and its entry in the older one fails or isn't ready, its sequence is busy until the younger call has landed. It waits for that and takes no second one. If it stands first, the next call waits with it, and that call then has none beside it. Otherwise only the reply itself sits out.
* **What belongs to somebody is closed to everybody else,** also while its owner is in a call and not choosing. Others may copy from it.
* **Whoever owns one always goes,** as far as the rules for pieces give it tokens. The adviser has no last word about it.
* **One sequence is always there for the oldest question:** it owns one, or one belongs to nobody. So if it owns none, it goes first in a call and takes that one before any other new question. If the free ones are busy, the next call waits until the one that is out has landed.
* **A new question that goes on from a finished one,** such as the next turn of a chat, gets a sequence that belongs to nobody if all that is stored there is the beginning of its text, the longest one first. Then it goes too, ahead of older new questions but not of the oldest one. That is only a preference: if the oldest question has no other place, it gets this one.
* **Any other new question** gets the sequence that the adviser names, if it is free and belongs to nobody and nobody prefers it, and otherwise the first such one.

These theorems guard this, for any adviser, any guesser and any rules:

* `house_first` and `house_step`: from the start, and after every step of the engine, the oldest question owns a sequence or one belongs to nobody, and every question owns one or waits.
* `keeps_its_own_always`: whoever owns or prefers a free sequence finds it still free when its turn comes, and goes there if it goes.
* `keepers_go`: whoever owns or prefers one is told to go, whatever the adviser says. After that, `feed` may still give it nothing in a call.
* `no_call_starts_beside` and `behind_the_first_it_waits`: while the sequence of a question that is asked again is busy, no call starts if it stands first, and otherwise it's told to wait.
* `writers_go_here`: if it lacks at most one token, it is told to go whatever `feed` says, too. Only the limits of a call's size can still leave it out.

If another call is out, whoever stands first has a place of its own, or a start waits. Sometimes every reply that could go ahead has a guess and would wait for its check. If nobody else has a place then, the first of them does without its guess once and goes ahead by one token.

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

**After a failure a prompt goes whole.** If a question fails that came into the call anew, it is asked once more, and that time in one piece. That holds for every reply that guesses, since it comes in anew after each check. The running replies wait for that call. If a piece fails, the engine notices only at the end of the prompt, because nobody waits for a piece's answer. The pieces behind it still go out and fail too.

**A reply that goes ahead without a guess is given up when its entry fails,** as [the interface](../../../framework/vendor/CALLABLE.md) says of a failed entry. It isn't asked again.

## Starting from a running reply

The number `reach` says how many tokens a new question may take over from a sequence that is still running. A piece needs that too, since it goes on from the piece before it.

* **`4294967295`:** as many as there are. Take this one, unless your callable fails often.
* **`0`:** none, and that also turns pieces off, so long prompts go whole. Only sequences at rest are used, as in `overlapped`.

**The gain:** a beginning that a running reply has already computed isn't computed again.

**The price:** the call that the question starts from may fail, and then the question fails with it. The engine can't always tell whose failure it was. So it passes on no failure of a question that was allowed to start this way, and asks it once more. That time it neither starts from a running sequence nor guesses, and what comes then counts. A question that fails for its own reasons costs one more call because of this. After a failure, a long prompt is also computed anew as far as no sequence at rest has it, and the running replies wait for that call.

## Another way to choose

`running_ahead` is one case of `ahead_by ground thinker`. The back keeps the calls, lands what comes and tells the clients. The thinker is asked before each call who goes, where, with which guess and how far a prompt is read. `by_parts` is the thinker made of the seven parts above, and `running_ahead` is `ahead_by` with it.

`ahead_by ground thinker` keeps up to two calls going, lands them and answers the clients. Its `thinker` says who goes, with which guesses, how far a prompt is read, and whether a second call starts. But the oldest question always goes, and whoever has a sequence keeps it. `running_ahead` is this with `by_parts`; take it for another thinker. It ignores what the thinker says about shared memory; `sharing_by` heeds it.

`sharing_by ground thinker` is `ahead_by` for a port whose sequences share one memory: a call takes only what fits in the `memory` that the thinker tells, and texts are given back when room is needed, to be computed again if their question goes on. So more sequences can be open than would fit at full length. `by_parts` tells of no shared memory, so with it alone nothing is shared and the proof doesn't apply.

`counted_within most count` cuts every number that `count` gives to at most `most`; 0 turns guessing off. `count` doesn't learn of it, so what is cut off goes to no other question. An engine with shared memory needs such a limit to know how much room a question takes, and `any_parts_guess_within` proves it for `by_parts`.

`by_parts adviser first feed gather guesser count reach` is the thinker that `running_ahead` uses, for `ahead_by`. The `adviser` orders new questions, `first` and `feed` size the pieces of prompts, `gather` says whether a second call starts, and `guesser` and `count` make the guesses. `reach` 0 takes nothing from running sequences and makes `first` and `feed` useless; `hearing_parts` also hears reported guesses.

`ahead_by_does` holds for ANY `Thinker`: every client gets its reply to the end, whatever the thinker wants. It doesn't say that the reply comes without long waits. A thinker can still hold a reply back for many calls, so play a new one in [the guard](../guard_play) as well. So a new way to choose needs no proof about calls, only a program that does what its meaning says. What the back takes from a thinker and what it doesn't:

* The first question always goes, and the order of the others stays the back's own.
* After the first question of a call, each one is TOLD its own sequence if that one is free. Otherwise it's told a free one that belongs to nobody: the one the thinker names, or else the first. If there's none, it waits for the next call. That's what `told_only_its_own_or_nobodys` says. It speaks of what a question is told and not of where it ends up. The back takes the sequence it's told if that's still free, and otherwise the first free one, whoever owns it. So the same step also sets aside what the first question is going to take. `only_one_gives_way` computes a case of that, and there's no theorem for every case yet.
* The first question is the one exception, and only if no call is out and every free sequence belongs to somebody (`first_takes_only_when_all_owned`). Then it takes one, because everybody gets an answer. While a call is out, it waits for that one instead. A thinker that never lets more questions begin than there are sequences doesn't get into this.
* A question that failed or wasn't ready waits until its own sequence is free again. If it's the first, the next call waits with it. A prompt that's being read in pieces may go on while its last piece is out. The thinker's advice doesn't say which of its sequences are at rest, so a free one is set aside for the prompt in case it can't stay in its own. If there's none to set aside, it waits a call.
* A reply that goes ahead stays in its sequence, and so does a prompt whose reading has begun. A thinker's wish for another one isn't heard.
* A reply that would go ahead sits this call out if the thinker has a guess for it.
* Guesses are cut to the vocabulary, to the number the thinker allows and to what's left of the reply.

### If you write a thinker around another one

Every promise here holds whatever your thinker does, so a proof won't tell you that replies stand still behind it. No reply waits for ever. But only the oldest question is safe from a long wait: any other can wait until all older ones are done. If your engine isn't to leave replies standing, keep to this:

* **`stays_out` names no question that has begun.** It's meant for new ones. `gives_way` keeps to it.
* **Tell a question that has begun and isn't in any call to go.** `go` may be false for a reply that would go ahead: it's in a call already and comes back when that lands.
* **`holds_back` and `gathers` may put the second call off, but only until the first lands.** They aren't asked if no call is out.
* **`gives` names no text of a question that has begun,** or that one is read again from its beginning. A rule that lets in only what fits to its end never needs to (`Starts_keep_room` in [`gives_way`](../gives_way)).
* **If you must break one of these, count.** Keep a number for each reply, and let it go after so many calls in a row. A reason that can come back in every call, such as a new prompt that waits, holds a reply back as long as the reason lasts.

These are conditions for one thinker. No theorem says yet that an engine whose thinkers all keep to them has no long waits, so play it in [the guard](../guard_play), also with more clients than places.

**If the callable reports guesses, [`rides_apart`](../rides_apart) around your thinker saves calls.** A reply that is in one call can go into the next by naming the token to come. It gets one token there, and the guesses that the callable has ready for it stay unused in that call. It doesn't get stuck that way: as soon as an answer brings guesses for it, it stays out of the next call, rests when its own is answered, and goes on with guesses. With `rides_apart` at 1, it doesn't ride by a name at all while a question that isn't under way goes.

Pass on every method that you don't change, `hears` too: it brings the guesses that the callable reports to the guesser inside. Notes of your own stay as they are then, since nothing was asked.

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

## Its places

`running_ahead.adviser` is asked before each call about all open questions that could go, also those without a place. The oldest and whoever has a sequence, or goes on from the whole text in a free one, go anyway. It decides which other new ones go and in which free sequence. A reply still in a call that it refuses misses one call. A budget in it counts prompts whole, as they are cut later.

`running_ahead.first` says how many tokens of the prompt at the head of a call are read, nearly always the oldest question's; 0 is the whole. It is asked once a call about this one alone, and not if the head is a reply under way. `fresh` is what no sequence holds. Times and room are never reported, so a rule that learns stays at its start. A piece that gets no further goes whole. `reach` 0 turns it off.

`running_ahead.feed` says before each call how many tokens each question may read. It counts only for prompts behind the first: fewer than `fresh` is a piece, 0 waits for a later call. Whoever lacks one token goes anyway, and the first goes by `first`. `goes` is false for those the adviser refuses. Times and room are never reported, so a rule that learns stays at its start. `reach` 0 turns it off.

`running_ahead.gather` says whether the next call starts beside the one that is out; no means it waits until that one lands. It is asked at arrivals and answers, but not when no call is out, so it can't stop the engine. `ahead` are the replies of that call that can go on, `out` its entries, `waiting` all who wait, also without a place. If the callable takes no names for tokens to come, it isn't asked.

`running_ahead.guesser` gives the guesses for each call and is asked about all open questions in line, also those without a place and replies whose last answer is still out. A guess for one of these isn't sent; it only keeps the reply out of this call, so one that always guesses stops replies from going ahead. `count` bounds each guess. Guesses that the callable reports aren't told to it.

`running_ahead.count` says before each call, and before the guesser is asked, how many tokens each question may guess; 0 is none. `running` is the length of the list: all who wait, also without a place, and replies still in a call, but not those being checked. `fresh` is what must be read, a whole prompt or 1 for a reply; `left` goes by the limit; `tried` and `right` are the question's own guesses and start at 0.

`running_ahead.reach` is how many tokens a question may take over from a sequence that is still being computed. Pieces need that, as each goes on from the last. 4294967295 is no bound. 0 takes over none and turns pieces off: prompts go whole, `first` and `feed` aren't asked, and only sequences at rest are copied from. If the call it started from fails, the question is asked once more.
