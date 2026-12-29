# The longer the queue, the larger the share

`waiting_scaled_ahead ds mf ms ma sh hs wb bw wo`: `ma` entries must go on and `sh`% (`hs`% with over `ms` out), plus `wb` points for each waiting question, 100 at most. While some wait, `mf` that go on start the call anyway; else `bw` waiting beside `wo` out stop it. With nobody waiting, `ma` and `ds`% count. If none goes on, it doesn't start. In `queue_ahead` a queue starts calls sooner instead.
