# Least work first, less for waiting

`min_srpt_cache_order out hit age` puts replies first, then new questions with the lowest sum: tokens to compute, plus `out` times the allowed reply, less `hit` for each percent stored and `age` for each call waited. All is one sum without a deadline as in `min_deadline_order`, so a small `age` lets long prompts wait long, and a large one comes close to going by the wait.
