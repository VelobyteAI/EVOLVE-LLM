# The first may wait for stored texts

`priority_skip defer_limit dup_share` holds back the oldest question, even a running reply, for up to `defer_limit` calls before each call it joins, while another has more tokens stored and at least `dup_share`. Meanwhile only those with `dup_share` stored go. With 0 the first always goes. A new text takes an empty sequence, then one with a doubled beginning, then the longest unused.
