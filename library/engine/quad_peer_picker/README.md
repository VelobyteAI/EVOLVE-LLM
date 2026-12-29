# A budget of cost, not of tokens

`quad_peer_picker bud chk blk res hit qd cut dup wm` is `peer_roofline_picker` with a budget of cost: n tokens behind k computed ones cost n + n(2k + n) / `qd`. Pieces shrink with k in the same way, not below `blk`. `cut` is a cost too, and there is no `ctx`. A lower `qd` makes long texts dearer, so fewer of their tokens go in a call. It is a guess at the time, not a measured one.
