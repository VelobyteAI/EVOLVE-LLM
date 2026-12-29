# A budget divided evenly

`shared_count guesses budget fresh` allows each question `guesses`, but at most `budget` divided by the number of questions in the list. So a longer list shrinks the shares, and with more questions than `budget` nobody guesses. What one doesn't use goes to nobody. Hit rates don't matter, and a question near its end is allowed as much. One with over `fresh` tokens to compute gets none.
