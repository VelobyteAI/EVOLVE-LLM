# `thinking_calls`

Lets thoughts end at a call. `until_a_call` takes a reader that finds thoughts, such as [`thinking_tags`](../thinking_tags), and ends them at `</think>` or at `<tool_call>`, whichever comes first. The call then belongs to the answer, where [`qwen_calls`](../qwen_calls) finds it.

**So a whole call written inside the thoughts becomes a real one,** also if the model only considers it. Thoughts that merely speak of `<tool_call>` end there, with the rest of them in the answer. By reading, vLLM does the same.

A call outside the thoughts, a page and an error are left as they are. `cuts_short` proves that the reader does exactly this to what the one inside it says, whole or in pieces.
