# Few unknown beginnings in a call

`prefix_grouped warm_share max_cold` skips a question with fewer than `warm_share` tokens stored if the call has `max_cold` such or one that begins alike, and any that would overwrite the only copy of a beginning that long; only the first is exempt. A higher `warm_share` guards longer beginnings, but texts shorter than it not at all, and a reply no longer than that counts as not stored and may sit out.
