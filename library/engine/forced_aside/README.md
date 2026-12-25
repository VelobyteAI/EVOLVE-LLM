# `forced_aside`

Refuses a forced call beside thinking. A rule that makes the model call a tool holds from the first token, so the model couldn't think.

It has two clashes for [`tools_alone`](../tools_alone):

| Name | Refuses beside thinking | Error 400 on |
| --- | --- | --- |
| `choice_aside` | `tool_choice` with `required` or a named function | `tool_choice` |
| `single_aside` | `parallel_tool_calls: false` with tools | `parallel_tool_calls` |

`tools_alone` asks whether tools are offered. Here the question is whether the request thinks, and `asks_for` turns a [`reasoning.Wanted`](../reasoning) into the form it takes. `refused_aside` is the entry in the [list of kinds](../kinds).

**Put it outside [`tools_forced`](../tools_forced).** An engine that has the latter and the switch for thinking, but not this, would serve such a request with a rule that keeps the model from thinking.
