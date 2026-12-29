# Waves that only well stored prompts may skip

`lpm_wave_adviser low_waves high_waves token_budget short_cut warm_min hit_pct` is `adaptive_wave_adviser`, but a long prompt may join between the waves only if `hit_pct` percent of it is stored as well as `warm_min` tokens. It also gives up short texts sooner: one token less counts like one more call unused. It doesn't rank questions by what is stored; they keep their order.
