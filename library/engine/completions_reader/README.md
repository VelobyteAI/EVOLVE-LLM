# `completions_reader`

Reads `POST /v1/completions`: the prompt goes to the model as it stands, without the chat template. Any other request line is answered with 404, so put it behind [`by_path`](../by_path).

* **The body is read as chat's is.** The reader takes the prompt out, puts one short message in its place and hands the other fields to [`ordinary`](../ordinary). So a field means the same on both paths.
* **Tokens** come from [`marked_text`](../marked_text): the model's markers in a prompt count as tokens.
* **The start token** stands before the prompt, unless the prompt already begins with it. It's the first token of the template's opening, if no turn begins with that token (`start` in [`Hearing.antt`](specs/Hearing.antt)). It goes by the template and not by the tokenizer's `add_bos_token`. If a client writes the token itself, it stays at one. vLLM 0.34.0 with transformers 5.22.2 does the same there, but otherwise leaves the start token out, also for a model whose settings ask for it, such as the DeepSeek distill. So a reply to a text prompt can differ from vLLM's.
* **`max_tokens`** is at most 16 if it isn't given, as in vLLM.
* **`ignore_eos`** is only read here. [`completions_voice`](../completions_voice) takes the end tokens away.

**When JSON is refused** (`barred`):

| Request | Answer |
| --- | --- |
| `json_object` or a schema, and the model has a thinking tag in its table | Error 400 that points to chat |
| `json_object` or a schema, with `ignore_eos` | Error 400 |

The callable for vLLM applies a schema only once the thoughts have ended, and in a completion that may never happen. The reader can't see from where a callable holds a schema, so it goes by the table. That's more careful than needed for a model like Qwen3, whose callable may hold the schema from the first token. It also misses one case: `thinking_ends` set for a model without such tags. Don't set it there.
