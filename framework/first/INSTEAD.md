# What else could stand here?

An engine is a term made of parts, written in a file called a log. The present one is [`conversing-log`](conversing-log). Name a part that you find in it, and `instead` writes one new log for every part of the library that fits in its place. Everything else stays as it is.

```bash
framework/tools/instead shortest_prefill OUT
```

It needs `RATTLE_SDK`, as [the build](README.md#build-and-run) does. The new logs are in `OUT`, each named after the part it brings in.

## Questions you can ask

| Question | Command | Takes |
| --- | --- | --- |
| What else could order the questions? | `framework/tools/instead shortest_prefill OUT` | seconds |
| How many tokens could be guessed at once? | `framework/tools/instead fixed_count OUT` | seconds |
| Several cards: what else could share out the questions? | `PROBLEM=spreading framework/tools/instead least_loaded OUT` | seconds |

You can start from any other log as well. These two start from [selections](selections) beside the present one:

| Question | Command | Takes |
| --- | --- | --- |
| What else could guess the next tokens? | `SELECTION=framework/first/selections/running_ahead/log framework/tools/instead sure_match OUT` | seconds |
| What whole engine instead? | `SELECTION=framework/first/selections/running_ahead/log framework/tools/instead running_ahead OUT` | about three minutes |
| Several cards: what else could run on each card? | `PROBLEM=spreading SELECTION=framework/first/selections/spread_ahead/log framework/tools/instead running_ahead OUT` | about three minutes |

The first use after a change of EVOLVE takes longer, because EVOLVE is built first.

A log may name a whole engine by one word. If the part you ask for stands inside such an engine, `instead` reads its definition and tells you. The new logs then spell the engine out.

Some parts go around another one. `begun_first`, for example, puts replies that have begun before the order it is given. Such a part is put around the one that stood there, so you see `(begun_first.begun_first shortest_prefill.shortest_prefill)`.

## Narrow it down

| Setting | Meaning |
| --- | --- |
| `PROBLEM` | What the engine has to do: `conversing`, `welcoming`, `spreading` or the path of a problem. `conversing` if you say nothing. |
| `SELECTION` | The log to start from, for example one that `instead` wrote. The present selection of the problem if you say nothing. |
| `ONLY` | A pattern for the names of the new parts, such as `ONLY=running_ahead`. |
| `CLOCK` | Seconds for each question to EVOLVE. |
| `DEPTH` | How deep EVOLVE looks, `4 8` if you say nothing: first 4, then 8 if the list was cut short. If it still was, `instead` says "This list may be short", and `DEPTH=16` may find more. |

If a part stands in several places, the first is taken and you are told. `least_recent:2` names the second.

## One step in a row of passes

Some engines decide by [a row of small steps](../../library/engine/passes), one pass after the other. `neighbours` lists every row that is one step away from the one in a log:

```bash
framework/tools/neighbours framework/first/selections/in_steps/log OUT
```

It puts each kind of pass that the library has into each place, leaves each pass out, and lets each two that touch change places. `OUT` has to be empty. There you find one log for each row, named after what was done, such as `137-repeats_wait-left-out`. To exchange a pass for another kind, or to change the order or guesser inside it, ask `instead`.

* **They all stand, and that says nothing about how good they are.** Nearly every row stands, a foolish one too: `every_ask` writes the lines and belongs at the beginning, and `shared_out` makes them fit and belongs at the end, but EVOLVE doesn't know that. [`guard/play`](guard/play) shows where a reply stands still, and [`guard/beside`](guard/beside) whether the step changes anything in that game.
* **"Equal to the end" means that nothing was seen in this game**, not that the step does nothing. A pass may be there for a case that the game never brings: without `repeats_wait` it plays the same. So put such a row aside, and don't throw it out.
* **A pass that is put in has the first numbers that the library lists**, or those of the same kind in the row.
* **The log has to have one row.** If a name stands for it, `neighbours` spells it out.
* **Grouped rows are written as one line of passes**, with the last one by itself behind it. What [`floors_bind`](../../library/engine/floors_bind/specs/Fitting.antt) proves about the size of a call is said of rows of that form that end in `shared_out`. Where a step puts another pass at the end, the name says "changes the last pass": there those bounds may not speak of the new row.

`PROBLEM`, `DEPTH` and `CLOCK` mean the same as for `instead`.

## All that can be varied, for a program

`instead` answers a person, one part at a time. A program that searches wants everything at once:

```bash
framework/tools/domains framework/first/conversing-log > domains.json
```

It takes under a minute and prints JSON. Under `parameters` stand each place of the log with the parts that fit there, and each number with its bounds:

```
"ranking.order": {"kind": "str", "choices": ["shortest_prefill", "begun_first", ...], "default": "shortest_prefill", ...}
"second_chance.gain": {"kind": "int", "min": 0, "max": 65535, "default": 100, "values": [0, 50, 100, ...], "when": ...}
"ranking.order=min_srpt_cache_order.hw": {"kind": "int", ...}
```

**Names** are the part and its own parameter, as its package writes it. What comes only with a choice has the place and the choice in front. If a part stands twice in the log, its place stands in front, with a slash. In a row of passes a place has the name of the pass that stands there: `passes.and_then[lead_piece]`.

| Key | Meaning |
| --- | --- |
| `default` | What the log has now. For the numbers of a part that isn't in the log: the first row or the first values that the library lists for them. |
| `min`, `max` | Every number between them is proved to fit, with the rest of the log as it is. Without them there are `choices`: only those numbers have a statement. |
| `values` | Numbers that the library lists. Begin with them. |
| `when` | The name counts only if one of these choices is taken at that place, and if that place counts itself. Leave it out otherwise. |
| `build` | What another value costs. `false`: a worker made from this log [with open numbers](README.md#numbers-handed-over-at-the-start) takes this one at its start. `true` at a part: that takes another worker. At a number without this key it isn't known. |
| `round` | These choices go around the part that stands there, which stays inside with its numbers. The others take its place. |
| `terms` | How each choice is written in a log. A name in braces is another entry of this list, and `{here}` is the part that stays inside. |
| `unshown` | The statements that a choice lacks to keep clients apart, as `instead` prints them. If [`Own_words`](../../library/engine/own_words) is among them, nobody has shown that its guesses are free of other clients' words. If only the others are, just their length or moment may tell of others. `not known` stands there if EVOLVE didn't answer, and for a choice that brings a part of that kind inside it, such as `guessed_by` with its guesser. Take it as lacking. A choice that isn't named there lacks nothing that is asked. |
| `unordered` | For orders of questions and of stored texts: statements about whom the choice puts first that it lacks. All of [`goes_first`](../../library/engine/goes_first) or [`goes_out`](../../library/engine/goes_out) stand there if none is shown, so that nobody has said which way round it goes. [`Begun_before_new`](../../library/engine/begun_before_new) stands there by itself if only that is missing: then a running reply can stand still in an engine that doesn't keep a sequence for its question. The default keeps one. **None of this is a fault.** The statements of the first two are small examples, and some orders go against one on purpose, as `longest_output` does. |

Under `ties` stand numbers that are proved only together, with the rows that are. Under `meaning` a sentence says what it means that a statement named in `unordered` is missing. Under `template` stands the log itself, step by step, with names in braces: leave out the steps whose `when` doesn't hold, and put the values in from the outside to the inside.

Each choice was tried in the log with the first numbers for it. Whether two changes fit together isn't said, so ask EVOLVE about the whole log before you build it. The number of places and choices grows with the library, so read the answer again after a change.

Whole engines aren't offered as choices. Start from the log of another one instead.

The problem is found from the log: its name before `-log`, or the file `problem` beside it, or the folder it lies in if a problem is called that. If nothing names one, it refuses and says which file is missing. `PROBLEM` says another one.

Only the back is varied: the parts and numbers behind the front, which decide how requests are served. The front decides what a client may ask for and gets, so no other front is offered, not even one that EVOLVE would accept too. EVOLVE is asked about the back alone, by the statement that the library asks of it for this problem. What was found of the back goes into the log as a `state` line before the `bind`, with the choice in it, so that EVOLVE can prove the back first and the whole engine from that. Every choice is tried in that log, and one that doesn't stand there is left out with a line that says so.

## From choices to a worker

[`framework/tools/candidate`](../tools/candidate) takes names from `domains` with their values and answers with one line of JSON:

```bash
echo '{"ranking.order": "min_srpt_cache_order", "second_chance.gain": 200}' | framework/tools/candidate - OUT
echo '{"ranking.order": "min_srpt_cache_order", "second_chance.gain": 200}' | BUILD=here ROOM=20000 framework/tools/candidate - OUT
```

What isn't named keeps its `default`. The first call only checks: it writes the log and asks EVOLVE whether it stands. The second also builds the worker, proves it and plays the guard. `OUT` keeps every candidate, so use the same one again.

| Key | Meaning |
| --- | --- |
| `name` | Stands for the engine: the choices with all defaults, the log, the library, `framework` and EVOLVE. Equal engines have one name. |
| `worker` | The folder with `offline.verdict`, its axioms and its log, or `null` if nothing was built. |
| `choices` | All names that count, with their values. |
| `kept` | Whether it was there already. |
| `guard` | `clean`, `not played`, or what [the guard](#does-a-reply-stand-still) says of replies that were not finished, broke off or stood still. |
| `remarks` | A list of what else the guard found, such as far more calls than a reply needs. What it also says of the log you started from is left out, with a line that says so. Before them stand remarks about the choices: what `unordered` says of a changed part, and which of its numbers you didn't name. |

It ends with 0 if the candidate stands, with 1 if something of ours failed, and with 3 if the candidate is refused. Then the line is `{"refused": [{"name": ..., "why": ...}]}`. An empty `name` means the choices together. Refused are unknown names, values out of range, names whose `when` doesn't hold, and choices with something under `unshown`. `ALLOW="PLACE=CHOICE ..."` lets such a choice through.

`guard` doesn't look at the log you started from: a standing reply is told even if that log has the same fault. The game is small, so `clean` is a good sign and no more.

`ROOM` is the disk space in MB that building may take. Each engine that is built at the same time needs a home of its own there, and there are at most four. A home that would grow beyond its share is laid down anew. They lie in `HOMES`, by default inside `OUT`, and take their proofs from `EVOLVE_HOME`, or from `PROOFS`, a file that `evolve keep` has written. With `PROOFS` and `DOMAINS` nothing is put into `EVOLVE_HOME`. What isn't there is proved on the way. With `KEEP_FREE`, nothing is built if fewer MB than that are free, and the home is removed. The files must be committed, since the name stands for the commit. `SELECTION` starts from another log, `GUARD=no` leaves the game out.

**If only numbers differ**, nothing has to be built. A worker [with open numbers](README.md#numbers-handed-over-at-the-start) takes them at the start, and the guard can take them as well:

```bash
PROBLEM=opened SELECTION=framework/first/conversing-log RUN_RESULTS_DIR=WORKER framework/first/build
framework/first/guard/build_open WORKER
echo '{"second_chance.gain": 200}' | STANDING=WORKER framework/tools/candidate - OUT
```

`build_open` puts the guard's program for all these numbers beside the worker. `candidate` then gives that worker if the engine asked for is the worker's with other numbers, and plays the guard with them. `name` stands for the worker alone, and `numbers` holds what to hand over to it. Every other engine is answered as before.

For another order or another guesser, build both from a log that has it, into a folder of its own. `STANDING` may also be the folder that holds several such folders: `candidate` takes the one that has the engine asked for. A worker can be used until something it was made from changes: EVOLVE, a package it rests on, or our own files for it. Then it is passed over, and `candidate` says so.

## What the answer means

**A log means that the engine fits**: EVOLVE accepts it for this problem. It isn't built yet, and its worker isn't proved. That happens in the next step.

**It doesn't mean that the engine is faster.** The numbers in a new part are the first that the library lists, not the best.

**"Nothing found" doesn't mean that there is none.** The search has limits. A part that isn't mentioned at all has no statement that says it fits there.

**"Not shown to keep clients apart"** stands beside a part that has no proof of what an engine asks of it that keeps clients apart, as [`labelled`](../../library/engine/labelled) does. The names behind it are the statements that are missing. The replies are the model's own either way, but their timing can tell a client something about the others:

* **`Own_text`**: a guess is made from the question's own text, whole or not at all. Without it, the part may read what other clients sent, as `ring_corpus` does. Then a client can learn that somebody else sent the same words. A part that only shortens guesses lacks it, too, such as [`evenly_cut`](../../library/engine/evenly_cut).
* **`Own_question`**: a guess doesn't depend on the other questions at all. If only this one is missing, as for [`earning`](../../library/engine/earning), a client can learn how much others are guessing, but not their words.

A statement can also be missing only because nobody has proved it. If this matters to you, take a part without this mark, or prove the missing statement for yours.

"Not known whether it keeps clients apart" means that EVOLVE didn't answer that question in time. The engine fits all the same.

A part without the mark doesn't yet keep clients apart in your engine. That takes an engine that promises it. And where no such engine asks for anything, as with orders today, nothing is marked.

`instead` reads what EVOLVE prints in the form that [its protocol](../../evolve/docs/protocol.md) describes, and skips what it doesn't know.

## Does a reply stand still?

An engine can be proved and still leave a reply standing for a very long time, above all with another order. [`guard/play`](guard/play) plays the engine of a log against [a made-up model](../../library/engine/guard_play) and says in words what it saw. That takes less than a minute, without a card:

```bash
framework/first/guard/play framework/first/conversing-log
framework/first/guard/play OUT/min_srpt_cache_order
```

A line that begins with `Fine.` found nothing. Lines that begin with `Stop.`, or with none of these words, tell of a reply that stood still, broke off or was not finished within the game: leave that part out. Of the lines with `Remark.`, look only at what is said of the new log and not of the present one. If prompts were read again and again, or no guess got through any more, leave the part out as well. A new guesser may stay in the last case: the text of the game may not suit it. A line with `Number.` judges nothing. It says how long short questions wait beside long replies, or what the engine did with a store, so compare it with the present log's. For several cards the engine of one card is played, not the sharing out. [`drawing-log`](drawing-log) can't be played.

If it finds nothing, that is a good sign and no more. The game is small.

**Every log at once:** [`guard/all`](guard/all) plays all logs here and in [`selections`](selections), and the backs in [`guard/flagged`](guard/flagged), each of which has a fault. Without a card it takes some minutes. `LOGS="LOG ..."` plays only these. Each is played with 200 draws, since a fault may show in only a few of them; `DRAWS=3` is quicker.

```bash
framework/first/guard/all
```

| What it finds | What it does |
| --- | --- |
| A reply broke off without a failure of its own | ends with an error |
| A reply stood still for a long time | ends with an error |
| A message needed more room than the memory has that the sequences share, or gave a text back against the rule | warns. If a reply is lost or stands still as well, that ends it with an error |
| The fault of a back in `flagged` isn't seen, so the game's silence means nothing | ends with an error |
| Replies weren't finished within the game. That is counted in rounds of the game, so a slow machine can't cause it | ends with an error |
| The play took more than a minute by the clock | warns |
| A log can't be played any more, and could on `origin/main` (`BEFORE=...` names another commit). A new `LOG.unplayable` beside it doesn't change that, and neither does a `back` in place of the `log` | ends with an error |
| A log can't be played and never could, and no `LOG.unplayable` beside it says why, as for [`drawing-log`](drawing-log.unplayable) | warns |
| A log with such a file can be played after all | warns |

With two files, the names of the changed files and of the changed packages, it plays only the logs whose engines rest on something that changed. `try` runs it that way.

**What did my change do?** [`guard/beside`](guard/beside) sets two logs side by side. Both engines hear the same letters and the same answers, and at the first call that isn't equal it says what each one sends:

```bash
framework/first/guard/beside framework/first/conversing-log OUT/my_count
```

"Equal to the end" only means equal in this small game. After the first difference the two are no longer in the same state, so it says nothing about what comes later.

**You wrote a part yourself?** Put it where one of its kind stands, and play it in one line. Here `my_count` takes the place of `fixed_count`:

```bash
ONLY='^my_count$' framework/tools/instead fixed_count OUT && framework/first/guard/play OUT/my_count
```

The log has one value for each number of your part. If others matter, change them in `OUT/my_count` and play it again.

## Go on with one

```bash
SELECTION=OUT/min_srpt_cache_order PROBLEM=conversing framework/first/build
```

This builds the engine and proves its worker. `PROBLEM` has to be the one that the log was made for. `RUN_RESULTS_DIR` is a new empty directory for each engine. [Build and run](README.md#build-and-run) says what else has to be set, and [the first steps](../../START.md) how to serve it. Then `measure` it and the present engine with the same questions. Only that shows whether it is faster for you.

To change a second part, start from the log that you liked:

```bash
SELECTION=OUT/min_srpt_cache_order framework/tools/instead fixed_count NEXT
```
