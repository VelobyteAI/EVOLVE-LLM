# Three sizes of call, three rules

`spread_band_ahead sb mb sh hs wb` starts the next call beside up to `sb` entries if one goes on; up to `mb` if `sh`% do or `wb` questions wait (0 turns that off); above that if `hs`% do, however many wait. Higher shares start it less often. With `mb` at most `sb` the middle rule is gone, and `sh` and `wb` do nothing. Unlike `band_ahead` it asks for no least number of entries beside large calls.
