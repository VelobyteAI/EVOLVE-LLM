# today_first

A chat that answers a few more requests than today's, and leaves every other one exactly as it is.

Today's reader is asked first. Only what it refuses goes to a second reader, which is an argument here. If that one refuses as well, the client gets today's error, byte for byte, or a clearer one about a single field.

## The promise

[`Always_answers`](specs/Promise.antt) has two halves: the engine converses with this reader and these veils, and the second reader keeps `Only_five`. So the limits are part of the promise. [`Serving`](specs/Serving.antt) spells them out.

**What may be answered beyond today.** Today's reader alone gives the prompt, the budget and the settings: without `stop`, `include_reasoning` and `chat_template_kwargs`, it has to accept the request. So nothing else can come in with a new answer. Those three fields may bring one of five kinds:

1. a list of 2 to 32 stop texts, each of 1 to 64 bytes
2. one stop text of more than 66 bytes as written and at most 64 as read
3. an empty list of stop texts with white space in it
4. `include_reasoning: true`
5. `chat_template_kwargs` with `{"enable_thinking": false}`, or an empty object with white space in it

Tools, `enable_thinking: true` and any further field are not among them.

`include_reasoning: true` doesn't show any reasoning. `Showing` gives it the same wish as a request without the field, so the client gets the same reply.

**Which error may be new.** Only one that names `tools`, `stop`, `include_reasoning` or `chat_template_kwargs`, if the value of that field isn't served.

* If something else is wrong with the request, too, the client may hear about that field only.
* If the values of all four are fine and something else is wrong, the error is today's. It can name `stop` although the list of stop texts is served, because today's reader names the first field it doesn't know.

If there is no room, those who are answered beyond today count like everybody else.

## What stays as it is

[`accepted_as_approved`](specs/Approving.antt): an engine that keeps `Always_answers` also keeps a promise whose rule is the approved one, `gives` in [`Direct`](../conversing/specs/Direct.antt), for every request but those answered beyond today or refused with a new error. A request that today's reader accepts keeps its own stop text, and the play cuts there as it does today.

[`Witness`](specs/Witness.antt) shows that the promise can be kept: with a second reader that answers only `include_reasoning: true`, and any back that keeps `Always_backs_within`.

## The veils

`as_asked` stacks them: HTTP outermost, then the stop texts, then the reasoning. They would clear in any order, so that proof doesn't protect against a wrong one. Further in, HTTP would have the others search a finished answer. `owed_as_today` is proved for this order only.

[`Tells_reasoning`](specs/Telling.antt) asks the second reader to say what the client wished about reasoning, even about a request that only today's reader accepts. It covers `false` and a missing field, and says nothing about `null`, about other values that today's reader ignores, such as `0`, or about the field sent twice.

**If stop texts overlap,** the reply ends at the one that is complete first, and of two that end together at the one listed first, as in vLLM. With " doing L" and "in", the reply " doing Log" ends as " do". [`complete_first`](../complete_first) takes out of the list what can never win.

## The programs

The reader is [`in_turn`](../in_turn), with today's reader first. Everything about the second reader comes from one program of [`Second`](src/lib.rt):

| Program | Gives |
| --- | --- |
| `reader_of_open` | what the second reader makes of a request, for `in_turn` |
| `judge_of_open` | whether its error replaces today's, for `in_turn` |
| `stops_asked_open` in [`asked_wishes`](../asked_wishes) | the stop texts, for `complete_first_open` and then `sure_stops.stopping_surely_open` |
| `reasoning_asked_open` in `asked_wishes` | whether reasoning may be shown, for `reasoning.sorting_open` |

The two in `asked_wishes` require `Only_five`. They search a request for the field first. Only if it is there does today's reader read the request again, once for each of the two.

## A gate before this chat

A gate of [`gates`](../gates) refuses with a page of its own, so it asks the veils to leave the server's error pages alone: `Leaves_answers`, for `failure n`. [`as_asked_leaves_answers`](../whole_pages/specs/Pages.antt) proves that for the veils here.

It holds for these pages only. If reasoning is hidden, a page that contains the byte 249 would lose that byte and what follows it. No error of the server contains one.
