# A share that grows ever faster with the queue

`hyst_quad_ahead ds mf so ss ms ma sh hs wb qw bw wo` is `dual_budget_ahead` with one more term: beside `wb` points for each waiting question, the share asked for grows by `qw` sixteenths of their number squared. A higher `qw` holds calls back for a long queue but hardly for a short one, and 0 makes both rules the same. It remembers nothing, so there is no hysteresis in it.
