# The shortest first, with credit for waiting

`sjf_order out_weight age_step short_cap reserved` names the least cost: text length plus `out_weight` times the tokens it may still write, less `age_step` for every second waited. A higher `age_step` comes closer to order of arrival; at 0 long questions wait for all short ones. The last `reserved` places are only for costs up to `short_cap`, so more of them favour short ones and leave places empty.
