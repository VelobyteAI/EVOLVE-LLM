# Long guesses only for those who are nearly always right

`convex_streak_count al gc pc mn mx cd nd mr` is `streak_adaptive_count` with the hit rate squared: middling questions stay near `mn`, good ones get near `mx`. New ones get `cd`; who may write at most `nd` more by its limit gets `mx`. Below `mr`% a question stops for good. Nobody guesses above `pc` tokens to compute, whole waiting prompts included, in `rests_in_order` only of those with a place. Streaks don't count.
