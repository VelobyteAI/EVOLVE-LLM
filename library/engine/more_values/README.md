# More values for the search

EVOLVE can only put a number into a part if a package has a statement about that number. Most parts had two or three. This package has more of them, for the numbers in the engine that serves by default, and nothing else: no program and no new meaning.

## What a part may be given

The condition on a number stands with the part that has it. Here are only values that meet it.

| Number | Its condition |
| --- | --- |
| The share of [`enough_ahead`](../enough_ahead) | `Share` in [its statements](../enough_ahead/specs/Lib.antt) |
| The total and the least of [`evenly_cut`](../evenly_cut) | `Total` and `Least` in [its statements](../evenly_cut/specs/Lib.antt) |
| The gain, the trial and the often of [`second_chance`](../second_chance) and [`worthwhile`](../worthwhile) | `Gain`, `Trial` and `Often` in [`Sifting`](../worthwhile/specs/Sifting.antt) |
| The tries of `second_chance` | `Tries` in [`Trying`](../second_chance/specs/Trying.antt) |
| The four numbers of [`self_suffix`](../self_suffix) | `MinOrder`, `MaxOrder`, `Stretch` and `Window` in [its statements](../self_suffix/specs/Lib.antt) |
| The guesses of [`fixed_count`](../fixed_count) | `Guesses` and `Fresh` in [its statements](../fixed_count/specs/Lib.antt), and a line for each pair |
| The tokens of [`fixed_chunk`](../fixed_chunk) and [`shared_budget`](../shared_budget) | None |

## Listed values, and any value

* **A listed value**, such as `chunk_384`, is one that a search finds by itself: `parts` shows it at its place.
* **`any_chunk`, `any_budget` and `any_total`** hold for every number that meets the condition. With them you can write any such number into a log, but a search doesn't get a value to try from them.

So write a line for any value if you choose the numbers yourself, and a listed one for each value that EVOLVE's search should try. The form for a condition is that of `any_total`: `(le total 65535)`, which EVOLVE works out for the number you write.

## Where these lines belong

With the parts that own the numbers. They stand here because a package of their own can be added without a change to the parts. When one of the parts is changed anyway, move its lines there.
