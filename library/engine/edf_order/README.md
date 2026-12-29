# The least time left first

`edf_order usual target_slack tick_scale out_weight reserved` names the least slack: `target_slack` (half for ranks above `usual`, double below) less `tick_scale` a second waited and 1 for every 64 tokens of work. So long questions count as more urgent; the shorter goes first only at equal slack. Work is length plus `out_weight` times the tokens it may write. The last `reserved` places need no slack or a high rank.
