# Three stages of waiting

`min_deadline_order sw hw ow` puts replies first, then new questions by tokens to compute plus `ow` times the allowed reply, less `hw` for each percent stored. Those that waited `sw` calls go before those that didn't, and from twice `sw` on only the wait counts. A smaller `sw` ends waits sooner, a larger `hw` favours stored prompts, a larger `ow` short replies.
