# Short and long prompts on ports of their own

`by_length most short` sends prompts of at most `most` tokens to the first `short` ports and longer ones to the rest, each time to the port with the fewest questions. Long prompts then don't hold up short ones, but one group can be crowded while the other is idle. If a group has no living port, or `short` is 0, all ports are open to every question. Stored texts don't count.
