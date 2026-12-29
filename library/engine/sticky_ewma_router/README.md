# Stay where the last such prompt went

`sticky_ewma_router decay_pct burst_weight sticky_bonus owed_weight` goes by waiting tokens and `owed_weight` times the tokens to be written. Half of all text kept at a port counts as stored, whatever it says. Once that covers the prompt, `sticky_bonus`, for the same first 64 tokens as the port's last question, and `burst_weight`, against ports lately sent much unread text, do nothing. One failure puts a port last.
