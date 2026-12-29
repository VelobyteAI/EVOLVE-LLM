# The same, by smoothed times

`ema_quad_mind` lets `adviser` say who goes and `feed` how much of each prompt, and cuts prompts further to keep calls within a time. The oldest question is never cut. It is `quad_hyst_mind` that doesn't compare the last call's time but a running average of them, in which the newest counts `alpha_pct` percent. So it takes a single slow call more calmly and follows a lasting change later.

## Its numbers

`ema_quad_mind.base_ms` is the time in ms that a call takes whatever its tokens. It is used only once for each budget: to work out the first budget from the first call with at least `min_chk` tokens. A higher value starts higher if that call was quick and lower if it was slow. After that it has no effect.

`ema_quad_mind.dec_ms` is the time in ms that a call may take if somebody in it has at most `min_chk` tokens to compute, as every running reply has. A higher value lets prompts take larger pieces beside replies, which then pause longer.

`ema_quad_mind.pf_ms` is the time in ms that a call may take in which nobody has as few as `min_chk` tokens to compute, so with prompts alone. A higher value reads them in fewer, larger pieces, and a question that arrives meanwhile waits longer for its turn.

`ema_quad_mind.pf_cut` sorts the calls without replies: one with at most `pf_cut` tokens is measured by `dec_ms` and teaches the budget for calls with replies, one with more is measured by `pf_ms` and teaches the other. So a high value may leave the second budget unlearned, and until it is learned, calls without replies aren't cut by time.

`ema_quad_mind.quad_div` makes a large budget grow more slowly: `add_step` is divided by 1 more than how often `quad_div` goes into the budget. A lower value slows it from smaller budgets on; above `max_bud` it doesn't slow it. It also holds back the first budget if the first call was quick, the more so the more tokens that call had.

`ema_quad_mind.alpha_pct` is how much the newest call counts, in percent, in the smoothed time that is compared with the target; the two kinds of calls are smoothed apart. A lower value takes less notice of a single slow call and notices a lasting change later. At 100 nothing is smoothed, and the part decides as `quad_hyst_mind`.

`ema_quad_mind.add_step` is by how many tokens the budget grows after a call within its time that used at least half of it; after two such calls in a row, twice as many. `quad_div` lessens it for large budgets, but never below 8. A higher value finds a large budget sooner and more often goes too far.

`ema_quad_mind.dec_pct` is what stays of the budget, in percent, after two calls in a row that took too long, or one that took more than twice its time. A single call that is a little late changes nothing. A lower value makes the next calls shorter, and prompts then need more of them.

`ema_quad_mind.max_bud` is the most tokens that the learned budget may reach. A lower value keeps calls short however quick they are, and once the budget stands there, a longer time changes nothing.

`ema_quad_mind.base_res` is how many tokens of memory prompts leave free, beside what `pred_cap` adds. Tokens that the callable reports as held cancel it. Prompts share what is free above that; if nothing is, one piece of at most `min_chk` goes in each call. A higher value slows prompts sooner. Counts only if the callable reports free memory.

`ema_quad_mind.pred_cap` adds to `base_res`, for every open question, the tokens that it may still write, but at most `pred_cap` each. A higher value leaves replies more memory to grow into and slows prompts sooner, the more so the more questions are open. Counts only if the callable reports free memory.

`ema_quad_mind.hyst` is how many tokens above the reserve have to be free again before prompts go on as usual, once memory was short. Until then one piece of at most `min_chk` goes in each call. A higher value stays careful for longer; 0 goes on as soon as the reserve is free. Counts only if the callable reports free memory.

`ema_quad_mind.min_chk` is the least budget, and the least piece of the first prompt that is cut, in tokens. Who has no more than that to compute isn't cut. It also tells replies from prompts: a call with anybody that small goes by `dec_ms`. A higher value reads prompts sooner when time or memory is short, but calls may then take longer than wished.

`ema_quad_mind.blk_al` rounds each piece of a prompt down to a multiple of this many tokens, unless less than `min_chk` would be left. That can also cut off the end of a prompt, which then takes one more call. 1 rounds nothing. While memory is short, nothing is rounded.
