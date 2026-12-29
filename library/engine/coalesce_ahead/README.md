# Hold the call back when many wait

`coalesce_ahead mf ma sh bw wo` starts the next call beside the one that is out if `mf` entries go on, or if `ma` and `sh`% of those out do. But below `mf` it holds the call back while `bw` questions wait and `wo` entries are out, so that all can go together later. If none goes on, it doesn't start. A higher `bw` or `wo` holds back less. `burst_ahead` does the opposite when many wait.
