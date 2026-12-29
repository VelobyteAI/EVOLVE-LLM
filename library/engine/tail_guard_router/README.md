# Short replies away from long ones

`tail_guard_router so sd sp qw sc fw` keeps questions that may write at most `so` tokens off ports whose running replies have on average over `sd` left; `sp` says how strongly. `qw` weighs the load, twice for a rank above 1000. Below 4, `sc` favours ports that keep much text of any kind.

## Its numbers

`tail_guard_router.fw` is how much each percent of failed replies at a port weighs, against 4 for each unread token of the prompt. A higher value leaves a port sooner after failures, and one failure among few replies is a high percentage. With 0 failures don't count.
