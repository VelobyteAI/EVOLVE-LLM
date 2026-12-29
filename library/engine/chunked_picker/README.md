# Pieces within a budget, in the order given

`chunked_picker token_budget chunk_size short_cut dup_share` reads up to `token_budget` tokens a call, in the order given, and up to `chunk_size` of a prompt, half behind 4 entries of at most `short_cut` tokens, such as running replies. The first goes whole, however long. Who shares `dup_share` tokens with one in the call waits for it. A higher budget reads prompts sooner and delays replies.
