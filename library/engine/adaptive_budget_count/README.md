# Guesses by the average hit rate, within one budget

`adaptive_budget_count al gc mn mx fl mr hr` gives `mn` to `mx` guesses by the average hit rate, `mn` to one below `hr`%, none for good below `mr`%. In list order they share `gc` less all tokens to compute, whole waiting prompts too: one long prompt uses it up, then each reply gets `fl`. In `rests_in_order` prompts without a place don't count. `al` slows the average. `mx` up to `mn` makes it `graph_budget_count`.
