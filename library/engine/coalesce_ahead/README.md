# Hold the call back when many wait

`coalesce_ahead mf ma sh bw wo` starts the next call if `mf` entries go on, or if `ma` and `sh`% do. But below `mf` it holds the call back while `bw` questions wait and `wo` entries are out, so that all go together later. Those without a free place count too, also in `rests_in_order`: with more chats than places replies pause for nobody. Raising `bw` above the usual queue prevents that; a higher `wo` holds back less.
