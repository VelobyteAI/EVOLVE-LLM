# At most a few new prompts a call

`quad_hyst_picker bud chk blk res hit pm mp qd cut dup wm` is `quad_peer_picker` that lets a prompt wait if `mp` others are in the call already. Those with `hit`% or `pm` tokens computed are excepted, and they also get the whole `bud`. A lower `mp` keeps calls short for running replies and delays first words. Nothing is remembered from call to call.
