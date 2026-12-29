# New tokens that count up to double

`quad_write_plan ml mg ath lth` weighs the new tokens of a text: each counts once if nothing is stored, nearly twice if most is. It saves texts from `ml` tokens on if at least `mg` are new and the weight reaches `ath` when computed, `lth` when leaving. A threshold up to `mg` does nothing, as `mg` alone decides then; from twice `mg` on `mg` does nothing. Raising any number saves less.
