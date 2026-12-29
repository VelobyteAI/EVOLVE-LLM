# Only the nearly finished while there are any

`preempt_adviser finish_cut short_cut dup_share` lets only questions with at most `finish_cut` tokens left to write go beside the oldest, while there are any. Others stand still; in `running_ahead` and `rests_in_order` running replies only miss every second call. Otherwise at most one with over `short_cut` tokens to compute goes. With under `dup_share` stored a question waits for one that begins alike.
