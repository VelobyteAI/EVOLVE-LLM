# Give up doubles, then short texts

`prefix_lru dup_share` fills the sequences in order of arrival, without a budget, and despite its name ignores when a text was last used. A question goes on in the sequence whose whole text it begins with, or takes an empty one, then one that shares `dup_share` tokens with another, then the shortest; a higher `dup_share` counts fewer as doubles. Long texts stay stored, even if nobody wants them.
