# Rarely used out by time, the rest by value

`clock_pro_evict cm rb cw dw` gives up first texts with at most `cm` uses that no question waits for, longest unused first; the rest stay by length times uses over time unused plus `rb`, plus `dw` per token a waiting question shares. Raising `cm` puts more texts in the first group, `rb` makes time count less. `cw` weighs length and uses against `dw`; if nobody waits it changes only rounding.
