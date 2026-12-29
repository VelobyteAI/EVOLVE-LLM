# Stored text against how full a port is

`het_cache_router sc uw fw ow` weighs unread prompt tokens against the percentage of sequences in use (`uw`), the share of failed replies and, once all sequences are taken, each further question (`ow`). Below 4, `sc` favours ports that keep many tokens of any text. It knows ports apart only by their number of sequences, not by their speed.

## Its numbers

`het_cache_router.fw` is how much each percent of failed replies at a port weighs, against 4 for each unread token of the prompt. A higher value leaves a port sooner after failures, and one failure among few replies is a high percentage. With 0 failures don't count.
