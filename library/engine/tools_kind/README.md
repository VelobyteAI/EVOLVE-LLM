# tools_kind

The entry for requests with tools in the [list of kinds](../kinds). It works in front of any reader, and stands before the entry for JSON, [`json_kind`](../json_kind).

For **requests without tools** it promises that they are read as by the reader behind. If the model's text has no marks for reasoning or calls, the reply is the same too. A mark is a single byte, 249 or 250, and no text of a model has one: [`conversing`](../conversing) promises the text of [`talk`](../talk/specs/Detokenize.antt), where every byte that isn't valid UTF-8 [is replaced](../strings/specs/Decode.antt) by U+FFFD, also if the model draws a token that is such a byte. That step is part of what the model's reply means, so it comes before every veil. This entry doesn't join the two proofs.

**A reply with an open call never ends as finished by itself, whatever ended it.**

For **requests with tools** ([`With_tools`](specs/Asking.antt)):

* **Prompt:** if the request is served, its prompt is Qwen3's form of its messages and tools, as in [`tools_answered`](../tools_answered).
* **Half a call** never ends with `tool_calls`, also when a stop text ends the reply. So tools with stop texts are served. [`whole_calls`](../whole_calls) says what the client gets instead.
* **Streamed or not,** the same text ends with the same `finish_reason`. "The same text" is the one left after stop texts and reasoning are taken out.
* **A schema** or `json_object` together with tools is refused, with the reason of [`tools_alone`](../tools_alone).

**It can't tell whether the model writes its calls as Qwen3 does.** [`tool_marks`](../tool_marks) finds the markers, and they alone don't show it. Whoever starts a worker with this entry has to compare the model's chat template with Qwen3's first.
