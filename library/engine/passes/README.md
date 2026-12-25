# Choosing the next call in small steps

An engine decides again and again what goes into the next call: which questions, in which sequence, how much of a prompt, which guesses. `passes` cuts that into a row of small steps, so that somebody with a new idea about one of them writes one step and no engine.

## The three words

* **A pass** gets a `View` and a `Draft` and gives back a changed draft. It may keep something between calls. [`Pass`](specs/Drafting.antt) is its statement, and the trait of the same name in [`lib.rt`](src/lib.rt) its program. `and_then first second` puts two in a row.
* **A floor** says what every call has to hold, as a table: for each sequence, which question keeps it and how many tokens it reads at least. `both first second` joins two floors. What the first asks for stays.
* **`under floor row`** puts a floor beneath a row. It lays the table before the row runs, and afterwards mends every line that goes against it.

`under_honours` proves the last point for any row. So a pass that chooses badly costs time and never costs a question what a floor gives it.

## What a pass sees and says

The `View` has the texts in the sequences, a `Mark` for each sequence (is it free, and whose is it), and an `Ask` for each question: what is unread, how much of it each sequence already holds, and whether it goes ahead of an answer that is still to come (`rides`). `questions`, `asked`, `stored` and `seen` hold the facts that guessers, orders, worths and counts of the library ask for. `asks`, `questions`, `asked` and `seen` have the same order.

A `Line` of the draft is a wish for one question:

| Field | Meaning |
| --- | --- |
| `ask` | The question's number |
| `goes` | Whether it goes into the call |
| `seat` | The sequence it would like. A number that no sequence has means that it doesn't mind. |
| `read` | How many tokens of its text to read |
| `guess` | Tokens to check beyond the text |
| `draw` | How many tokens the callable may draw beside the first |
| `at` | Where the question stands in `asks`. It's only a hint: `place_in` checks it and searches if it's wrong. |

The order of the lines is the order in which [`shared_out`](../shared_out) gives them room.

**What a pass reads.** It runs at every step, and a text can be very long. Read lengths, beginnings and ends of texts, not whole ones. `asks` says how much of each question the sequences hold already, and `asked` and `stored` have the lengths. If you compare two texts, the first tokens nearly always settle it.

**Whether a question has begun** is in no field yet. If it owns a sequence, or if `given` of its entry in `asked` is above 0, it has. A long prompt that is read in pieces has begun and has been given nothing. [`few_begin`](../few_begin/specs/Beginning.antt) asks for both. One case stays open: after a failed call `given` can be 0 again, though the reply has already said something.

## Write one

1. A new package that uses `passes`, with a statement of type `Pass` and a program for the trait. Copy [`piece_at_most`](../piece_at_most), the smallest: it changes one field and remembers nothing. [`repeats_wait`](../repeats_wait) remembers something.
2. A `know` line that says `(passes.Passes NAME)`. It asks for nothing, so the proof is `tt`. It's how EVOLVE finds the pass.
3. Two files under `proofs`. `Invariants.antt` says for each loop of the program what holds in every round, and `Lib.antt` which lemmas the prover may use. Both of `piece_at_most` are a good start.
4. Give each argument a premise that names its values, first as a range and then with a few single values to start from. Without it the search can't choose one. [How to write them](../../../CONTRIBUTING.md#let-a-search-vary-it).
5. Hand `kept` on as you got it. It's the floors' table, and what you change there is thrown away.

An order for questions, a worth for stored texts, a guesser or a count needs no pass of its own: [`ordered_by`](../ordered_by), [`seated_by`](../seated_by) and [`guessed_by`](../guessed_by) take the ones that the library has.

### If your pass sets a limit

**Count what `kept` asks for.** The floors put their lines in after your pass. If it lets four new questions begin and a floor adds one, five begin. So look through `kept` first, take off your number what stands there, and share out only the rest. [`few_begin`](../few_begin/specs/Beginning.antt) does it, and `whole_call_at_most` beside it proves the number with the floors' part counted in.

**A later pass can undo it.** It may set `goes` again on a line that you held back. A limit holds for certain only if the passes after it leave `goes` alone or only take away. Say in your statement what it speaks of: your own draft, or the whole call.

### Send it in

With write access, push the branch as `try/NAME` first: GitHub proves the package, and nothing has to be installed on your machine. Otherwise [prove it yourself](../../../CONTRIBUTING.md#contribute-a-part-of-the-engine). Then open a pull request. If it holds nothing but new packages, and those only what [the rules](../../../CONTRIBUTING.md#show-what-a-new-part-is-for) allow, it's merged by itself once the proof holds.

A `README.md` in the package sends it to a person. So let the names in the statement and the theorems speak, say in the pull request what the pass is for, and bring a page later in a pull request of its own if it needs one.

## Put a row together

A row is a term. This one lets short questions go first, seats them where the text was used longest ago, reads prompts in pieces, and has both floors beneath it:

```
(passes.under (passes.both owners_stay.owners_stay (oldest_goes.oldest_goes 256)) (passes.and_then (passes.and_then every_ask.every_ask (passes.and_then (ordered_by.ordered_by shortest_prefill.shortest_prefill) (passes.and_then (seated_by.seated_by least_recent.least_recent) (piece_at_most.piece_at_most 256)))) (shared_out.shared_out 512 112)))
```

It has seven parts besides the joints: two floors and five passes. `every_ask` comes first, because it writes the lines, and `shared_out` last, because it makes them fit. A pass in between sees what those before it have wished, and a later one may overrule an earlier one.

**Write it in this form:** the passes as a chain, and `shared_out` outside, as the second part of the last `and_then`. What is proved about the size of a message, in [`floors_bind`](../floors_bind/specs/Fitting.antt) and [`floors_case`](../floors_case), speaks only of rows that end like this. A row with `shared_out` inside the chain makes the same calls, but those bounds can't be used for it as they stand.

**The two floors are all that the library has.** Keep both.

* [`owners_stay`](../owners_stay/specs) keeps a sequence for the question that owns it. It makes the owner go only if a single token of it is unread. One that has more to read, after a failure for example, keeps its sequence and can still be left waiting by the row.
* [`oldest_goes`](../oldest_goes/specs) `piece` makes the oldest question go in every call in which its sequence isn't busy, with up to `piece` tokens.

**Let the search write the log, not your hand.** A log also has to name steps in between, or EVOLVE refuses it as unproved. Put this into a file, here `$WORK/row`:

```
(problem
  (inputs (ground contract.Ground))
  (params (row passes.Pass))
  (require (passes.Passes row))
  (yield row passes.Pass)
  (ensure (passes.Passes result))
  (promise total))
```

Then ask for everything that fits, or for the log of your row, with your term in place of `TERM`:

```bash
framework/first/build ask -p "$WORK/row" parts 3
framework/first/build ask -p "$WORK/row" candidates 8 '(row TERM)'
```

The second prints a whole `(log …)`. If it finds none for a long row, try a larger number than 8. Save that log, and [`instead`](../../../framework/first/INSTEAD.md) exchanges one part of it. `DEPTH=8` lets it look deep enough for a long row from the start:

```bash
DEPTH=8 PROBLEM=$WORK/row SELECTION=$WORK/row-log framework/tools/instead shortest_prefill OUT
```

**See every row one step from yours.** [`neighbours`](../../../framework/first/INSTEAD.md#one-step-in-a-row-of-passes) takes an engine's log with your row in it and writes a log for each: with a pass put in, one left out, or two that touch exchanged. `instead` exchanges a part, `neighbours` changes the row itself.

**Let the search fill one place.** Put a name of your own where a part would stand, here `order`:

```bash
framework/first/build ask -p "$WORK/row" candidates 8 '(row (passes.under (passes.both owners_stay.owners_stay (oldest_goes.oldest_goes 256)) (passes.and_then (passes.and_then every_ask.every_ask (passes.and_then (ordered_by.ordered_by order) (passes.and_then (seated_by.seated_by least_recent.least_recent) (piece_at_most.piece_at_most 256)))) (shared_out.shared_out 512 112))))'
```

You get whole logs with different orders in that place, but not every order there is. An order that takes another one, such as [`begun_first`](../begun_first), comes in many forms and fills much of the list. `(stopped budget)` at its head says that there are more: `framework/first/build --budget 512 ask …` allows more answers.

Leave only one place open at a time: with two, the many choices for the second use up the answers before the first one changes. If you leave the whole row open, you mostly get single passes, since nothing that `Passes` says makes a long row better than a short one.

The problem has to `ensure` what you're looking for, as the one above does. If it only `require`s it, the answer is empty and doesn't say why.

**If `candidates` comes back empty,** ask what the row lacks. Most often it's a number that nobody has listed yet:

```bash
framework/first/build ask -p "$WORK/row" lacking '(passes.Passes TERM)'
```

For a row with `oldest_goes 128`, `piece_at_most 128` and `shared_out 256 112` it said, before the library knew these numbers:

```
(lacking
  (gap (oldest_goes.Piece 128)
    (holds (oldest_goes.Piece 256)))
  (gap (piece_at_most.Most 128)
    (holds (piece_at_most.Most 256)))
  (gap (shared_out.Tokens 256)
    (holds (shared_out.Tokens 512) (shared_out.Tokens 112))))
```

So the parts fit, and only the numbers are unknown. Take one that stands under `holds`, or bring yours along with a `know` line, as [`pass_values`](../pass_values/package.evolve) does. A `gap` with nothing under it isn't about a number: look for another part there.

This shows that the parts fit together, not that the row is a good one.

**On GitHub** there's no command that takes a term and builds the row. What there is needs the finished log: with [`case/problem` and `case/log`](../../../CONTRIBUTING.md#show-what-a-new-part-is-for) in your package, the engine is built before the merge. To get the log you need EVOLVE on some machine.

## Run it

[`by_passes`](../by_passes/specs/Lib.antt) turns a row into the part of [`running_ahead`](../running_ahead) that decides, and `ahead_by` is the engine around it. With your row in place of `ROW`:

```
(running_ahead.ahead_by ground (by_passes.by_passes (enough_ahead.enough_ahead 90) ROW 4294967295))
```

The engine's log then begins with the steps of the row's log, each `(state …)` as it stands. After them come the engine's own, as in [`conversing-log`](../../../framework/first/conversing-log), with this term in place of `(live_back.live_back ground)`:

```
(log
  (state (passes.Passes …))
  (state (serving.Told dialect (narrowed.narrowed ground)))
  (state (contract.Narrowed ground (narrowed.narrowed ground)))
  (bind engine …))
```

[`guard/play`](../../../framework/first/guard/play) plays such a log and says whether a reply stands still.

The engine has the last word, for any row: the first question of a call goes even if the row leaves it out.

## What it doesn't say

* Whether a row is fast, or a good one.
* That an engine carries the plan out. The floors speak of the plan.
* Which stored text a question starts from, and whether it may go ahead. A row can't choose either.
* When a call starts. A row is asked once a call is to be made.
* What becomes of a reply whose entry fails. The engine decides whether it's asked again, and [`running_ahead` says when](../running_ahead#when-something-goes-wrong).
