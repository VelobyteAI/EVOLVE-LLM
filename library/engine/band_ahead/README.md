# Small calls overlap freely, large ones by share

`band_ahead small_batch share min_ahead wait_burst` starts the next call beside one of at most `small_batch` entries if any goes on. Beside a larger one, at least `min_ahead` entries and `share`% of those out must go on, or `wait_burst` questions wait, even if none goes on; 0 turns that off. Raising `share` or `min_ahead` starts it less often. With `small_batch` 0 the second rule holds for every call.
