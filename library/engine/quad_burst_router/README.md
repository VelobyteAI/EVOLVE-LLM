# Crowded ports cost more and more

`quad_burst_router spf dpr ow rp kw qw fw tr` is `cost_aware_router` with other penalties: not `tw` per waiting question, but `qw` times the square of all open ones, per sequence; and `fw` per failure. Waiting tokens still count. Only from 4 ended replies on, with over `tr` percent failed, does a port come last.

## Its numbers

`quad_burst_router.spf` is up to how many tokens a new prompt goes anywhere. A longer one avoids ports whose running replies have much left to write, as `dpr` says.

`quad_burst_router.dpr` is how strongly a new prompt above `spf` tokens avoids a port, for each token that its running replies have left on average. A higher value keeps long prompts away from long replies more; 0 turns it off.

`quad_burst_router.ow` is how much each token weighs that a port's running replies still have to write, against 1 for each waiting and unread token. A higher value avoids ports whose replies have much left.

`quad_burst_router.rp` is what percentage of all tokens kept at a port counts as stored for the prompt, whatever texts they are. A higher value favours ports that keep much of anything; 0 trusts only the prompt's own beginning.

`quad_burst_router.kw` is how much each token weighs that the open questions of a port hold, against 100 for each waiting token. A higher value avoids ports with long texts; 0 leaves them out.
