# Rarely used out by time, the rest by value

`clock_pro_evict cold bias cost want` gives up first texts with at most `cold` uses that no question waits for, longest unused first; the rest stay by length times uses over time unused plus `bias`, plus `want` per token a waiting question shares. In a store a use is a text found again. Elsewhere each call of a reply is one, so hardly any text is in the first group. `cost` changes only rounding if nobody waits.
