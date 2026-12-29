# New tokens counted in blocks

`block_write_plan bs ml ab lb mp` counts full blocks of `bs` tokens. A text of `ml` tokens or more is saved when computed if it has `ab` blocks more than the store and `mp` percent of it is new, and when leaving if it has `lb` more, whatever the percentage. Larger numbers save less often. Tokens that don't fill a block don't count, so the end of a text may be lost.
