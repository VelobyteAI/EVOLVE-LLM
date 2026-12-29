# The same, with a floor in percent

`window_burst_picker bud chk blk res flp hit pm mp dc qd cut dup wm` is `prefix_fair_picker` with another floor: running replies take `res` each off `bud`, down to `flp`% of it instead of 64. A higher `flp` leaves more for prompts while many replies run, and makes those calls longer; at 100 `res` changes nothing.
