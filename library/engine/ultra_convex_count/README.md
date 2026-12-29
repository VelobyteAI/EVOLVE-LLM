# The squared rule with a trial of its own length

`ultra_convex_count al gc pc mn mx cd nd sg mt mr` is `deep_convex_count` with the length of the trial as a number: until `mt` tokens of a question were checked it gets `cd`, and only then is it judged. With `mt` at 4 both do the same. It allows larger numbers, `mx` up to 512 and `gc` up to 8192, so a few questions can take the whole budget from those further down the list.
