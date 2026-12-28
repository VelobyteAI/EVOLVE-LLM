# field_parts

Readers for a few fields of a chat request each, and a way to join two of them into one.

A [`Part`](src/lib.rt) says which fields it takes and reads only those. It gives a share of the answer: the prompt, the stop texts, whether reasoning is shown, or none of these. If a value isn't served, it also gives a fault with the field's name and a reason. It never writes the error itself.

`both` joins two parts:

* It takes the fields of both. If two parts take the same field, both see its value.
* Each of the three places in the answer is filled by one of the two at most. `both_open` asks for that, place by place, and EVOLVE computes it from `fills`. `both_honest` says that a part leaves the places empty that it doesn't claim to fill, if its halves do.
* If both find a fault, the first one's is told. So the order decides which of two errors a client sees, and nothing else.

`found` looks a field up and says whether it is missing, there once or there twice.

To read a further field, write a part for it and join it. [`asking_parts`](../asking_parts) has four examples.
