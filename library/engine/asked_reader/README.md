# asked_reader

The second reader of chat requests that [`today_first`](../today_first) asks for. It serves the five kinds of request named there, and gives a clearer error where the value of `tools`, `stop`, `include_reasoning` or `chat_template_kwargs` isn't served.

The four fields are read by [`asking_parts`](../asking_parts). Everything else in the request goes through the functions of today's reader, so it can't be read in two ways.

[`only_five`](specs/Keeping.antt) proves `Only_five` for it, and `second_within` that what it accepts fits the engine's limits.

| It finds | It says |
| --- | --- |
| a fault in one of the four fields | the error with the reason |
| one of the five kinds, and today's reader accepts the rest | the request, with its stop texts and its wish about reasoning |
| anything else | nothing, so today's error stays |

If today's reader accepts a request, that stands, even with a value that `asking_parts` would refuse. Then only this reader's word on reasoning counts.

A prompt is made only in the second case. `asked_open` offers this as a `Second`. There, `answers` makes the prompt again, while `blames`, `stops` and `reasoning` only look at the four fields.

For an engine, take [`asked_first`](../asked_first), which joins it with today's reader.
