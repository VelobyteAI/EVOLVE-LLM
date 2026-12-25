# whole_calls

**A reply with an open call never ends as finished by itself, whatever ended it.**

Makes sure that a tool call which isn't complete never looks finished to the client. It stands between [`qwen_calls`](../qwen_calls), which finds the calls in the model's text, and [`fields`](../fields), which writes HTTP.

If a call is still open when the reply ends, `finish_reason` is `length`, never `tool_calls`. This holds for any call in the reply, not only the last, and whether the model or a stop text ended it.

* **Not streamed:** the open call is given as content, as the text the model wrote, up to spaces. Calls that were closed stay in the list.
* **Streamed:** the pieces already sent can't be taken back. Only `finish_reason` changes.

**`length` therefore also means "broken off inside a call" here**, though no tokens ran out.

## What counts as closed

A call is closed when its arguments are: every quote and bracket opened in them has been closed again. They always open one, since `qwen_calls` takes only an object for arguments; a bare word is text and no call. The mark `</tool_call>` isn't needed for that, and it isn't enough:

* **Arguments closed, mark missing:** the call goes out as finished.
* **Mark there, but the arguments never close,** for example because a quote is missing: `qwen_calls` takes the mark as part of the arguments, so the call is still open at the end and `finish_reason` is `length`.
* **Broken JSON whose quotes and brackets come out even,** such as `{"x" 1}`: the call goes out as the model wrote it. That is the model's own fault, and the client sees it. If only the last brace is missing, the brace that closes the whole call is taken for it.

## What vLLM 0.34.0 does

This was read in its source and not run. The parser is `hermes_tool_parser.py`, which vLLM names `hermes` and `qwen3_json`, and `resolve_finish_reason` is in `tool_calls_utils.py`, lines 41 to 59.

| Open call, the model or a stop text ended the reply | vLLM | Here |
|---|---|---|
| not streamed | The whole text is content, `stop`. Closed calls before it aren't listed either (lines 116 to 120 of the parser). | The open call is content, closed ones are listed, `length`. |
| streamed | The pieces of the call, then `tool_calls` (from line 204). | The pieces of the call, then `length`. |

If the tokens ran out, both say `length`. So vLLM's stream hands out half a call as finished, and this one doesn't.

## Proved

* [`never_half`](specs/Whole.antt): a reply with an open call never ends as finished.
* `unchanged` and `without_calls`: a reply whose calls are all closed, or that has none, passes byte for byte.
* [`ends_alike`](../tools_kind/specs/Ending.antt), in `tools_kind`: the same text gives the same `finish_reason`, streamed or not.
