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

## Write one

1. A new package that uses `passes`, with a statement of type `Pass` and a program for the trait. Take the smallest that is like yours: [`piece_at_most`](../piece_at_most/src/lib.rt) changes one field and remembers nothing, [`repeats_wait`](../repeats_wait/src/lib.rt) remembers.
2. A `know` line that says `(passes.Passes NAME)`. It asks for nothing, so the proof is `tt`. It's how EVOLVE finds the pass.
3. Give each argument a premise that names its values, as `Most` does in `piece_at_most`. Without it the search can't choose one.
4. Hand `kept` on as you got it. It's the floors' table, and what you change there is thrown away.

An order for questions, a worth for stored texts, a guesser or a count needs no pass of its own: [`ordered_by`](../ordered_by), [`seated_by`](../seated_by) and [`guessed_by`](../guessed_by) take the ones that the library has.

## Put a row together

A row is a term. This one lets short questions go first, seats them where the text was used longest ago, reads prompts in pieces, and has both floors beneath it:

```
(passes.under (passes.both owners_stay.owners_stay (oldest_goes.oldest_goes 256)) (passes.and_then every_ask.every_ask (passes.and_then (ordered_by.ordered_by shortest_prefill.shortest_prefill) (passes.and_then (seated_by.seated_by least_recent.least_recent) (passes.and_then (piece_at_most.piece_at_most 256) (shared_out.shared_out 512 112))))))
```

`every_ask` comes first, because it writes the lines, and `shared_out` last, because it makes them fit. A pass in between sees what those before it have wished, and a later one may overrule an earlier one.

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

No engine takes a row yet, so this shows only that the parts fit together.

## What it doesn't say

* Whether a row is fast, or a good one.
* That an engine carries the plan out. The floors speak of the plan.
* Which stored text a question starts from, and whether it may go ahead. A row can't choose either.
* When a call starts. A row is asked once a call is to be made.
