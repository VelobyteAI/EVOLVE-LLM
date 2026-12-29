# Mostly stored questions first

`warm_first percent` makes two groups: questions with at least `percent` of their tokens stored go before all others. Inside a group all are equal, and waiting doesn't count. Raising `percent` keeps out new questions that share only a common opening; at 100 even a running reply with one token to compute is in the second group, and at 0 all are in the first.
