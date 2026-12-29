# Pieces by time and memory, by averages

`roofline_guarded` lets `adviser` say who goes and `feed` how much of each prompt, and cuts prompts further to keep calls within a time. The oldest question is never cut. After each call its budget moves toward the tokens that fit into `dec_ms`, or into `pf_ms` if the call had more than `pf_cut`; `a_up` and `a_dn` say how slowly. It keeps memory free if the callable reports what is left. Without reports it cuts nothing.

## Its numbers

`roofline_guarded.base_ms` is the time in ms that a call takes whatever its tokens. It is taken off the measured time and off the time wished before the two are compared. So a higher value moves the budget further after each call, up after a quick one and down after a slow one. If it isn't below the time wished, slow calls bring the budget down to `min_chk`.

`roofline_guarded.dec_ms` is the time in ms that a call with at most `pf_cut` tokens may take. After a slower one the budget falls, after a quicker one that used half of it or more it may rise. A higher value reads prompts in larger pieces, and replies pause longer.

`roofline_guarded.pf_ms` is the time in ms that a call with more than `pf_cut` tokens may take, also if replies run in it. Most calls with a piece of a prompt are measured by it, so a higher value reads prompts sooner and lets replies pause longer.

`roofline_guarded.pf_cut` is how many tokens a call may have, those of the replies counted along, and still be measured by `dec_ms`; with more, `pf_ms` holds. There is one budget for both. With `pf_ms` above `dec_ms`, a lower `pf_cut` lets the budget grow more often.

`roofline_guarded.a_up` is how much of the old budget stays, in percent, after a call within its time that used at least half of it. The rest comes from what would have fitted into that time. A higher value follows more slowly; at 100 such calls change nothing.

`roofline_guarded.a_dn` is how much of the old budget stays, in percent, after a call that took too long. The rest comes from what would have fitted. A lower value shortens the next calls at once, but a single slow call then costs much; at 100 slow calls change nothing.

`roofline_guarded.base_res` is how many tokens of memory prompts leave free, beside what `pred_cap` adds. Tokens that the callable reports as held cancel it. Prompts share what is free above that; if nothing is, one piece of at most `min_chk` goes in each call. A higher value slows prompts sooner. Counts only if the callable reports free memory.

`roofline_guarded.pred_cap` adds to `base_res`, for every open question, the tokens that it may still write, but at most `pred_cap` each. A higher value leaves replies more memory to grow into and slows prompts sooner, the more so the more questions are open. Counts only if the callable reports free memory.

`roofline_guarded.hyst` is how many tokens above the reserve have to be free again before prompts go on as usual, once memory was short. Until then one piece of at most `min_chk` goes in each call. A higher value stays careful for longer; 0 goes on as soon as the reserve is free. Counts only if the callable reports free memory.

`roofline_guarded.min_chk` is the least budget, and the least piece of the first prompt that is cut, in tokens. Who has no more than that to compute isn't cut. A higher value reads prompts sooner when time or memory is short, but calls may then take longer than wished.
