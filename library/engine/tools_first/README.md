# tools_first

Reads chat requests with tools, and leaves all others to the reader behind it. [`tooling`](../../../framework/first/README.md#an-engine-that-serves-tool-calls) uses it.

It takes a request that has at least one of these:

* `tools` with something in it
* `tool_choice` with another value than `auto`, `none` or one that asks for nothing, such as `null`
* a message with the role `tool` or with `tool_calls`
* a message with two or more text parts

[`Taking`](specs/Taking.antt) says this as a plain function. It looks at the field names as written: a name with an escape in it, such as `"r\u006fle"`, isn't recognised, and such a request goes to the reader behind.

[`Hearing`](specs/Hearing.antt) says what becomes of a request that it takes. [`tooled_json`](../tooled_json) reads the messages and tools, [`tooled_qwen`](../tooled_qwen) writes the prompt, and all other fields are read as in [`ordinary`](../ordinary). Each refusal says why. The numbers of the model's markers come from outside (`Marks`). A prompt with a token that the model doesn't have is refused, so wrong marks can't reach the model that way.

The reader behind it has to be `Open`: it only waits while a request is incomplete. [`Keeping`](specs/Keeping.antt) shows that for today's reader, and for any reader that asks it first.
