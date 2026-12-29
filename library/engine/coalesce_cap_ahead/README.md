# Hold back when many wait, and ask more of large calls

`coalesce_cap_ahead mf ms ma sh hs bw wo` is `coalesce_ahead` with two shares: while at most `ms` entries are out, `sh`% must go on, above that `hs`%. With `hs` higher, large calls are split less often, at the price of a pause for those that could go on. `ms` forbids nothing by itself, and `mf` entries that go on start the call whatever the share; with `hs` equal to `sh` both rules are the same.

## Its numbers

`coalesce_cap_ahead.ma` is how many entries of the call that is out have to go on, at least, before their share is looked at. With fewer, the next call isn't started unless `mf` go on. A higher value starts small calls less often.

`coalesce_cap_ahead.bw` is how many waiting questions hold the next call back, if at least `wo` entries are out and fewer than `mf` go on, so that all can go together. A higher value holds back less.

`coalesce_cap_ahead.wo` is how many entries have to be out for `bw` waiting questions to hold the next call back. A higher value holds back less.
