# Stored share, sparing long replies

`slo_ratio_router hm qd spf dpr ow rp kw tw` is `lpm_ratio_router` with one more cost: new prompts above `spf` tokens avoid ports whose running replies have much left to write, more so with a higher `dpr`. At 0 both are the same. It knows no time limits. One failure ever puts a port last.

## Its numbers

`slo_ratio_router.hm` is what percentage of a prompt has to be stored at a port for the stored part to count; below that the whole prompt counts as unread. A higher value scatters prompts that share only a short beginning.

`slo_ratio_router.qd` is by what the extra cost of long prompts is divided: the unread tokens times the sum of them and twice the stored ones. A higher value makes long prompts less dear, so the load of the ports decides more.

`slo_ratio_router.ow` is how much each token weighs that a port's running replies still have to write, against 1 for each waiting token and 16 or more for each unread one. A higher value avoids ports whose replies have much left.

`slo_ratio_router.rp` is what percentage of all tokens kept at a port counts as stored for the prompt, whatever texts they are. A higher value favours ports that keep much of anything; 0 trusts only the prompt's own beginning.

`slo_ratio_router.kw` is how much each token weighs that the open questions of a port hold, against 100 for each waiting token. A higher value avoids ports with long texts; 0 leaves them out.

`slo_ratio_router.tw` is how much each waiting question weighs while all sequences of a port are taken. A higher value avoids queues more. A port with twice as many questions as sequences comes behind the others whatever `tw` is.
