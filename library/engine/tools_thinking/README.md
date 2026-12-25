# `tools_thinking`

The entry for tools beside thinking in the [list of kinds](../kinds). The reply has its thoughts, its text and its calls, each in a field of its own.

| Name | What it is |
| --- | --- |
| `with_offer`, `without_offer` | Split a [`reasoning.Wanted`](../reasoning) by whether tools are offered. This entry takes the first, [`thinking_kind`](../thinking_kind) the second |
| `tool_thought_veils` | What the client sees. Thoughts that aren't wanted are left out, and the calls stay |
| `thinking_with_tools` | The entry |

**What the entry promises** besides that:

* The reply never ends as finished with an open call, whole or broken off by a stop text.
* `finish_reason` is the same whole and streamed.

**Where thoughts end** is for the reader it's given to say. Use [`until_a_call`](../thinking_calls): without it a call inside the thoughts stays there and the client never gets it.

**It hears nothing itself.** The reader below has to let tools and thinking through together.
