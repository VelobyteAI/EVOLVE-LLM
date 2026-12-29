# The same beginning to the same port

`prefix_ring_router pl dc ic mu ow` sends prompts with the same first `pl` tokens where they last went. It recalls `dc` such beginnings; new ones get a computed port. If it ever failed, has over `mu`% of its sequences asked for or `ic` more work than the least, the cheapest gets it. Work: waiting plus `ow` times unwritten tokens.
