# Pieces to a multiple, the first request too

`lead_bucket_cuts sb lc dm dc sc mn mx hc bk mg` is `adaptive_chunk_cuts` with a limit `lc` for the first request, whose piece also comes off the budget `sb`. Raising `lc` reads that prompt in fewer, longer calls. As the feed of the first request it can cut, and only `lc`, `sc`, `mn`, `bk` and `mg` count. As the feed of the rest it can't change the first piece, and `lc` only affects what is left for the others.

## Its numbers

`lead_bucket_cuts.dm` is how many tokens of `sb` are set aside for each token that replies compute, that is, questions with at most `sc` unread. A higher value leaves less for prompts beside running replies.

`lead_bucket_cuts.dc` is how many replies have to run for `hc` to limit the pieces. A higher value cuts smaller only beside more replies.

`lead_bucket_cuts.mx` is the most tokens that a prompt other than the first may read in a call. A higher value needs fewer calls for a long prompt and lets one prompt take more of `sb`.

`lead_bucket_cuts.hc` is the most tokens that a prompt other than the first may read in a call once `dc` replies run. A lower value spares running replies. At `mx` or above it does nothing.
