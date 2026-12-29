# Several prompts at once on another port

`prefilling_many ground router most tokens back` is `prefilling` with several prompts in a call to the other port: up to `most` or its sequences, and `tokens` in all, though the first goes at any length. Higher numbers need fewer calls, but every prompt waits for its whole call. Without an untrusted port that lists the first port's first store it does nothing; without a keeper around it prompts are computed twice.

## Its places

`prefilling_many.router` says for each new question, once, whether another port reads its prompt first: 0 is straight to the back, any other answer that port. Place 0 is always shown empty, with 0 sequences, however busy the back is. Place 1 has as many as a call may take there, `running` those in the call, `waiting` the next, `queued` the tokens of both. All else is 0, so the least load is always the back.
