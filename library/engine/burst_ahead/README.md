# Start for a large group or a long queue

`burst_ahead mf ma sh bw mb` starts the next call beside the one that is out if `mf` entries go on, or `ma` and `sh`% of them, or `bw` questions wait and `mb` go on. The last gets new questions in early but may leave two half-empty calls. In `running_ahead` those without a free place count too, so a long queue always does it; in `rests_in_order` they don't. With `mb` from `mf` up the queue doesn't matter.
