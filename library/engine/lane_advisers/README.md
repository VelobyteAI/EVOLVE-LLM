# How many sequences each of two calls has

`first_seats` is the number of sequences that the first call of `two_calls` works with: half of the callable's, rounded up. It decides nothing itself. Give it to the first adviser of `two_calls`, if that one asks how many sequences there are.

`second_seats` is the number of sequences that the second call of `two_calls` works with: what `first_seats` leaves, so one fewer if their number is odd. With a single sequence it is 0. Give it to the second adviser of `two_calls`, if that one asks how many sequences there are.
