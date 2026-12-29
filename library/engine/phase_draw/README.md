# Draws by what a question looks like

`phase_draw prefill_cut miss_draw` is like `batched` with draws set for each question. One with more than `prefill_cut` tokens to read draws one. Otherwise, if its last two tokens stood together earlier in its text, it draws all it may, and if not, `miss_draw` beyond the first. Raising either gives longer calls and more tokens in each. It makes no guesses, and prompts go whole. It takes no other parts.
