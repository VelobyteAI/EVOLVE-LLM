# Ports in turn

`round_robin` sends each question to the living port that has gone longest without a new one. That spreads the number of questions evenly, whatever they cost: it doesn't look at load, lengths, stored texts or the number of sequences, so a port with long replies gets as many as the others.
