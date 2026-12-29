# Long prompts and short ones by different loads

`pd_cache_router sc pc pw fw` keeps a question with more than `pc` unread tokens off ports with much left to write, and any other off ports with many waiting tokens. `pw` makes that stronger. Unread tokens and the share of failed replies add to the cost. Below 4, `sc` favours ports that keep much text of any kind. No port is set apart for prompts.

## Its numbers

`pd_cache_router.fw` is how much each percent of failed replies at a port weighs, against 4 for each unread token of the prompt. A higher value leaves a port sooner after failures, and one failure among few replies is a high percentage. With 0 failures don't count.
