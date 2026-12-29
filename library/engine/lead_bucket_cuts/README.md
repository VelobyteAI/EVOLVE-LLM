# Pieces to a multiple, the first request too

`lead_bucket_cuts sb lc dm dc sc mn mx hc bk mg` is `adaptive_chunk_cuts` with a limit `lc` for the first request, whose piece also comes off the budget `sb`. Raising `lc` reads that prompt in fewer, longer calls. As the feed of the first request it can cut, and only `lc`, `sc`, `mn`, `bk` and `mg` count. As the feed of the rest it can't change the first piece, and `lc` only affects what is left for the others.
