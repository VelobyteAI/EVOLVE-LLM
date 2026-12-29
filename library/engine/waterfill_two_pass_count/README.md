# Good guessers first, the rest shared evenly

`waterfill_two_pass_count al gc pc mn mx hp mr pb` is `two_pass_count` with a softer limit for new and weaker questions: each may take an equal share of what the good ones leave of `gc`, or `pb` if that is more. So less of the budget is left over when few guess well. What one doesn't take isn't shared out again, and if the shares are smaller than `pb`, the last in the list may get none.

## Its numbers

`waterfill_two_pass_count.al` is how much of the old average stays at each call, in percent. The average is the share of right guesses over all questions in the list. It counts a quarter in the length that a question gets, and all of it for one with fewer than 4 tokens tried. A higher value follows a change more slowly; at 100 it stays at 50.

`waterfill_two_pass_count.pc` is how many tokens all questions in the list together may have to compute, whole prompts counted, for anybody to guess. A higher value allows guesses beside more reading, in calls that take long anyway. At `gc` or above it changes nothing.

`waterfill_two_pass_count.mn` is how many tokens a question gets whose guesses were hardly ever right, if it may still guess. From there the length grows with the hit rate up to `mx`. A higher value guesses longer where guesses often fail.

`waterfill_two_pass_count.mx` is how many tokens a question gets whose guesses were all right. From `mn` the length grows up to it with the hit rate. A higher value gives good guessers more and uses up `gc` sooner.

`waterfill_two_pass_count.hp` is the percentage of right guesses from which a question, once 4 of its tokens were tried, is served before all others. A higher value lets fewer go first; the rest shares what they leave of `gc`.

`waterfill_two_pass_count.mr` is the percentage of right guesses below which a question gets none once 4 of its tokens were tried; its rate then can't recover. A higher value gives up on more questions, 0 on none.
