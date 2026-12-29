# Least to do before the first token

`ttft_router prefill_weight decode_weight queue_weight` weighs unread prompt tokens, tokens left to write and waiting tokens; raising one makes it matter more. It estimates no time. Half of all tokens kept at a port count as stored, whatever they say. A port that owes at least two tokens per sequence counts as overloaded, which is nearly every busy one, so idle ports come first. A failure costs just 32 tokens.
