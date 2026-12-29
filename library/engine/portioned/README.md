# An adviser, with prompts in pieces

`portioned adviser feed` takes two parts: the `adviser` says who goes and in which sequence, and `feed` how many tokens each may compute, so a longer prompt goes in pieces, and with 0 even a running reply sits out. Smaller pieces hold the replies up less but need more calls. The oldest question always goes, and whole, whatever both say.
