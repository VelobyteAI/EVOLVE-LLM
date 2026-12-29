# Worth that ages with each loss

`greedy_dual factor deep extra` gives a text a worth by its length at each use; what is given up takes its worth off all others, and the lowest goes. Raising `extra` lowers short texts most, raising `deep` makes the longest gain less; `factor` 0 is `least_recent`, more only makes steps finer. Best in a store: as `worth` of `rests_in_order` a text that goes on also counts as given up, so mostly time decides.
