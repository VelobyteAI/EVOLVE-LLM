# A short grace, then texts used once go

`scan_lfu_lru grace use len want` gives up first texts used at most once and unused for `grace`, shortest first; then those still in their grace; then the rest, by `use` per use plus `len` per token, fading each `grace`. `want` per token a waiting question shares can lift a text over a group. In a store a use is a text found again. Elsewhere each call of a reply is one, so nearly all are in the last group.
