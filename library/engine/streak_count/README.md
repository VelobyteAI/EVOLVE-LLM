# Four fixed grades of hit rate

`streak_count min_g max_g max_b fresh_c` gives `max_g` guesses from 70% right, the middle of both numbers from 40%, and `min_g` below that and at the start. Under 15% after 8 checked tokens a question stops for good. It looks at the whole reply, not at streaks. Nobody guesses while over `max_b` questions run or wait (in `rests_in_order` without those that get no place), nor one with over `fresh_c` tokens to compute.
