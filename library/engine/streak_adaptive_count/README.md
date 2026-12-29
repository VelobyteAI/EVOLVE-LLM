# Guesses in proportion to the hit rate, within one budget

`streak_adaptive_count al gc pc mn mx mr` gives `mn` to `mx` guesses by the hit rate, three parts the question's own and one the average, until `gc` less the tokens to compute is used up. All questions count, waiting ones too: above `pc`, or from `gc` on, nobody guesses, so a queue of long prompts stops guessing. Below `mr`% a question stops for good. New questions go by the average, and streaks don't count.
