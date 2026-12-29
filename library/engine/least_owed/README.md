# Shortest allowed reply first

`least_owed` lets the question go first that may write the fewest further tokens, by the limit and not the real length. It ignores the prompt, the stored text and the waiting. In `ranking` replies near their limit finish first, but a new question with a small limit can go before a reply. As `order` of `rests_in_order` it only sorts new questions, and one with a large limit may wait until it is the oldest.
