# Worth that ages with each loss

`greedy_dual factor deep extra` gives a text a worth by its length at each use; what is given up takes its worth off all others, and the lowest goes. Raising `extra` lowers short texts most, raising `deep` makes the longest gain less; `factor` 0 is `least_recent`, more only makes steps finer. A place whose text got younger or shorter counts as given up. Among equals the one unused for longest goes.
