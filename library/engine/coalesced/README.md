# Batches with a budget

`coalesced token_budget min_share multi_draw` fills a call in order of arrival up to `token_budget` tokens to read. A question that shares `min_share` tokens with one in the call waits until they're stored; the largest value turns that off. If several are open, each draws at most `multi_draw` tokens beyond the first. Whoever doesn't fit stops all behind it, but the first always goes. It takes no other parts.
