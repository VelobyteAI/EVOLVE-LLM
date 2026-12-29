# Good guessers are served first

`two_pass_count al gc pc mn mx hp mr pb` works out guesses as `streak_adaptive_count` does, but sets aside what questions from `hp`% right want before anybody else gets some of `gc`. New and weaker ones get at most `pb` each from the rest, even if much is left over; below `mr`% they get none, and their rate can't recover. A higher `hp` makes fewer go first, and a higher `pb` gives new ones a longer start.

## Its numbers

`two_pass_count.al` is how much of the old average stays at each call, in percent. The average is the share of right guesses over all questions in the list. It counts a quarter in the length that a question gets, and all of it for one with fewer than 4 tokens tried. A higher value follows a change more slowly; at 100 it stays at 50.

`two_pass_count.pc` is how many tokens all questions in the list together may have to compute, whole prompts counted, for anybody to guess. A higher value allows guesses beside more reading, in calls that take long anyway. At `gc` or above it changes nothing.

`two_pass_count.mn` is how many tokens a question gets whose guesses were hardly ever right, if it may still guess. From there the length grows with the hit rate up to `mx`. A higher value guesses longer where guesses often fail.

`two_pass_count.mx` is how many tokens a question gets whose guesses were all right. From `mn` the length grows up to it with the hit rate. A higher value gives good guessers more and uses up `gc` sooner.
