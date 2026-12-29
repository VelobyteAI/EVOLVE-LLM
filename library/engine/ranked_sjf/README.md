# The shortest first, within the highest rank

`ranked_sjf usual out_weight age_step short_cap reserved` is `sjf_order` among the questions of the highest rank: a higher rank always goes before a lower cost, however long the other has waited. A question without a rank counts as `usual`, so without ranks it is `sjf_order`. The last `reserved` places are for costs up to `short_cap` and for ranks above `usual`.
