# Hold back when many wait, and ask more of large calls

`coalesce_cap_ahead mf ms ma sh hs bw wo` is `coalesce_ahead` with two shares: while at most `ms` entries are out, `sh`% must go on, above that `hs`%. With `hs` higher, large calls are split less often, at the price of a pause for those that could go on. `ms` forbids nothing by itself, and `mf` entries that go on start the call whatever the share; with `hs` equal to `sh` both rules are the same.
