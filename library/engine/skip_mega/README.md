# Budget, one long prompt, kept beginnings

`skip_mega token_budget decode_cut prefix_share miss_draw` joins the budget of `coalesce_skip`, the one long prompt of `piggyback_decode` and the kept beginnings of `slot_pinned`, and skips whoever breaks a rule, except the first. A long prompt draws one token, a text whose last two tokens came before all the port allows, any other up to `miss_draw` more than one. More draws need fewer calls, but new questions wait.

## Its numbers

`skip_mega.token_budget` is how many tokens all questions of a call may have to compute together. Who doesn't fit is skipped, but the first goes anyway. A higher value reads prompts sooner in longer calls.

`skip_mega.decode_cut` is up to how many tokens to compute a question isn't a long prompt. A call takes only one long prompt beside its first question, none if that is one, and a long prompt draws one token. A higher value counts fewer as long.

`skip_mega.prefix_share` is how long two texts have to begin alike to count as sharing. A question waits while one that shares with it is being read, and none takes a sequence whose beginning no other holds. A higher value keeps fewer beginnings and makes fewer wait.
