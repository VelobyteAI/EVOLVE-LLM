# Least work first, waiting squared

`writers_cache_age_order hw qa ow` is `min_srpt_cache_order` with the wait squared: replies first, then new questions by tokens to compute plus `ow` times the allowed reply, less `hw` per percent stored and `qa` times the square of the calls waited. Short waits hardly count and long ones much, up to 512 calls. With `qa` 0 waiting doesn't count at all.
