# Least work first, waiting squared

`writers_cache_age_order hit age out` is `min_srpt_cache_order` with the wait squared: replies first, then new questions by tokens to compute plus `out` times the allowed reply, less `hit` per percent stored and `age` times the square of the calls waited. Short waits hardly count and long ones much, up to 512 calls. With `age` 0 a long prompt may wait until it is the oldest, with one call at a time perhaps for ever.
