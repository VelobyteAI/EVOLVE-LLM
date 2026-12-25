# `asked_thoughts`

Two questions to a chat request, for [`thinking_kind`](../thinking_kind):

* **`thoughts_asked`:** does it say `"include_reasoning": true`, to a model whose template leaves the thoughts open? Missing, `null`, `false` or given twice is a no.
* **`stops_given`:** which stop texts does it name? They're read as [`asking_parts`](../asking_parts) reads them.

A `GET` request and one to `/v1/completions` ask for nothing here. For a model that only thinks when told to, such as Qwen3, [`thinking_switch`](../thinking_switch) has questions of its own.
