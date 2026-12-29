# The same, letting short prompts through

`credit_slice_picker bud chk blk res flp hit pm fc mp dc qd cut dup wm` is `window_burst_picker` that also excepts prompts with at most `fc` tokens left to compute: they don't wait for `mp` and get the whole `bud`. A higher `fc` gives short questions their first word sooner and makes calls longer when many come at once; 0 turns it off. There are no credits that add up.
