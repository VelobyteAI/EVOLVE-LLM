# tools_answered

**Don't build a server from `Always_tools` alone.** It allows half a call that is marked as finished: if a client's own stop text stands inside the arguments of a call, the reply ends there, and `finish_reason` is still `tool_calls`. Such arguments are never valid JSON, because their last brace is missing, but a client that repairs broken JSON would run the call. So a request that offers tools and has stop texts has to be refused before it gets here. Nothing in this package does that.

The same happens if the model itself ends its reply inside the arguments.

[`tools_kind`](../tools_kind) closes both gaps, with [`whole_calls`](../whole_calls). Build on that one.

The promise of an engine that serves tool calls: `Always_tools`. It is `Always_converses` with the reader of [`tools_first`](../tools_first) in front of the one of [`asked_first`](../asked_first), and with these steps on the way back, from the model to the client:

1. [`reasoning`](../reasoning) and [`sure_stops`](../sure_stops), as in [`today_first`](../today_first)
2. [`qwen_calls`](../qwen_calls), if tools were offered
3. [`fields`](../fields), which writes HTTP

So a stop text is looked for in what the model wrote, before calls are recognised. That is where the half call comes from.

`Tells_tools` says the same in words that can be checked against a request:

* **With tools:** if the request is served, its prompt is Qwen3's form of the messages and tools that [`tooled_json`](../tooled_json) reads in it.
* **Any other request** is read as by the reader behind. If the text that reaches step 2 has no marks for reasoning or calls, the finished reply is the same, byte for byte, as without steps 2 and 3 but with the HTTP of [`hosting`](../hosting).

That Qwen3's own template has this form is not proved. It was compared.
