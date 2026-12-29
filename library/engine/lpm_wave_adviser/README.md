# Waves that only well stored prompts may skip

`lpm_wave_adviser low high bud cut warm hit` is `adaptive_wave_adviser`, but a long prompt may join between the waves only if `hit` percent of it is stored as well as `warm` tokens. It also gives up short texts sooner: one token less counts like one more call unused. It doesn't rank questions by what is stored; they keep their order.

## Its numbers

`lpm_wave_adviser.low` is how many calls without long prompts lie between two that take them, while there are no more questions than sequences. A higher value spares running replies and delays prompts.

`lpm_wave_adviser.high` is how many calls without long prompts lie between two that take them, once there are more questions than sequences. A higher value spares running replies and delays prompts, just when many wait.

`lpm_wave_adviser.bud` is how many tokens to compute a call may hold, all that goes before it counted, when a long prompt joins; it joins whole or not at all. Replies and short prompts aren't stopped by it. A higher value lets more long prompts into a call and makes it longer.

`lpm_wave_adviser.cut` is up to how many tokens to compute a question isn't a long prompt. One above it goes only with the others of its kind and draws a single token. A higher value treats more prompts like replies, which may always go.
