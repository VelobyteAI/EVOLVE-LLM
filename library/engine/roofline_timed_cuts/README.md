# Pieces by time, less a fixed part

`roofline_timed_first tg bs st al` is `timed_first` that takes `bs` ms of each call as fixed and only the rest as growing with the tokens. Keep `bs` below `tg`: the closer, the more a fast or slow call moves the estimate. Pieces are rounded down to a multiple of `al`, but smaller ones stay as they are. `st` is the first. Only `hearing_cuts` reports times; in `running_ahead` and `rests_in_order` it stays at `st`.

`roofline_timed_rest tg bs st al` is `timed_rest` that takes `bs` ms of each call as fixed, as `roofline_timed_first` does. It rounds the shared budget, not each piece, down to a multiple of `al`; a budget below `al` stays as it is, and anything left counts as at least 16 tokens. Only `hearing_cuts` reports times; in `running_ahead` it stays at twice `st`. With `bs` 0 and `al` 1 it is nearly `timed_rest`.
