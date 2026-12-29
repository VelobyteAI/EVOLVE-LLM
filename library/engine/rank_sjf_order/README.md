# Rank that grows with waiting, then the shortest

`rank_sjf_order usual age_step out_weight reserved` raises a rank by one for every `age_step` seconds waited, names the highest, and among equals the least work: length plus `out_weight` times the tokens it may still write. A lower `age_step` comes closer to order of arrival. No rank counts as `usual`. The last `reserved` places are only for raised ranks above `usual`, so without ranks for who has waited `age_step`.
