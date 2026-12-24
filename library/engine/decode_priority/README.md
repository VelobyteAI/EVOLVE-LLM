# Little to compute first

`decode_priority` puts first every question with at most `short_cut` tokens to compute, whatever the others have waited. Replies being written belong to these. Among the rest, few tokens to compute, much stored text and waiting count.

The lowest number goes first. [`specs`](specs/Lib.antt) proves on [examples](../goes_first) that this order puts first a short prompt before a long one, one that has waited before one that just came, one with stored text before one without, and a reply that has begun before a long new prompt.

A new question with as few tokens to compute stands in the same group as a reply. To put replies before all new questions, use [`begun_first`](../begun_first).
