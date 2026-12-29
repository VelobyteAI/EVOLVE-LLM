# Guesses in proportion to the hit rate, within one budget

`streak_adaptive_count al gc pc mn mx mr` gives `mn` to `mx` guesses by the hit rate, three parts the question's own and one the average, in list order until `gc` less all tokens to compute is used up. If these are over `pc`, or `gc` and more, nobody guesses; whole prompts in the list count. Until 4 tokens were tried the average decides. Below `mr`% one gets none, and its rate can't recover. Streaks don't count.

## Its numbers

`streak_adaptive_count.al` is how much of the old average stays at each call, in percent. The average is the share of right guesses over all questions in the list. It counts a quarter in the length that a question gets, and all of it for one with fewer than 4 tokens tried. A higher value follows a change more slowly; at 100 it stays at 50.
