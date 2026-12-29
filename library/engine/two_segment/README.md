# Used twice stays longer

`two_segment` gives up texts with at most one use before all with two or more, and in each group the one unused for longest. So texts that come once don't push out those used twice. Beyond two, more uses don't count, unlike in `least_used`; if nearly all texts have two uses, it is much like `least_recent`. Length doesn't count. It has no numbers to set.
