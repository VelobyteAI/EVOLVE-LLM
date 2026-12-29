# Load per sequence, away from queues

`ewma_tail_router owed_weight rem_pct kv_weight tail_weight` adds up waiting, unread and still unwritten tokens per sequence, tokens of open questions (`kv_weight`) and waiting questions (`tail_weight`). It keeps no moving average, despite its name. `rem_pct` counts that share of all texts kept there as stored, whatever they say; 0 trusts only the prompt's own beginning. One failure ever puts a port last.
