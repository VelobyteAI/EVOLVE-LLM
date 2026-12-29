# Cutting the first prompt

`cutting picker feed` cuts the prompt of the question that stands first into pieces, one a call, and leaves the rest of each call to its picker. `feed` gives the size of a piece, 0 for whole. A long prompt behind a running reply isn't first, so this part doesn't cut it. `shared_budget` as `feed` never cuts here, `fixed_chunk` does. It takes a picker and a size rule; `cut_guessing` cuts every prompt.
