# Copy after the longest match in any text

`deep_order_corpus` looks for the longest match, up to `search_order` tokens, in all sequences, questions and `max_docs` kept texts. Others must match over `self_bias` tokens longer than the own one; among them more text to copy, up to `min_cont`, wins a tie. From `trust_order` on a match fills the allowance, below it gives `stretch` times its length. `near_bonus` favours recent own places, up to `self_bias`.
