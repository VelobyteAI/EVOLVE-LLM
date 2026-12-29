# A fixed budget for the guesses of a call

`budget_whole` lets guesses through in list order while they fit into `budget` tokens a call; one that doesn't fit is dropped whole, and a shorter one behind it can still go. Questions with under `min_rate` percent right get none for good once they have tried `trial` tokens; `min_rate` 0 turns that off. In `running_ahead` and `rests_in_order` replies still being answered take room too, though their guess isn't sent.

`budget_trim` is `budget_whole`, but the guess that no longer fits into `budget` is cut to the room that is left instead of dropped. So the first questions can take all of it, and the last guess may be very short. In `running_ahead` and `rests_in_order` replies still being answered take room too, though their guess isn't sent, so less than `budget` goes out. `evenly_cut` shares the room evenly instead.
