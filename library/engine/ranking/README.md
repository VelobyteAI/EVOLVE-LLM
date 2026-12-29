# Questions and texts by scores

`ranking places order worth budget share` takes the first in line, then those with the lowest `order` whose tokens still fit `budget`. Each goes on in the sequence that holds just the start of its text; if none does, it takes an empty one, then the one with the lowest `worth`. One sits out while another in the call computes the same first `share` tokens. `places` must be the number of sequences.

## Its places

`ranking.places` is the number of sequences the adviser keeps notes on for `worth`, and must be that of the engine. It bounds nothing: the engine says how many sequences there are. If it is too small, the further ones always show 0 for `idle`, `age` and `uses`, as if just used for the first time; if too large, nothing changes.

`ranking.order` puts the open questions of a call in line, lowest first; they join while they fit `budget` and a sequence is left. The first in the list goes whatever the score. It is asked once a call. `waited` is 0 again once a sequence is named for the question, even if the engine gives none. `given` counts the reply's tokens. A question not shown for a call starts both anew. `cached` may be the whole length.

`ranking.worth` says which sequence a question takes if none holds just the start of its text: empty ones first, then the lowest. It is asked once a call about all. `idle` and `age` count calls. `uses` counts each call that changed the text, so also each step of a reply, and starts again at 1 with a new text, not at 0. `wanted` is the most any shown question shares. An engine that keeps places may take another.

`ranking.budget` bounds the tokens a call computes. The first question goes at any length and counts; others join only if all they lack still fits, so a longer prompt waits until it is first, and beside a first one over the budget nobody goes, not even a reply. Prompts count whole, but `cut_guessing` shows the first one cut. 4294967295 turns it off. Engines that keep places send who has one anyway.

`ranking.share` spares reading a common beginning twice: a question with fewer than `share` tokens stored sits out while one already in the call begins with the same `share` tokens, and starts from them later. Lower also spares short common beginnings; one shorter than `share`, or lacking one token at most, isn't held back. 0 turns it off, and so does a number above all lengths.
