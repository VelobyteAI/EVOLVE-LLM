# tools_wishes

What the reply side has to know of a request that [`tools_first`](../tools_first) takes:

* `tools_offered`: whether the model saw tools. If not, `<tool_call>` in a reply stays text.
* `with_stops` and `with_reasoning`: the stop texts and `include_reasoning` of such a request. For all others, the answer comes from the part behind.

[`Wishing`](specs/Wishing.antt) defines all three.
