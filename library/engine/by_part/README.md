# A rule for one part of the questions

`by_part parts which rule` sorts prompts into `parts` groups by a number made from their length and last 64 tokens. Group `which` is placed by `rule`, every other question goes to place 0. That suits `prefilling`, where place 0 is straight to the back; in front of equal ports it crowds the first. More `parts` means fewer questions for `rule`. If `which` isn't below `parts`, `rule` is never asked.
