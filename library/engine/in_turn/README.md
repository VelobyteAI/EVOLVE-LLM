# Two readers in turn

`in_turn first second judge` is a [`Reader`](../conversing/README.md#the-reader) made of two. The second is asked only where the first refuses.

| The first | The second | What counts |
| --- | --- | --- |
| waits | isn't asked | it waits |
| wants a reply | isn't asked | what the first wants, with its notes |
| answers at once | wants a reply | what the second wants, with its notes |
| answers at once | answers at once | the second's answer if `judge` blames the request, else the first's |
| answers at once | waits | the first's answer |

"Answers at once" is not only a refusal: `GET /health` is one, too. So the second reader has to refuse what isn't its own.

**Nothing changes for a request that the first one accepts**, whatever the second is. If both keep `Reads`, so does the pair: `in_turn_reads` in [`Joining`](specs/Joining.antt).

A judge implements [`Blames`](src/lib.rt). It sees the client's number and the raw request. `never` always leaves the word to the first.
