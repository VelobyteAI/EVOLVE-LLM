# A store for states that stand only at some points of a text

Some models can't cut their state back to any length: it stands only where it was kept. `turn_states number ground plan worth less gain over` is a [`Watcher`](../watching) that saves such states where a chat's next turn will go on, and looks for them when it comes. Whether a state can be cut anywhere is a property of the model. If it can, take [`told_shelf`](../told_shelf), [`awaited`](../awaited) or [`shelved`](../shelved) instead.

## What it saves

* **The end of a reply**, when its sequence is cut back or given to another text. Its last answers may still be out then. They are filled in when they come.
* **A waiting prompt, up to `less` tokens before its end**, when a piece of it ends exactly there.

The plan decides which of the two are kept. `find` names the saved text that agrees furthest and has at most `over` tokens beyond that.

## Which settings belong together

It needs partners in the thinker of [`running_ahead`](../running_ahead): `ends_at`, which ends a piece of the prompt at the right place, and `whole_loads`, which sends enough of a returning prompt at once. A state is only found if the text sent so far reaches it, so with small pieces and without `whole_loads` most of the prompt is computed before the state is found.

| Setting | Take |
| --- | --- |
| `less` | The same number here and in `ends_at`. Otherwise no piece ends where this package waits for it, and no prompt is kept. |
| `over` | At least all that can be fed past the end of a reply: what the callable draws and the guesses, of all calls that overlap. The callable has to be able to take its state back that far. If it can't, it computes the text anew. |
| `behind` of `whole_loads` | The same number as `over`. A larger one also believes in texts that the prompt leaves long before their end, where no state stands. That computes nothing twice, but makes a long piece for nothing, and other replies wait for it. |
| `prompts` of `whole_loads` | As many as there are places, if the plan keeps prompts. Zero without `ends_at` around it: it would remember ends of pieces where no state is kept. |
| Order | `ends_at` stands around `whole_loads`. |
| Places | One for each chat that may come back, and two if the plan keeps both kinds. A newer text of a chat takes the place of its older one of the same kind only. |

## Alone or in `keeps_prompts`

* **Prompts are to be found again:** take `keeps_prompts`, or `keeps_prompts_sharing` if the texts share one memory. It puts `ends_at` and this package around `running_ahead` and takes `less` once for both, so the two numbers can't differ. `less` is at least 1 there, because `ends_at` with 0 ends no piece early. Its `thinker` comes without `ends_at`. `behind` and `over` still have to be set alike by hand.
* **Only the ends of replies are kept:** take `turn_states` alone. Then `less` doesn't matter, and `ends_at` would only add a piece to each prompt.

## Which plan

| Chat template | Plan |
| --- | --- |
| Keeps earlier replies as they were | [`write_back`](../write_back): the ends of replies |
| Drops something from them, such as the thoughts | [`write_through`](../write_through): the prompts. The end of a reply is never found again then. |
| Sometimes one, sometimes the other, or unknown | [`write_both`](../write_both): both, for about twice the copies and places |

[`write_steps`](../write_steps) leaves out a prompt that grew by less than its step.

## What it doesn't do

* If a client edits an earlier turn, the prompt leaves every saved text before its end, and nothing is found.
* A score is always told that nobody waits for a text, so [`most_wanted`](../most_wanted) can't protect one.
* It saves the end of a reply only when its sequence is taken. A sequence that nobody takes keeps its state on the device alone.
* It knows nothing of what an earlier run left in the store.

[`Examples`](specs/Examples.antt) has two chats that take turns in one sequence, with an answer still out when the first is saved. It is checked with the package.
