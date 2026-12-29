# The squared rule with a trial of its own length

`ultra_convex_count al gc pc mn mx cd nd sg mt mr` is `deep_convex_count` with the length of the trial as a number: until `mt` tokens of a question were checked it gets `cd`, and only then is it judged. With `mt` at 4 both do the same. It allows larger numbers, `mx` up to 512 and `gc` up to 8192, so a few questions can take the whole budget from those further down the list.

## Its numbers

`ultra_convex_count.al` is how much of the old average stays at each call, in percent. The average is the share of right guesses over all questions in the list. It counts a quarter in the length that a question gets. A higher value follows a change more slowly; at 100 it stays at 50.

`ultra_convex_count.pc` is how many tokens all questions in the list together may have to compute, whole prompts counted, for anybody to guess. A higher value allows guesses beside more reading, in calls that take long anyway. At `gc` or above it changes nothing.

`ultra_convex_count.mn` is how many tokens a question gets whose guesses were hardly ever right, if it may still guess. From there the length grows with the square of the hit rate up to `mx`. A higher value guesses longer where guesses often fail.

`ultra_convex_count.nd` is from how few tokens still to write a reply gets `mx`, also before it was judged. Once `mt` tokens were tried, it still needs `mr`% right. A higher value gives more replies the full length near their end.

`ultra_convex_count.sg` is the percentage of right guesses from which a question gets `mx` at once, after `mt` tokens. A higher value gives fewer the full length.

`ultra_convex_count.mr` is the percentage of right guesses below which a question gets none once `mt` of its tokens were tried; its rate then can't recover. A higher value gives up on more questions, 0 on none.
