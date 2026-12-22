# What the contract leaves open

## The distribution of replies

`Rule` says that a reply is explained by some choices, each allowed after its history. It does not say how often each reply comes, and no law about one run can. Rejection sampling, for example, keeps the distribution but gives another token for the same seed.

A law about it would range over the randomness that a site supplies:

* The site gives an engine a source `w` drawn from a known distribution, as messages or as `Place.seed`.
* The model gives a distribution `p settings history` instead of the relation `may`, and `may` is its support.
* For every environment that does not depend on `w`, the replies, as a function of `w`, are distributed as if each token were drawn from `p` after its own history. Replies to different requests are jointly independent, unless they are given the same seed.

That compares whole families of runs, so it would be a second promise beside `Serves` and not a clause of it. For this, `may` has to stay a relation on settings and history alone, `seed` has to stay the site's to choose, and `Component` has to stay a function of its events, so that all randomness enters through them.

## That a split engine finishes

`split_serves` and `nested_meets` show that an engine made of parts says nothing it should not. They do not show that it finishes. For the split in `Halves`, `Progress.finishes` would give it, and three things are missing:

* The traces `C n` and `D n` in `Progress` have to be tied to the joined trace, so that `Fair`, which speaks of the joined trace, gives each part inputs that meet its assumptions. `Compose.Tracks` holds such worlds but does not say that their parts are `C n` and `D n`.
* The front has to be shown to close every client once its question is answered or its back falls silent. Its invariant does not yet say that an answered question is no longer waiting.
* The back has to be shown to answer every question, given that its models settle. Its invariant does not yet say that a settled question was passed on.

`Private` promises nothing about time either. The router in `Router` shows why it should: a question given to a model that is then lost is never answered while the other model lives, and that meets every contract here.
