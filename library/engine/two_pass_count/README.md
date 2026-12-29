# Good guessers are served first

`two_pass_count al gc pc mn mx hp mr pb` works out guesses as `streak_adaptive_count` does, but sets aside what questions from `hp`% right want before anybody else gets some of `gc`. New and weaker ones get at most `pb` each from the rest, even if much is left over; below `mr`% they get none, and their rate can't recover. A higher `hp` makes fewer go first, and a higher `pb` gives new ones a longer start.
