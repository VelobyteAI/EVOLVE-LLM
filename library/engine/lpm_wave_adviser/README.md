# Waves that only well stored prompts may skip

`lpm_wave_adviser low high bud cut warm hit` is `adaptive_wave_adviser`, but a long prompt may join between the waves only if `hit` percent of it is stored as well as `warm` tokens. It also gives up short texts sooner: one token less counts like one more call unused. It doesn't rank questions by what is stored; they keep their order.
