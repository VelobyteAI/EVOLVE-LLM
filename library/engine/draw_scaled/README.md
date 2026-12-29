# Fewer draws when many ask

`draw_scaled draw_budget` is like `batched`, but divides `draw_budget` among the open questions, counting no more than there are sequences: each draws its share of tokens beyond the first. Alone, a question draws many in a call; with more questions than the budget, each draws one, and new ones get in sooner. Raising it gives longer calls. Prompts go whole and aren't counted. It takes no other parts.
