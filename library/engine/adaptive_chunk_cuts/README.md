# Pieces that shrink beside many replies

`adaptive_chunk_cuts sb dm dc sc mn mx hc bk mg` shares `sb` tokens, less `dm` per reply token (up to `sc` unread), among prompts in order. A piece has at most `mx`, from `dc` replies on also `hc`, and ends `mg` short of a multiple of `bk` in the call if that leaves `mn`. With less than `mn` left only prompts that fit whole go; keep `mx` and `hc` above it. The first request goes whole, so as `first` it does nothing.
