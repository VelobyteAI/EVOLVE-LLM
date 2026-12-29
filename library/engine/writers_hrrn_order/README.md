# Work against waiting and stored text

`writers_hrrn_order wait hit out floor` puts replies first, then new questions with the least work (tokens to compute plus `out` times the allowed reply) against `wait` per call waited plus `hit` per stored token plus `floor`. Raising `wait` or `hit` moves up those that waited or have text stored; raising `floor` weakens both, so that the least work goes first.
