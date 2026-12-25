# `thinking_switch`

Lets a client switch thinking on with `"chat_template_kwargs": {"enable_thinking": true}`, for a model whose template closes the thoughts before the reply begins, as Qwen3's does.

**How:** the model's prompt then leaves out the closed think block. The model writes `<think>` by itself, and [`thinking_tags`](../thinking_tags) finds it.

| Name | What it is |
| --- | --- |
| `switched_on` | Does the request switch it on? Only with this one field in the object, and only if the model can (`can_open`) |
| `switched_and_shown` | The same, and `include_reasoning` isn't `false` |
| `switch_off` | The change for [`asked_anew`](../asked_anew): the request without the switch, for the readers that don't know it |
| `thinking_open` | The reader that opens the prompt, or refuses with a `Reason` |
| `open_asked` | The entry in the [list of kinds](../kinds) |

**Which models can:** those whose template ends with a closed think block, if the tokenizer leaves the tags in the text. If it marks them as special, as Qwen4's does, nobody could see where the thoughts end, and the switch stays refused.

**Reasons to refuse:** `format_reason` for a request with a clash such as a schema, `tools_reason` for one with tools, `either_reason` for both. [`answering`](../../../framework/first/README.md#an-engine-that-answers-more-kinds-of-request) says what a client gets.
