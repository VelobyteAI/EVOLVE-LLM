# answering_again

**Assistants with tools, JSON replies and long chats on a large model, with more chats than sequences.** It serves every request that [`answering`](../../README.md#an-engine-that-answers-more-kinds-of-request) serves. A chat that comes back after its sequence went to somebody else is loaded from host memory, and only what is new is read. In `answering` it would be read again from its start.

**Don't take it** if your callable has no store, if your model is small, if all chats fit into the sequences at once, or if most requests come once and never again.

**Without `places` it is slower than `answering` and says nothing about it.** `answering` sends the next call while the last one is still computed, and this engine doesn't.

## What it is made of

The front is the one of `answering`, whatever that is today. This folder names only the [back](back), and it is the one of [`coming_back`](../coming_back). Read there:

* [what your callable needs](../coming_back/README.md#what-your-callable-needs)
* [what it costs](../coming_back/README.md#what-it-costs), and how to reckon the memory
* which texts are saved and which go first

**A long text can come back in many calls.** If no older reply is running, this back reads a prompt in pieces of 256 tokens, and it asks the store for each piece. Every such call copies the text again from its start. So somebody who comes back to a long chat while nobody else is there may wait longer than if the text were read anew. That is reckoned and not measured. Beside older replies the pieces are larger, and a text comes back in few calls. No gain has been shown yet.

**Leave `"draw": 0` in the callable's `config`,** as the configurations for vLLM have it. The keeper doesn't know tokens that the callable draws by itself, and may then take a text for too short to save.

For replies in JSON, vLLM's callable also needs [`"schemas": true`](../../../../callables/vllm/README.md#schemas).

## Send the same tools every time

**The store finds a text only as far as the new prompt begins like the old one, and the tools stand near its beginning.** Only a system message comes before them. So with every turn of a chat, send the same list of tools in the same order.

| What changes from one turn to the next | What is found |
| --- | --- |
| Nothing but new messages | Everything up to the last reply. That reply is always read again: the prompt had ended with an empty think block, which Qwen3's form leaves out of earlier turns. |
| A tool is added, left out, moved or described otherwise | The text up to that tool, so often next to nothing |
| `tool_choice: "none"`, or no `tools` for one turn | The system message at most, since the prompt then has no tools at all |
| An earlier call comes back written otherwise, if only by a blank in its arguments | The text up to that call |
| The schema of a reply in JSON | Everything up to the last reply. A schema isn't part of the prompt. |

What isn't found is computed again. The reply is the same, it only comes later, and nobody is told.

A turn that added fewer than 64 tokens isn't saved by itself. After it, the text of the turn before is found, and those few tokens are read again too.

## What to look at

As with [`coming_back`](../coming_back/README.md#what-to-look-at): the time to the first token of a later turn, the longest pause in the other replies, and the line about the stores at the end. If copies were made and later turns are no faster, look at your clients' tools first.
