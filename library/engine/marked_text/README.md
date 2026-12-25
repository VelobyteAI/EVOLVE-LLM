# `marked_text`

Turns a text with a model's markers into tokens. The leftmost marker counts first, and of those that begin at the same place the longest. The text between them is read as usual. `tokens_in` is the function and also its meaning.

Hugging Face's tokenizers do the same for markers without `lstrip`, `rstrip` and `single_word`. With markers that have one of these, the tokens can differ.

**Only for a prompt that its writer means as a whole,** as in [`completions_reader`](../completions_reader). In chat a client's text has to stay text, and [`chat`](../chat) refuses a marker in it.
