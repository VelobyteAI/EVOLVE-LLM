# The other continuation

`self_alt_match min_order max_order stretch window` finds the match `self_suffix` would use, leaves out every place that goes on with the same token, and copies from the longest match left. So it guesses only where the own text has gone on in two ways, and never what the longest match says. Both matches need `min_order` tokens; it searches twice; the copy stops at the end of the text; `lz_alt_match` runs on.
