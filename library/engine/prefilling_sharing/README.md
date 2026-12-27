# Reading ports before a back that shares its memory

`prefilling` and `prefilling_many` send long prompts to a port of their own first. Here it is said that they may also stand around a back whose texts share one memory.

`beside ground reading memories` is the list of memories with one more: `reading`, at the place of the reading port. `memories` is what the back inside was promised, whatever it is. So the parts nest: for two reading ports, put one around the other, each with a memory of its own.

A reading port needs a memory in the list. One without counts as closed, and nobody may call it. If its texts don't share, give it `shares = false`.

## The limit

`Room_to_read dialect reading most ground`: the memory of the reading port holds as many full contexts as it reads texts at once, that is, `most` or the port's sequences, whichever is less, and at least one. Each counts in whole steps of the memory.

That is more than is needed when contexts are very long and prompts shorter. A finished prompt keeps its sequence until another takes it, so the bound can't follow from the number of tokens in one call. With long contexts, take a small `most`.

## With a store

Put the `Keeper` around both, as for `prefilling`. A text that comes from a store needs its room like any other: a call counts the whole text of a sequence, wherever its beginning comes from.
