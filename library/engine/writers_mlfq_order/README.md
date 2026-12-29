# Steps by size, up by waiting

`writers_mlfq_order sc mc lc pw ow` puts replies first, then new questions in four steps by tokens to compute, cut at the first three numbers; a cut not above the one before it does nothing. Half stored moves up a step, and so does each `pw` calls waited. In a step, tokens to compute plus `ow` times the allowed reply decide, so a long prompt can still wait in the top one.

## Its numbers

`writers_mlfq_order.sc` is up to how many tokens to compute a new question is in the first step. A higher value puts more questions there.

`writers_mlfq_order.mc` is up to how many tokens to compute a new question is in the second step, if it is above `sc`. A higher value moves more up from the third.

`writers_mlfq_order.lc` is up to how many tokens to compute a new question is in the third step, if it is above `mc`; all longer ones are in the last. A higher value moves more up from the last.
