# Small calls overlap freely, large ones by share

`band_ahead small_batch share min_ahead wait_burst` starts the next call beside one of at most `small_batch` entries if any goes on. Beside a larger one, `min_ahead` and `share`% must go on, or `wait_burst` questions wait; 0 turns that off. In `running_ahead` those without a place count, so a long queue always starts it; in `rests_in_order` they don't. Raising `share` joins split groups but lets replies pause.
