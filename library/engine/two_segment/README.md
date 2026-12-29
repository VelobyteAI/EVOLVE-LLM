# Used twice stays longer

`two_segment` gives up texts with at most one use before all with two or more, and in each group the one unused for longest. In a store, texts that come once don't push out those that came back twice. In `ranking` every call of a reply counts as a use, so nearly all texts have two and it is much like `least_recent`. Beyond two, more uses don't count, unlike in `least_used`.
