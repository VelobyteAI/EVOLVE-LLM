# Smaller pieces the more replies run

`adaptive_chunk_picker bud chk blk res cut dup` is `chunked_picker` (`bud`, `chk`, `cut` and `dup` are its numbers) that spares running replies more: each one ahead in the call, up to 8, takes `res` off `bud`, down to 64, and from 8 on pieces are a quarter. Pieces are multiples of `blk`. A higher `res` keeps calls short and reads prompts later. It overwrites short and long unused texts first.
