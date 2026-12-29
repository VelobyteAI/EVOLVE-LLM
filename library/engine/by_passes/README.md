# A thinker made of small steps

`by_passes gather row reach` lets a `row` of passes decide who goes, where, how far a prompt is read and what is guessed; `gather` says whether a second call starts. A question without a line from `row` waits, unless the back sends it anyway. `reach` is how much may be taken from a running sequence, and 0 also stops pieces; guesses that the callable reports are ignored, and no memory is shared.
