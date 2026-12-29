# Long prompts and short ones by different loads

`pd_cache_router store_cost prefill_cut phase_weight fail_weight` keeps a question with more than `prefill_cut` unread tokens off ports with much left to write, and any other off ports with many waiting tokens. `phase_weight` makes that stronger. Unread tokens and the share of failed replies add to the cost. Below 4, `store_cost` favours ports that keep much text of any kind. No port is set apart for prompts.
