# One long prompt beside the replies

`piggyback_decode decode_cut coalesce_share` lets at most one question with more than `decode_cut` uncomputed tokens into a call, whole, and skips the others; at 0 each question goes alone. One with fewer than `coalesce_share` tokens stored also sits out if a question in the call begins with the same `coalesce_share`, and 0 turns that off. Replies go beside the long prompt, but still wait for it to be computed.
