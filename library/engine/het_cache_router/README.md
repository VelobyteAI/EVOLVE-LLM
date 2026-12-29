# Stored text against how full a port is

`het_cache_router store_cost util_weight fail_weight overload_weight` weighs unread prompt tokens against the percentage of sequences in use (`util_weight`), the share of failed replies and, once all sequences are taken, each further question (`overload_weight`). Below 4, `store_cost` favours ports that keep many tokens of any text. It knows ports apart only by their number of sequences, not by their speed.
