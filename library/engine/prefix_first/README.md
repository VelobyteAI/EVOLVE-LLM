# The stored text, unless the queue is too long

`prefix_first least gap factor` goes to the port that has most of the prompt stored, if that is at least `least` tokens, otherwise to the one with the fewest waiting tokens. It leaves the stored text only if its port has over `gap` tokens more to read, and over `factor` times as many, as the other. Raising either keeps it there longer; a `factor` of 0 or 1 adds nothing. Running replies hardly count.
