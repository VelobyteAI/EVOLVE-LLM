# tool_marks

Finds Qwen3's eight markers in the model's own token table: `<|im_start|>`, `<|im_end|>`, `<tool_call>`, `</tool_call>`, `<tool_response>`, `</tool_response>`, `<think>` and `</think>`. [`tools_first`](../tools_first) needs their numbers to write a prompt with tools. It looks through the whole table, so it also finds them where the profile says `literal_markers`.

If one is missing, all eight get a number outside the vocabulary. `tools_first` then refuses every request with tools, since its prompt can't be written.

**The markers don't show how a model writes its calls.** Another model can have the same eight and use another form between them. Qwen3-Coder, for example, writes `<function=…>` and `<parameter=…>` between `<tool_call>` and `</tool_call>`, not JSON. Nothing here checks that, and Qwen3-Coder does have all eight, so a worker with tools would take it. Qwen2.5 lacks `<tool_response>` and `<think>`, so requests with tools are refused there. Before serving tools with a model, compare its chat template with Qwen3's.
