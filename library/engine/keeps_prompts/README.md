# Keep a chat's prompt where the store waits for it

For models whose state can't be cut back to any length, and chats whose next turn drops something from the last reply, such as the thoughts. The next turn then goes on from the last prompt, so its state has to be kept just before the prompt ends. Two parts do that together: [`ends_at`](../ends_at) ends a piece of the prompt there, and [`turn_states`](../turn_states) saves the state of that piece.

Both take a number `less`, how many tokens before the end. If the two numbers differ, no prompt is kept and nothing says so. This package takes `less` once and gives it to both. It has to be at least 1, because `ends_at` with 0 ends no piece early.

| Your back | Take |
| --- | --- |
| Its texts share one memory | `keeps_prompts_sharing ground thinker number plan worth less gain over` |
| Each sequence has its own room | `keeps_prompts ground thinker number plan worth less gain over` |

`thinker` is the one for [`running_ahead`](../running_ahead), without `ends_at`. If it has [`whole_loads`](../whole_loads), its `behind` has to be the same number as `over` here. The other numbers mean what they mean in `turn_states`.

## When to take `turn_states` alone

* The plan keeps only the ends of replies, as [`write_back`](../write_back) does. Then `less` doesn't matter, and `ends_at` would only add a piece to each prompt.
* The back isn't `running_ahead`, or something has to stand between it and the store.

If the state can be cut back to any length, take neither. [`told_shelf`](../told_shelf) is for that.

## What is proved

Both engines keep the contract, as their parts do. `kept_where_it_is_cut` says that where `ends_at` changes a cut, the piece ends where `turn_states` waits for it. It doesn't say that the plan wants the text or that the store has a place for it. [`Examples`](specs/Examples.antt) has a prompt that is kept with one number and lost with two.
