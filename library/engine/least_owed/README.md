# Shortest allowed reply first

`least_owed` lets the question go first that may write the fewest further tokens, by the limit and not the real length. It ignores the prompt, the stored text and the waiting. So replies near their limit finish first, but a new question with a small limit goes before a reply with more left, and one with a large limit goes after all that may write less, however long it has waited.
