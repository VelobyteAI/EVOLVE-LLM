# A share that a queue makes easier to reach

`wait_ratio_ahead tp ww ma` starts the next call if at least `ma` entries go on and, with `ww`% of the number that wait, make up `tp`% of those out. A higher `ww` gets new questions in sooner but leaves groups split. In `running_ahead` those without a free place count too, so with a long queue only `ma` matters; in `rests_in_order` they don't. It is `queue_ahead` without the trigger, and `ww` may go up to 200.
