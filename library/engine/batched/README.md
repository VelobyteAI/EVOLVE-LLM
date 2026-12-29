# Many questions in a call, in order of arrival

`batched` puts questions into each call in order until the sequences are used up, running replies first, and lets each draw as many tokens as the callable allows. A new question joins when the call that is out has landed and a sequence is free. Prompts go whole, without any budget, so a long one holds up all replies. It takes no other parts; `coalesced` adds limits, and `advised` lets an adviser choose.
