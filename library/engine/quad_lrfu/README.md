# Uses times cost, fading with time

`quad_lrfu ww lw qw ds` keeps texts by one plus their uses, times cost, over one more for each `ds` of time unused, plus `ww` per token a waiting question shares. The cost is `lw` per token plus `qw` per 64th of the squared length; with both 0 only waiting questions count. Raising `ds` slows the fading. In a store a use is a text found again; elsewhere each call of a reply is, so long ones stay.
