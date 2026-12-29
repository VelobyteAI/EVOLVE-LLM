# Rarely used out by time, the rest by value

`clock_pro_evict cold bias cost want` gives up first texts with at most `cold` uses that no question waits for, longest unused first; the rest stay by length times uses over time unused plus `bias`, plus `want` per token a waiting question shares. Raising `cold` puts more texts in the first group, `bias` makes time count less. `cost` weighs length and uses against `want`; if nobody waits it changes only rounding.
