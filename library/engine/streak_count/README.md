# Four fixed grades of hit rate

`streak_count min_g max_g max_b fresh_c` gives `max_g` guesses from 70% right, the middle of both numbers from 40%, and `min_g` below that and at the start. Under 15% after 8 tried tokens a question gets none, and its rate can't recover. It looks at the whole reply, not at streaks. Nobody guesses with over `max_b` questions in the list, nor does one with over `fresh_c` tokens to compute.
