# Load per sequence, away from queues

`ewma_tail_router ow rp kw tw` adds up waiting, unread and still unwritten tokens per sequence, tokens of open questions (`kw`) and waiting questions (`tw`). It keeps no moving average, despite its name. `rp` counts that share of all texts kept there as stored, whatever they say; 0 trusts only the prompt's own beginning. One failure ever puts a port last.
