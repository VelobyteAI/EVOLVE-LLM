# First those who are nearly done or guess well

`finishing_two_pass_count al gc pc mn mx nd hp mr pb` is `waterfill_two_pass_count` with a second way to the front: a reply that may write at most `nd` more tokens by its limit gets up to `mx` guesses with the good ones, however bad its guesses were. A reply that ends by itself before its limit gains nothing, and with small limits all are in front. Raising `nd` leaves less of `gc` for the rest.

## Its numbers

`finishing_two_pass_count.al` is how much of the old average stays at each call, in percent. The average is the share of right guesses over all questions in the list. It counts a quarter in the length that a question gets, and all of it for one with fewer than 4 tokens tried. A higher value follows a change more slowly; at 100 it stays at 50.

`finishing_two_pass_count.pc` is how many tokens all questions in the list together may have to compute, whole prompts counted, for anybody to guess. A higher value allows guesses beside more reading, in calls that take long anyway. At `gc` or above it changes nothing.

`finishing_two_pass_count.mn` is how many tokens a question gets whose guesses were hardly ever right, if it may still guess. From there the length grows with the hit rate up to `mx`. A higher value guesses longer where guesses often fail.

`finishing_two_pass_count.hp` is the percentage of right guesses from which a question, once 4 of its tokens were tried, is served before all others. A higher value lets fewer go first; the rest shares what they leave of `gc`.

`finishing_two_pass_count.mr` is the percentage of right guesses below which a question gets none once 4 of its tokens were tried; its rate then can't recover. A higher value gives up on more questions, 0 on none. A reply that `nd` puts in front guesses all the same.

`finishing_two_pass_count.pb` is how many tokens each new or weaker question may take, if an equal share of what is left of `gc` would be less. A higher value gives longer guesses to the first in the list and may leave the last none.
