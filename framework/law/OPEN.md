# What the contract leaves open

## The distribution of replies

`Rule` says that a reply is explained by some choices, each allowed after its history. It does not say how often each reply comes, and no law about one run can. Rejection sampling, for example, keeps the distribution but gives another token for the same seed.

A law about it would range over the randomness that a site supplies:

* The site gives an engine a source `w` drawn from a known distribution, as messages or as `Place.seed`.
* The model gives a distribution `p settings history` instead of the relation `may`, and `may` is its support.
* For every environment that does not depend on `w`, the replies, as a function of `w`, are distributed as if each token were drawn from `p` after its own history. Replies to different requests are jointly independent, unless they are given the same seed.

That compares whole families of runs, so it would be a second promise beside `Serves` and not a clause of it. For this, `may` has to stay a relation on settings and history alone, `seed` has to stay the site's to choose, and `Component` has to stay a function of its events, so that all randomness enters through them.
