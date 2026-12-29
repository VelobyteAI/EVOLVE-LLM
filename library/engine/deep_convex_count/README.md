# The squared rule with a jump to the full length

`deep_convex_count al gc pc mn mx cd nd sg mr` is `convex_streak_count` with one more step: a question that has tried 4 tokens and has at least `sg`% right gets `mx` at once. A lower `sg` gives more questions the full length and uses up `gc` for those further down the list. It also allows guesses up to 128 and `gc` up to 4096. As there, one below `mr`% gets none, and its rate can't recover.
