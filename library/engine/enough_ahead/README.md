# Start beside a call only if enough go on

`enough_ahead share` starts the next call beside the one that is out if at least `share`% of its entries go on in it; 0 always does, even if none goes on. A higher `share` starts less often and waits for the last call to land, so that more can go together. It doesn't look at who waits, nor at how large the call is; `gather_ahead` adds the first, `band_ahead` both.

What it means that some go on and others wait is said with [`running_ahead`](../running_ahead#one-group-or-two).
