# Longer waves when it is crowded

`adaptive_wave_adviser lw hw tb sc wm` is `cache_wave_adviser` with two wave lengths: `lw` calls without long prompts while there are no more questions than sequences, `hw` when there are more. With the same number twice it is `cache_wave_adviser`. Raising them spares running replies and delays new prompts, most of all when many wait.
