# asking_parts

Four [parts](../field_parts) for fields of a chat request. Each serves some values and refuses every other one with a reason. A field sent twice is refused.

| Part | Field | Served |
| --- | --- | --- |
| `stopping` | `stop` | `null`, `""`, a text, or a list of up to 32 texts. Each text has 1 to 64 bytes after its escapes are read. |
| `showing` | `include_reasoning` | `true`, `false`, and `null`, which means `true` |
| `unthinking` | `chat_template_kwargs` | `null`, an empty object, or `enable_thinking` alone with the value `false` |
| `untooled` | `tools` | only values that ask for nothing, such as `null` and `[]` |

`tools` is the exception to the rule about fields sent twice: `untooled` refuses it only if one of its values asks for something.

`unthinking` fills nothing. It is for a chat template that already switches thinking off.
