# Small cases of `running_ahead`, computed

`tried_ahead` is no part of an engine. It runs [`running_ahead`](../running_ahead) on small made-up cases, and the checker computes what goes into each call. The engine's own theorem says that every question is answered. These examples say who goes when, who guesses, and who keeps a sequence.

Read them to see how the engine behaves, and look at them after a change to it. If a change alters one of these cases, the example no longer checks. Then either the change is wrong or the example is out of date, and somebody has to decide which.

## What is shown

| File | Cases |
| --- | --- |
| [`Keeping`](specs/Keeping.antt) | A reply that waits for the check of its guess keeps its sequence, although all are taken and an older question needs one. When every free sequence is kept, a chat's next turn gives way before a reply in the middle of writing. If a reply rides in two calls and the younger one fails, a new question doesn't take its sequence. |
| [`Examples`](specs/Examples.antt) | Who may guess, who has to stop, and when they may try again. Every guess goes out if nobody waits for a sequence, even when all are in use. With [`worthwhile`](../worthwhile), [`earning`](../earning) and [`second_chance`](../second_chance) |
| [`Pieces`](specs/Pieces.antt) | Replies go on beside the pieces of a long prompt, no token of it is sent twice, and after a failure it goes whole |
| [`Put_off`](specs/Put_off.antt) | A question that is never ready stays in one sequence, whether it's the oldest or not. With the parts of [`live_back`](../live_back) but no guesses |
| [`Cutting`](specs/Cutting.antt) | The rule for pieces that these cases use |
| [`Gathering`](specs/Gathering.antt) | With [`enough_ahead`](../enough_ahead) at `90`, two groups of guessing questions join in one call. At `0` they stay apart. |

[`Driving`](specs/Driving.antt) drives the engine: it starts the calls, answers the older one first, and lists what each call holds.

## Add a case

1. Work out by hand what you expect, call by call.
2. Write the questions with `good` (its guesses are right) or `poor` (they aren't), and choose what to look at in an entry, such as its question and its sequence.
3. State the list you expect and prove it with `refl`. If it is wrong, the error shows the first place where the two differ.

Check a case that is to guard against a fault on the engine that has the fault, too. It has to fail there.

## What it can't show

Each example is one case, not a statement about all of them. The model, the guesser and the adviser are made up: the adviser lets everybody go. How long anything takes doesn't appear.
