# Least to do before the first token

`ttft_router pw dw qw` weighs unread prompt tokens, tokens left to write and waiting tokens; raising one makes it matter more. It estimates no time. Half of all tokens kept at a port count as stored, whatever they say. A port that owes at least two tokens per sequence counts as overloaded, which is nearly every busy one, so idle ports come first. A failure costs just 32 tokens.

## Its numbers

`ttft_router.pw` is how much each unread token of the prompt weighs. A higher value keeps to the port that has its beginning stored.

`ttft_router.dw` is how much each token weighs that a port's running replies still have to write. A higher value avoids ports with long replies.

`ttft_router.qw` is how much each token weighs that waits at a port to be read. A higher value avoids ports with a queue.
