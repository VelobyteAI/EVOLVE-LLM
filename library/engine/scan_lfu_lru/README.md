# A short grace, then texts used once go

`scan_lfu_lru grace use len want` gives up first texts used at most once and unused for `grace`, shortest first; then those still in their grace; then the rest, by `use` per use plus `len` per token, fading with each `grace` unused. Raising `grace` spares new texts longer and lets the others fade more slowly. `want` per token a waiting question shares is added and can lift a text over a group.
