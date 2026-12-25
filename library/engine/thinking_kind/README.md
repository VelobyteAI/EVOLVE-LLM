# `thinking_kind`

The entry for thoughts that a client gets to see, in the [list of kinds](../kinds). They come in `reasoning`, in the message and in the stream.

| Name | What it is |
| --- | --- |
| `thinking_shown` | The reader. It changes only what's asked for with thoughts |
| `thought_veils` | What the client sees: thoughts and answer apart, the answer up to the first stop text |
| `thoughts_shown` | The entry. A request that doesn't ask for thoughts is treated as below it |
| `thoughts_reached` | Whatever list a reader meets, it meets the longer one with this reader round it |

**Who asks** is for the caller to say, with a [`reasoning.Wanted`](../reasoning). [`asked_thoughts`](../asked_thoughts) has one for models that always think, [`thinking_switch`](../thinking_switch) one for those that are told to.

**Stop texts are looked for in the answer only.** With a single stop text the reader therefore takes it out of what the engine is asked for, or the engine would stop in the thoughts.

**What it refuses:**

* A request that offers tools. [`tools_thinking`](../tools_thinking) serves those.
* A request that sets off the clash it's given. With `tools_alone.format_clash` that's a schema or `json_object`. Give it [`never_clash`](../never_clash) if the callable holds the schema only once the thoughts have ended. Which of the two fits can't be seen from here.
