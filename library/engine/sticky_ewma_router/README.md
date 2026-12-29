# Stay where the last such prompt went

`sticky_ewma_router decay_pct burst_weight sticky_bonus owed_weight` adds waiting tokens, `owed_weight` times those to be written, and unread, where half of all text kept at a port counts as read. `sticky_bonus` takes off unread tokens if the port's last question began with the same 64. `burst_weight` is against ports lately sent unread text; a higher `decay_pct` recalls that longer. One failure puts a port last.
