# Two halves, each with its own call

`two_calls first second` splits the sequences into two halves with a call each, so that two can be out at once, and takes an adviser for each half, which sees only that half. A new question joins the half with fewer questions and never changes, so one half may be crowded while the other has room. Prompts go whole and there are no guesses; with one sequence `second` is never asked.
