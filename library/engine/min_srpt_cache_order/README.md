# Least work first, less for waiting

`min_srpt_cache_order ow hw aw` puts replies first, then new questions with the lowest sum: tokens to compute, plus `ow` times the allowed reply, less `hw` for each percent stored and `aw` for each call waited. All is one sum without a deadline as in `min_deadline_order`, so a small `aw` lets long prompts wait long, and a large one comes close to going by the wait.
