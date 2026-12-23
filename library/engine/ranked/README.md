# A back that ranks its questions

`ranked` always takes the oldest question into a call. It fills the other places by a score of the questions, and gives up stored texts by a score of the sequences.

## What a running question looks like to a score

A running question has one token that is not computed yet. So `shortest_prefill` ranks it ahead of any new question, however short. As long as the running questions fill every place, a new one waits until one of them ends. `take_turns` ranks by how many calls a question has waited, so a new one comes in soon, and a running one gives up its sequence for it and is computed again.

## One rough run

One run of each engine with a model on a CPU, with 4 sequences and other work on the machine. Compare only within the table.

| Back | A 3-token question behind four long ones waited |
| --- | --- |
| `ranked` with `take_turns`, `most_wanted`, 512, 64 | 8.1 s |
| `batched` | 36.8 s |
| `ranked` with `shortest_prefill`, `least_recent`, 512, 64 | 45.7 s |

Giving up sequences costs work. With 12 questions at once and two draws in a call, `take_turns` had 4,420 tokens computed where `batched` had 345, and took 48 s, not 32 s.

The replies of all three were the same, text and token counts, on every request tried, also when running questions lost their sequences.
