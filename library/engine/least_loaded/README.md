# The fewest questions

`least_loaded weight` takes the port with the fewest questions, where a waiting one counts `weight` times a running one. If all ports have the same number of sequences, every `weight` from 1 up chooses alike; it matters only between ports of different size. On a tie the first port wins. Lengths and stored texts don't count.
