# A short grace, then texts used once go

`scan_lfu_lru gi rw lw ww` gives up first texts used at most once and unused for `gi`, shortest first; then the others used at most once; then the rest, by `rw` per use plus `lw` per token, fading with each `gi` unused. Raising `gi` spares new texts longer and lets the others fade more slowly. `ww` per token a waiting question shares is added and can lift a text over a group.
