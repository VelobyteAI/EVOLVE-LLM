# A share that grows ever faster with the queue

`hyst_quad_ahead ds mf so ss ms ma sh hs wb qw bw wo` is `dual_budget_ahead` with one more term: beside `wb` points for each waiting question, the share asked for grows by `qw` sixteenths of their number squared. A higher `qw` holds calls back for a long queue but hardly for a short one, and 0 makes both rules the same. It remembers nothing, so there is no hysteresis in it.

## Its numbers

`hyst_quad_ahead.ds` is what percentage of the entries out has to go on when no question waits. A higher value waits more often for the call that is out.

`hyst_quad_ahead.mf` is how many entries that go on start the next call whatever their share, while questions wait. A higher value leaves more calls to the share.

`hyst_quad_ahead.so` is up to how many entries out the share `ss` is asked for. A higher value counts more calls as small.

`hyst_quad_ahead.ss` is what percentage has to go on while at most `so` entries are out, before the waiting questions add to it. A lower value lets small calls overlap more easily.

`hyst_quad_ahead.ms` is up to how many entries out the share `sh` is asked for; above it `hs`. If it is below `so`, `sh` is never asked for.

`hyst_quad_ahead.ma` is how many entries of the call that is out have to go on, at least, before their share is looked at. With fewer, the next call isn't started. A higher value starts small calls less often.

`hyst_quad_ahead.sh` is what percentage has to go on while more than `so` and at most `ms` entries are out, before the waiting questions add to it. A higher value waits more often for the call that is out.

`hyst_quad_ahead.hs` is what percentage has to go on while more than `ms` entries are out, before the waiting questions add to it. A higher value splits large calls less often and lets those that could go on pause.

`hyst_quad_ahead.bw` is how many waiting questions hold the next call back, if at least `wo` entries are out and fewer than `mf` go on, so that all can go together. A higher value holds back less.

`hyst_quad_ahead.wo` is how many entries have to be out for `bw` waiting questions to hold the next call back. A higher value holds back less.
