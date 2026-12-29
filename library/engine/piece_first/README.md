# Begun prompts before untouched ones

`piece_first least order` puts replies first, then new questions with at least `least` tokens stored, fewest to compute first, then the rest by `order`. So prompts already read in part are finished before others begin, but one that only shares an opening with a stored text counts the same. Raising `least` lets fewer jump ahead; for them waiting doesn't count.
