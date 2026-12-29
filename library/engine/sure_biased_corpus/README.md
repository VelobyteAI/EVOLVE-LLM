# The own text has an advantage

`sure_biased_corpus min_order max_order stretch self_bias short_cap max_docs window` lets another question's text win only if it agrees on over `self_bias` tokens more than an own match of `min_order` up. Shorter own ones guess up to `short_cap` if all agree, but a longer one elsewhere below `min_order` silences them. It holds `max_docs` texts; with no more than the questions at once, no ended one stays.
