# New tokens counted in blocks

`block_write_plan bs ml ab lb mp` counts full blocks of `bs` tokens. A text of `ml` tokens or more is saved when computed if it has `ab` blocks more than the store and `mp` percent of it is new, and when leaving if it has `lb` more. Larger numbers write less often, but a remainder below a block may be lost. In `rests_in_order` `ab` and `mp` hold only for new prompts; replies are saved only when they leave.
