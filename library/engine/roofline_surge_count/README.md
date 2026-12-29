# Good guessers first, the others within a smaller limit

`roofline_surge_count al gc rc pc mn md mx cd mf sg mt` allows `mx` once `mt` tokens were tried and `sg`% were right, while `gc` less all tokens to compute lasts. Others get `mn` to `md` by the squared hit rate, new ones `cd`, within an equal share of what those tokens leave of `rc`, or `mf` if more. With over `pc` to compute in the list, whole prompts too, nobody guesses. No rate is too low to guess.

## Its numbers

`roofline_surge_count.al` is how much of the old average stays at each call, in percent. The average is the share of right guesses over all questions in the list. It counts a quarter in the length between `mn` and `md`, and nothing for the others. A higher value follows a change more slowly; at 100 it stays at 50.
