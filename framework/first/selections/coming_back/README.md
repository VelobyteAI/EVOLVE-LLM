# coming_back

**A large model has more conversations than sequences, and people come back to them after a while.** In the default engine a conversation whose sequence went to somebody else is read again from its start. Here its text waits in host memory, and only what is new is read.

**Don't take it** if your model is small, if all conversations fit into the sequences at once, or if most questions come once and never again. Then it costs memory and copies, and nobody gains.

## What it does differently

It is [`never_ahead`](../never_ahead) with a [store](../../../../library/engine/shelved) around its back. Take that page's advice on the size of the model for this engine, too.

* **It saves a text when its sequence is about to be given to another one,** and only then. A text of fewer than 256 tokens isn't saved, nor one that adds fewer than 64 to what is stored.
* **It looks in the store** for every question whose text may go further there than in the sequences. The callable then compares the texts themselves and takes the longest beginning that agrees.
* **When all places are taken,** the text goes that was unused for the longest time.

A load that fails is no error: what is missing is computed. The store decides only how long a reply takes, never what it says. That is proved, as long as the callable gives back the state it was given.

## What your callable needs

A store in its `config`. For [vLLM's](../../../../callables/vllm/README.md#texts-in-host-memory):

```json
"places": 32,
"store_bytes": 20000000000
```

**Leave `"draw": 0` there,** as the configurations for vLLM have it. The keeper doesn't know tokens that the callable draws by itself. It may then take a text for too short and not save it.

**Without `places` the engine runs as `never_ahead` and says nothing about it.** What `share` asks of an engine is on [the page of the callable](../../../../callables/vllm/README.md#shared-memory).

## What it costs

* **Host memory,** pinned from the start. Reckon it as tokens of a text × bytes a token × `places`. The bytes a token are layers × key-value heads × size of a head × 2, for keys and values, × bytes of a number. That is 147,456 for Qwen3-8B in `bfloat16` and 114,688 for Qwen3-0.6B. So 32 texts of 4,000 tokens take about 19 GB with the 8B.
* **A place for every turn.** What a conversation was at its last turn stays beside what it is now, until places run out. So count turns for `places`, not conversations: 20 people who each come back twice within the time you care about need 60.
* **Alone, a long text can come back later than without a store.** If no older reply is running, this engine reads a prompt in pieces of 256 tokens, and it asks the store for each piece. Each time the text is copied again from its start, in a call of its own. So somebody who comes back to a long chat while nobody else is there may wait longer than if the text were read anew. That is reckoned and not measured. Beside older replies the pieces are larger, and a text comes back in few calls. If the worker takes [open numbers](../../README.md#numbers-handed-over-at-the-start), a larger `fixed_chunk.tokens`, such as 2048, makes fewer pieces. In return a long new text can hold up younger replies for longer.
* **A wait for everybody in the call.** A call that takes a text from the store waits for the copy, and so does one that overwrites a sequence that is being saved.

## What to look at

[`measure`](../../../../measure) sends no conversations, so it doesn't show what this engine is for. Send your own: more people than sequences, each with a second and a third question after the others had their turn.

| Look at | Expect |
| --- | --- |
| the time to the first token of a later turn | shorter than in `never_ahead` if its sequence was given away, the same if it wasn't |
| the longest pause in the other replies | longer while texts are copied |
| the line `stores: … copies made, … not made for lack of room`, which vLLM's callable prints at its end | copies made. If many weren't, raise `store_bytes` or lower `places`. If none were made, nobody lost a sequence, and you don't need this engine |

This engine has served a small real model with its store, and the replies were the same as without it. No gain has been shown yet: that takes a large model.

[The guard](../../guard) plays this engine on a made-up callable with a store, too. It says how many texts were saved and how many tokens were computed though the store had them. It says nothing about seconds.

## What it doesn't do

* It keeps whole texts, not blocks. Two conversations with the same beginning are stored twice.
* It keeps nothing on a disk. When the callable ends, the store is gone.
* All clients share one store. From the time to a first token somebody can tell that a text was there before, as with stored prefixes anywhere.
