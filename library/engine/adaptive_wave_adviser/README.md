# Longer waves when it is crowded

`adaptive_wave_adviser lw hw tb sc wm` is `cache_wave_adviser` with two wave lengths: `lw` calls without long prompts while there are no more questions than sequences, `hw` when there are more. With the same number twice it is `cache_wave_adviser`. Raising them spares running replies and delays new prompts, most of all when many wait.

## Its numbers

`adaptive_wave_adviser.tb` is how many tokens to compute a call may hold, all that goes before it counted, when a long prompt joins; it joins whole or not at all. Replies and short prompts aren't stopped by it. A higher value lets more long prompts into a call and makes it longer.

`adaptive_wave_adviser.sc` is up to how many tokens to compute a question isn't a long prompt. One above it goes only with the others of its kind and draws a single token. A higher value treats more prompts like replies, which may always go.

`adaptive_wave_adviser.wm` is how many stored tokens let a long prompt go in any call. By it also a question with less stored sits out beside one that begins alike for that long, and a sequence is given up sooner if another begins like it. A higher value lets fewer prompts go early.
