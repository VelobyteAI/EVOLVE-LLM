# Fewest tokens to compute first

`shortest_prefill` lets the question go first that has the fewest tokens to compute, so stored text helps. Waiting doesn't count: a long prompt goes after all shorter ones, however long it has waited; `response_ratio` counts it. A reply that lacks one token has the score 1, so a new question stored but for one token comes equal to it, and one stored whole goes before it; `begun_first` puts the reply first.
