# Computed texts up to a length, with two sets of bounds

`cost_banded_write ml mt ag lg ad ld` is `banded_write` with separate bounds for the two moments. From `ml` to `mt` tokens a computed text is saved if `ag` tokens and one part in `ad` are new; a leaving one of any length from `ml` if `lg` tokens and one part in `ld` are. It computes no cost. In `rests_in_order` `mt`, `ag` and `ad` hold only for new prompts; replies are saved only when they leave, by `lg` and `ld`.
