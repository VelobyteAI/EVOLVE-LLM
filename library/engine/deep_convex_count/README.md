# The squared rule with a jump to the full length

`deep_convex_count al gc pc mn mx cd nd sg mr` is `convex_streak_count` with one more step: a question that has tried 4 tokens and has at least `sg`% right gets `mx` at once. A lower `sg` gives more questions the full length and uses up `gc` for those further down the list. It also allows guesses up to 128 and `gc` up to 4096. As there, one below `mr`% gets none, and its rate can't recover.

## Its numbers

`deep_convex_count.al` is how much of the old average stays at each call, in percent. The average is the share of right guesses over all questions in the list. It counts a quarter in the length that a question gets. A higher value follows a change more slowly; at 100 it stays at 50.

`deep_convex_count.pc` is how many tokens all questions in the list together may have to compute, whole prompts counted, for anybody to guess. A higher value allows guesses beside more reading, in calls that take long anyway. At `gc` or above it changes nothing.

`deep_convex_count.mn` is how many tokens a question gets whose guesses were hardly ever right, if it may still guess. From there the length grows with the square of the hit rate up to `mx`. A higher value guesses longer where guesses often fail.

`deep_convex_count.cd` is how many tokens a question gets until 4 of its guessed tokens were tried. A higher value judges it sooner and wastes more on those that guess badly.

`deep_convex_count.nd` is from how few tokens still to write a reply gets `mx`, also before it was judged. Once 4 tokens were tried, it still needs `mr`% right. A higher value gives more replies the full length near their end.
