# Copy after the longest match in any text

`deep_order_corpus` looks for the longest match, up to `so` tokens, in all sequences, questions and `md` kept texts. Others must match over `sb` tokens longer than the own one; among them more text to copy, up to `mc`, wins a tie. From `tr` on a match fills the allowance, below it gives `st` times its length. `nb` favours recent own places, up to `sb`.

## Its numbers

`deep_order_corpus.mo` is how many tokens at the end of the question's text have to agree with a place before the tokens behind that place are guessed. A lower value guesses more often, and is wrong more often.

`deep_order_corpus.nw` is how many tokens before the end of the question's own text a place may lie and still count as `nb` tokens longer. A higher value favours more places. With `nb` 0 it does nothing.

`deep_order_corpus.win` is how many tokens at the end of each text are searched, and how many of a kept text are kept. A higher value finds more and makes each guess take longer.
