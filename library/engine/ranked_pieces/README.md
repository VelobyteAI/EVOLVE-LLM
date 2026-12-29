# Ranked questions, with prompts in pieces

`ranked_pieces order worth feed share` takes three parts and is `portioned` with the adviser of `ranked`: `order` says who goes, `worth` which stored text is given up, and `feed`, in place of a budget, how many tokens each computes. With fewer than `share` tokens stored, a question sits out if one in the call begins with the same `share`; 0 turns that off. The oldest always goes, and whole.
