# Start beside a call only if enough go on

`enough_ahead share` starts the next call beside the one that is out if at least `share`% of its entries go on in it; 0 always does, even if none goes on. A higher `share` starts less often and waits for the last call to land, so that more can go together. It doesn't look at who waits, nor at how large the call is; `gather_ahead` adds the first, `band_ahead` both.

It says yes if at least `share` percent of the entries that are out would go on in the next call.

* **`0`:** always yes.
* **`90`:** yes only if nearly all go on. The questions that wait for their last answer then join the others in one call. Take this one if most questions guess and the sum of all tokens counts. Questions that don't guess get fewer tokens meanwhile.
* **`50`:** in between.

The two values above `0` were worked out from a simple model of how long calls take. They haven't been measured yet.
