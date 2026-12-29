# A share that a queue makes easier to reach

`wait_ratio_ahead tp ww ma` starts the next call if at least `ma` entries go on and, with `ww`% of the number that wait, make up `tp`% of those out. A higher `ww` makes a queue start it sooner, so with a long one only `ma` matters; with 0 the queue doesn't count. It is `queue_ahead` without the trigger, and `ww` may go up to 200.
