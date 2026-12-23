# Start beside a call only if enough go on

`enough_ahead` says whether the next call starts while the last one is still being computed. It is a rule for the argument `gather` of [`running_ahead`](../running_ahead).

It says yes if at least `share` percent of the entries that are out would go on in the next call.

* **`0`:** always yes.
* **`90`:** yes only if nearly all go on. The questions that wait for their last answer then join the others in one call. Take this one if most questions guess and the sum of all tokens counts. Questions that don't guess get fewer tokens meanwhile.
* **`50`:** in between.

The two values above `0` were worked out from a simple model of how long calls take. They haven't been measured yet.
