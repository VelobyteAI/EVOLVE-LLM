# New tokens that count up to double

`quad_write_plan ml mg ath lth` weighs the new tokens of a text: each counts once if nothing is stored, nearly twice if most is. It saves texts from `ml` tokens on if the weight reaches `ath` when computed, `lth` when leaving. At least `mg` tokens must be new, which matters only for thresholds between `mg` and twice `mg`. In `rests_in_order` `ath` holds only for new prompts; replies are saved when they leave.
