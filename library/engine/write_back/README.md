# Save when a text leaves

`write_back` saves a text only when its sequence is about to lose it, and only if the store lacks part of it. It writes seldom, but until then the store doesn't have the text. `write_through` saves at the other moment, `write_both` at both, and `min_write_back` leaves out short texts and small gains.
