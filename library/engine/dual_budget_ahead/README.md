# Three sizes of call, and a share that grows with the queue

`dual_budget_ahead ds mf so ss ms ma sh hs wb bw wo` is `waiting_scaled_ahead` with a third size of call: the share asked for starts at `ss` with up to `so` entries out, at `sh` up to `ms`, and at `hs` above. A low `ss` lets small calls overlap more easily. It has no budget despite its name, and with `ss` equal to `sh` and `so` at most `ms` it is the same as that rule.
