# Waves with a token budget

`cache_wave_adviser decode_waves token_budget short_cut warm_min` lets new long prompts begin only in one call after every `decode_waves`, even if no reply runs. Long means over `short_cut` tokens to compute; with `warm_min` stored any call will do. All must fit `token_budget` whole; one above waits to be the oldest. In `running_ahead` and `rests_in_order` the pieces of a prompt that has begun ride in every call.
