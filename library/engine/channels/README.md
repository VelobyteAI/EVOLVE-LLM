# channels

Marks that divide a reply into channels. UTF-8 text never contains a byte from 248 to 255 ([`unmarked`](specs/Lib.antt)), so no text can forge a mark, and a reply with marks is still a list of bytes.

| Mark | Meaning |
| --- | --- |
| 248 | the answer goes on; a reply begins in this channel |
| 249 | reasoning follows |
| 250, index in decimal, 251, name, 251 | a tool call follows; what comes next are its arguments |
| 252 | the head ends; the text begins |
| 254 | first of all: no reply follows, but a finished HTTP answer |
| 255 | the text ends; how it ended follows |

A veil that splits a reply writes these marks. The outermost veil, which writes HTTP, turns them into fields. A veil in between that knows no marks passes them on: they are bytes like any others. One that counts characters or cuts text has to leave them whole, or stand further in, before the veil that writes them.

A play that tells text ends it with 255, also in its last words when the back is lost. So a veil can tell the text from what follows it. That matters for `stops`, which sees the reply as it would end if the back were lost now: look only at what stands before 255. [`conversing`](../conversing#what-a-veil-sees) says what stands before 252 and after 255. A stop text that the reply has only begun is then never completed by the last words.

## The order of the veils

From the inside out, between the play that tells text and the veil that writes HTTP, which is the one in [`conversing`](../conversing#what-a-veil-sees) or [`fields`](../fields):

1. [`limit_thinking`](../limit_thinking) counts the reasoning, so it has to stand before the veil that may hide it.
2. [`reasoning`](../reasoning) hides the reasoning, or lets it through.
3. [`qwen_calls`](../qwen_calls), or a reader for another form, finds tool calls in the answer and marks them.
4. [`sure_stops`](../sure_stops) ends the reply at a stop text and searches only the answer. Outside the reader of tool calls it doesn't find a stop text in a call's arguments. Further in, where nothing is marked yet, it would search everything. [`tools_kind`](../tools_kind) has it further in all the same, as vLLM does: a stop text in the arguments of a call then ends the reply, and [`whole_calls`](../whole_calls) sees to it that the half call doesn't look finished.

[`stop_repeats`](../stop_repeats) can stand anywhere among them. It counts anew after each mark: outside the reader of tool calls it does so at each call, and inside it sees calls as the model wrote them.

## When the back is lost

A veil may hold text back until it knows what the text is. If the back is lost meanwhile (2 after 255), the veils differ in what becomes of it:

- `limit_thinking` holds nothing back, so nothing is added.
- `reasoning` holds nothing back either.
- `qwen_calls` holds back what may be the opening or the closing of a call, and tells it as text of the answer. The client may then read the beginning of a call as text.
- `sure_stops` drops what it held for a stop text, as chat does today. [`stop_texts`](../stop_texts) tells it.
- `stop_repeats` holds nothing back.

Only for a stop text does today's promise say something here: what a client was told before a break has to be a beginning of the reply it would have received. A new veil that holds text back should say what it does with it.
