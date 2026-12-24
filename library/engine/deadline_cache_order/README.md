# Past its deadline first

`deadline_cache_order` lets a question that has waited `slack_warn` calls jump forward by `breach_bonus`, and by twice that after twice as many calls. Otherwise the least remaining work and a large stored share go first.

The lowest number goes first. [`specs`](specs/Lib.antt) proves on [examples](../goes_first) that this order puts first a short prompt before a long one, one that has waited before one that just came, one with stored text before one without, a reply that has begun before a long new prompt, and a reply near its end before one that is far from it.

A new question whose text is stored, or one that has waited long, can still go before a reply that is being written. In an engine that doesn't [keep a sequence for its question](../running_ahead#who-keeps-a-sequence), put [`begun_first`](../begun_first) around it.
