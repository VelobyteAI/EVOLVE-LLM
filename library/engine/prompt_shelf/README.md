# A store that keeps a text up to its prompt

`prompt_shelf ground plan worth less gain` is [`awaited`](../awaited) with two differences: it stores a text only up to the end of its last prompt, less `less` tokens, and it loads a text only if that brings more than `gain` tokens. Use it with [`watching`](../watching).

## For which templates

It is the right choice if the chat template drops something from earlier replies, as Qwen3's drops the empty thinking block. The next turn then parts from the old text where the old reply began. Whatever was stored beyond that point can't be found again, and the next turn is stored beside the old text instead of in its place, so a full store loses other chats.

If the template keeps replies as they were, take `awaited` or [`shelved`](../shelved). There, `prompt_shelf` finds the chat as well, but the last reply is computed again each time.

It gains less when a chat goes back to an earlier line. Say a user asks one question, then asks another in its place, and later continues from the first. The branch was stored up to its own prompt, and the next turn parts from it before that. So it needs a second place, and shares only what came before the branch. A chat that goes on from its newest line gains fully.

## The two numbers

* **`less`**, 16 to begin with. For Qwen3's chats 4 would do, the length of the empty thinking block. A message that is sent again with something added parts from the old text earlier, before the tokens that close a message and open the reply, and its last word may be split differently. 16 covers both. More than needed costs only those tokens, computed again. Facts: 0, 4, 16 and 32.
* **`gain`**, 16 to begin with. Chats that open with the same few words share a little more with a stored text than with the sequence they go to. With 0, a whole load is made for one token. A large number gives up loads that pay: keep it well below the length of a usual message. Facts: 0, 16, 32 and 64.

## Where a prompt ends

A question's letter holds its prompt. It is remembered only while the question waits. When a message feeds its last token, the sequence keeps one number, and the letter is forgotten. So what is remembered is bounded by the waiting questions and the sequences.

While a prompt arrives in pieces, all of it counts. If several questions follow each other in one sequence, the last one counts. If the prompt isn't known, the text counts whole, as in `awaited`.

[`Returning`](specs/Returning.antt) computes small examples of all this, and is checked with the package.

## Selecting it

For [`welcoming`](../../../framework/first/welcoming), around the default engine:

```
(log
  (state (serving.Told dialect (narrowed.narrowed ground)))
  (state (contract.Narrowed ground (narrowed.narrowed ground)))
  (bind engine (joint.together serving.Client serving.Handle packing.Channel (welcome.welcome book (front.front dialect)) (watching.watching (cut_guessing.cut_guessing ground (ranking.ranking (guessing.places ground) shortest_prefill.shortest_prefill least_recent.least_recent 4294967295 64) (fixed_chunk.fixed_chunk 176) (shared_budget.shared_budget 256) (sure_match.sure_match 5 4096) (fixed_count.fixed_count 4 1)) (prompt_shelf.prompt_shelf ground write_back.write_back most_wanted.most_wanted 16 16)))))
```

## What it doesn't do

* It doesn't copy less. A `save` note has no length, so the port copies the whole sequence, with the reply. Only the store's own list ends at the prompt. A plan that saves as soon as a prompt is computed, such as `write_steps`, copies before there is a reply, but then it copies every prompt.
* It isn't for [`stocked`](../stocked), which keeps its own list of the same store and plans its batches with it.
* It knows only the first store of the first port, and nothing of what an earlier run left there.
* A store is shared by all clients. From how soon a reply starts, a client can tell that someone sent the same beginning before.
* It was run in the worker with a stand-in for the model. It hasn't run with a model yet.
