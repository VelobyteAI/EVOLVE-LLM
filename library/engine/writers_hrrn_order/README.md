# Work against waiting and stored text

`writers_hrrn_order wb cb ow bf` puts replies first, then new questions with the least work (tokens to compute plus `ow` times the allowed reply) against `wb` per call waited plus `cb` per stored token plus `bf`. Raising `wb` or `cb` moves up those that waited or have text stored; raising `bf` weakens both, so that the least work goes first.
