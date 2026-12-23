# fields

A veil that writes HTTP, like the one in [`conversing`](../conversing#what-a-veil-sees), and shows reasoning and tool calls as fields. It reads the marks of [`channels`](../channels).

A reply without the marks 249 and 250 comes out byte for byte as from the other veil, in a stream and whole: [`plain_as_today`](specs/Today.antt).

[`Writing`](specs/Writing.antt) says what is written, and the [examples](specs/Examples.antt) show whole answers byte for byte. Most of them were also read with OpenAI's Python client, version 3.68.0, in streams and whole; a stream that breaks off raises its `APIError`.

## Reasoning

It is in the field `reasoning`, in `message` and in `delta`. OpenAI's schema has no field for it. vLLM once wrote `reasoning_content`; version 0.34.0 writes only `reasoning`, and takes the old name only in requests. So a client made for vLLM finds it here under the same name.

## Tool calls

In a stream, the first delta of a call has everything but the arguments:

`{"tool_calls":[{"index":0,"id":"call_1766480000_7_0","type":"function","function":{"name":"f","arguments":""}}]}`

Each later one has a piece of the arguments:

`{"tool_calls":[{"index":0,"function":{"arguments":"{"}}]}`

* **Arguments** are a JSON string. Its pieces, joined, are what the reader of tool calls told, less what can't be part of a character. Whether that is valid JSON is up to the model and the reader.
* **The ID** is `call_`, the time of the reply in seconds, the number of the reply and the number of the call. It is unique as long as the server runs. After a restart the numbers begin again, and several servers don't know of each other's, so then only the time tells two IDs apart.
* **The index** is counted here, from 0. The number after mark 250 isn't used.

## The rest of the answer

* `content` is null if there is no answer text but reasoning or a call. Text before and after calls is joined in a whole answer. White space after the last call counts as text.
* `finish_reason` is `tool_calls` if there is a call and the reply ended by itself. If it ran out of tokens it is `length`, so that no client runs a call whose arguments are cut off. If a request forces one named tool, vLLM says `stop`; this veil doesn't see the request.
* If the ports fail, a stream ends with an error after what was told, and a whole answer is status 500.
* A finished HTTP answer, which begins with mark 254, passes untouched.
