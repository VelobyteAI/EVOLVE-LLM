# Most stored tokens first

`longest_prefix` puts questions with at most one token to compute first, then the one with the most tokens stored. It counts tokens and not the share, so a long prompt with much stored goes before a short one, however much it still has to compute. Waiting doesn't count: a prompt with nothing stored goes after all that have something. `shortest_prefill` goes by what is left to compute instead.
