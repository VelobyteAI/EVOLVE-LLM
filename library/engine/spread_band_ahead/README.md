# Three sizes of call, three rules

`spread_band_ahead sb mb sh hs wb` starts the next call beside up to `sb` entries if one goes on; up to `mb` if `sh`% do or `wb` questions wait (0 turns that off); above that if `hs`% do, however many wait. In `running_ahead` those without a free place count for `wb` too, so a long queue always starts it; in `rests_in_order` they don't. With `mb` at most `sb` the middle rule is gone, and `sh` and `wb` do nothing.
