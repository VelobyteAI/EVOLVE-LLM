# One measure for own and other texts

`unified_cont_corpus min_order trust_order search_order stretch min_cont self_bias max_docs window` is `tight_cont_corpus` without the gate, and ranks the own text like the others: from `trust_order` tokens on, by what follows, up to `min_cont`. So a near repeat in the own text loses to a place with more after it. `self_bias` settles only near ties; a higher `min_cont` favours places far from the end.
