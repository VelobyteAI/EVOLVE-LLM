# Guesses by the average hit rate, within one budget

`adaptive_budget_count al gc mn mx fl mr hr` gives `mn` to `mx` guesses by the average hit rate, `mn` to one below `hr`% and none below `mr`%, whose rate then can't recover. In list order they share `gc` less all tokens to compute in the list, whole prompts too; if these use it up, each reply gets `fl`. A higher `al` slows the average. `mx` up to `mn` makes it `graph_budget_count`.
