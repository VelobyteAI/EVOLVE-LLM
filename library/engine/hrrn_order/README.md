# Waiting weighed against length

`hrrn_order out_weight age_scale short_cap reserved` names the most waiting for its work: `age_scale` times the seconds, divided by length plus `out_weight` times the tokens it may write. Short ones rise faster, long ones rise too. In its first second everybody is equal and the oldest goes. The last `reserved` places are for work up to `short_cap` or after a second's wait. At `age_scale` 0 it goes by arrival.
