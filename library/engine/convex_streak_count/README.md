# Long guesses only for those who are nearly always right

`convex_streak_count al gc pc mn mx cd nd mr` is `streak_adaptive_count` with the hit rate squared: middling questions stay near `mn`, good ones get near `mx`. Until 4 tokens were tried one gets `cd`; one that may write at most `nd` more gets `mx`. Below `mr`% it gets none, and its rate can't recover. Nobody guesses if the whole list has over `pc` tokens to compute, or `gc` and more. Streaks don't count.
