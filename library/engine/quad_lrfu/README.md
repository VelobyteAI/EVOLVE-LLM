# Uses times cost, fading with time

`quad_lrfu want len square step` keeps texts by one plus their uses, times cost, over one more for each `step` of time unused, plus `want` per token a waiting question shares. The cost is `len` per token plus `square` per 64th of the squared length; with both 0 only waiting questions count. Raising `step` slows the fading. In a store a use is a text found again; elsewhere each call of a reply is, so long ones stay.
