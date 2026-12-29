# Even work for groups of sequences

`even_ranks seats budget slack adviser` takes the advice of `adviser` and evens out the tokens to compute between groups of `seats` neighbouring sequences. A question moves if a group with a free sequence comes out lighter by more than `slack`, counting what is stored there; more slack means fewer moves. `budget` bounds each group. The first question and those that lack one token go anyway.
