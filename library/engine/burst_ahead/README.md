# Start for a large group or a long queue

`burst_ahead mf ma sh bw mb` starts the next call beside the one that is out if `mf` entries go on, or `ma` and `sh`% of those out, or if `bw` questions wait and `mb` go on. So a queue makes it start with fewer, the opposite of `coalesce_ahead`. Raising any of the numbers starts it less often. With `mb` from `mf` up the queue doesn't matter.
