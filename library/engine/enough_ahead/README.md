# Start beside a call only if enough go on

`enough_ahead share` starts the next call beside the one that is out if at least `share`% of its entries go on in it; 0 always does. A higher `share` waits more often until the last call lands, so split groups join again and calls get fuller, but replies that could go on pause. Entries with a guess don't go on. It doesn't look at who waits. It is a `gather` for `running_ahead` and `rests_in_order`.

It says yes if at least `share` percent of the entries that are out would go on in the next call.

* **`0`:** always yes.
* **`90`:** yes only if nearly all go on. The questions that wait for their last answer then join the others in one call. Take this one if most questions guess and the sum of all tokens counts. Questions that don't guess get fewer tokens meanwhile.
* **`50`:** in between.

The two values above `0` were worked out from a simple model of how long calls take. They haven't been measured yet.
