# Longest passed over first

`take_turns` lets the question go first that has waited the most calls. In `ranking` the count starts again at 0 with each place, so a running reply counts as not having waited: in an engine that doesn't keep its sequence for it, it gives way to new ones and is computed again. As `order` of `rests_in_order` the count runs from the arrival and replies keep their places, so it is the same as `first_come`.
