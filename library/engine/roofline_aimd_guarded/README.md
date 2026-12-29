# The same, in steps

`roofline_aimd_guarded` lets `adviser` say who goes and `feed` how much of each prompt, and cuts prompts further to keep calls within a time. The oldest question is never cut. It is `roofline_guarded` with another way to learn the budget: `add_step` tokens more after a call within its time, down to `dec_pct` percent after each that took too long, and never above `max_bud`.

## Its numbers

`roofline_aimd_guarded.base_ms` is the time in ms that a call takes whatever its tokens. It is used only once: to work out the first budget from the first call with at least `min_chk` tokens. A higher value starts higher if that call was quick and lower if it was slow. After that it has no effect.

`roofline_aimd_guarded.dec_ms` is the time in ms that a call with at most `pf_cut` tokens may take. After a slower one the budget falls, after a quicker one that used half of it or more it may rise. A higher value reads prompts in larger pieces, and replies pause longer.

`roofline_aimd_guarded.pf_ms` is the time in ms that a call with more than `pf_cut` tokens may take, also if replies run in it. Most calls with a piece of a prompt are measured by it, so a higher value reads prompts sooner and lets replies pause longer.

`roofline_aimd_guarded.pf_cut` is how many tokens a call may have, those of the replies counted along, and still be measured by `dec_ms`; with more, `pf_ms` holds. There is one budget for both. With `pf_ms` above `dec_ms`, a lower `pf_cut` lets the budget grow more often.

`roofline_aimd_guarded.add_step` is by how many tokens the budget grows after a call within its time that used at least half of it; after two such calls in a row, twice as many. A higher value finds a large budget sooner and more often goes too far.

`roofline_aimd_guarded.dec_pct` is what stays of the budget, in percent, after each call that took too long. A lower value makes the next calls shorter, and prompts then need more of them.

`roofline_aimd_guarded.max_bud` is the most tokens that the learned budget may reach. A lower value keeps calls short however quick they are, and once the budget stands there, a longer time changes nothing.

`roofline_aimd_guarded.base_res` is how many tokens of memory prompts leave free, beside what `pred_cap` adds. Tokens that the callable reports as held cancel it. Prompts share what is free above that; if nothing is, one piece of at most `min_chk` goes in each call. A higher value slows prompts sooner. Counts only if the callable reports free memory.

`roofline_aimd_guarded.pred_cap` adds to `base_res`, for every open question, the tokens that it may still write, but at most `pred_cap` each. A higher value leaves replies more memory to grow into and slows prompts sooner, the more so the more questions are open. Counts only if the callable reports free memory.

`roofline_aimd_guarded.hyst` is how many tokens above the reserve have to be free again before prompts go on as usual, once memory was short. Until then one piece of at most `min_chk` goes in each call. A higher value stays careful for longer; 0 goes on as soon as the reserve is free. Counts only if the callable reports free memory.

`roofline_aimd_guarded.min_chk` is the least budget, and the least piece of the first prompt that is cut, in tokens. Who has no more than that to compute isn't cut. A higher value reads prompts sooner when time or memory is short, but calls may then take longer than wished.
