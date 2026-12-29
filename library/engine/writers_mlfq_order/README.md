# Steps by size, up by waiting

`writers_mlfq_order small mid large wait out` puts replies first, then new questions in four steps by tokens to compute, cut at the first three numbers; a cut not above the one before it does nothing. Half stored moves up a step, and so does each `wait` calls waited. In a step, tokens to compute plus `out` times the allowed reply decide, so a long prompt can still wait in the top one.
