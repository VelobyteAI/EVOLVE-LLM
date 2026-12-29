# Save what leaves, if it is worth it

`min_write_back min_len min_gain` is `write_back` with two bounds: a text that leaves its sequence is saved only if it has at least `min_len` tokens and the store lacks at least `min_gain` of them. Raising either saves less and spares places in the store, but the texts left out must be computed again. With 1 and 1 it is `write_back`.
