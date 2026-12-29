# Three sizes of call, and a share that grows with the queue

`dual_budget_ahead ds mf so ss ms ma sh hs wb bw wo` is `waiting_scaled_ahead` with a third size of call: the share asked for starts at `ss` with up to `so` entries out, at `sh` up to `ms`, and at `hs` above. A low `ss` lets small calls overlap more easily. It has no budget despite its name, and with `ss` equal to `sh` and `so` at most `ms` it is the same as that rule.

## Its numbers

`dual_budget_ahead.ds` is what percentage of the entries out has to go on when no question waits. A higher value waits more often for the call that is out.

`dual_budget_ahead.mf` is how many entries that go on start the next call whatever their share, while questions wait. A higher value leaves more calls to the share.

`dual_budget_ahead.ma` is how many entries of the call that is out have to go on, at least, before their share is looked at. With fewer, the next call isn't started. A higher value starts small calls less often.

`dual_budget_ahead.wb` is by how many points the share asked for rises with each waiting question, of which 64 count at most, up to 100. A higher value waits more often for the call that is out while many wait, so that more can go together.

`dual_budget_ahead.bw` is how many waiting questions hold the next call back, if at least `wo` entries are out and fewer than `mf` go on, so that all can go together. A higher value holds back less.

`dual_budget_ahead.wo` is how many entries have to be out for `bw` waiting questions to hold the next call back. A higher value holds back less.
