# Longer waves when it is crowded

`adaptive_wave_adviser low_waves high_waves token_budget short_cut warm_min` is `cache_wave_adviser` with two wave lengths: `low_waves` calls without long prompts while there are no more questions than sequences, `high_waves` when there are more. With the same number twice it is `cache_wave_adviser`. Raising them spares running replies and delays new prompts, most of all when many wait.
