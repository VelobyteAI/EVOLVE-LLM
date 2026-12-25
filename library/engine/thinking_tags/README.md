# `thinking_tags`

Finds a model's thoughts by their tags in the text, `<think>` and `</think>`, and marks where they begin and where the answer begins. It's a reader for [`bytewise`](../bytewise), so it gives the same whether the reply comes whole or in pieces.

* **Where thoughts begin:** at the start, if the model's template leaves them open, as the DeepSeek distill's does. Otherwise only at an opening tag that stands first in the reply. One further on is plain text.
* **Where they end:** at the first closing tag. Everything after it is the answer, further tags included.
* **A tag that hasn't come whole** is held back until it's clear what it is. If the reply ends there, the piece is given out as it stands.

It reads text and not tokens. So it doesn't matter whether the tag was one token or came in letters. If the tokenizer marks the tags as special, they're missing from the text and nothing is found. [`thinking_switch`](../thinking_switch) refuses to switch thinking on for such a model.

[`thinking_calls`](../thinking_calls) lets the thoughts end at a call too.
