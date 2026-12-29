# Computed texts up to a length, with two sets of bounds

`cost_banded_write ml mt ag lg ad ld` is `banded_write` with separate bounds for the two moments. From `ml` to `mt` tokens a computed text is saved if `ag` tokens and one part in `ad` are new; a leaving one of any length from `ml` if `lg` tokens and one part in `ld` are. Raising `ag` or `lg` saves less, raising `mt`, `ad` or `ld` more. It computes no cost.
