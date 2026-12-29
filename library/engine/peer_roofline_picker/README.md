# The same, giving up what is there twice

`peer_roofline_picker bud chk blk res hit ctx cut dup wm` is `roofline_chunk_picker` with another choice of what to overwrite: after empty sequences it takes one whose text begins with the same `wm` tokens as another sequence's, so that beginning isn't lost. A lower `wm` finds more such pairs and may give up long texts that share little.
