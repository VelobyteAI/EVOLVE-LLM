# `by_parts` that hears reported guesses

`hearing_parts adviser first feed gather guesser count reach` is `by_parts`, but its `guesser` is also told the guesses that the callable reports. It takes one that can hear, such as `learned_guesser` or `behind`; with `deaf` it does what `by_parts` does. The rest is the same: an adviser, two rules for pieces, a rule for the second call and a count; with `reach` 0, `first` and `feed` do nothing.
