# A back for sequences that share memory

It's for a card whose memory is one pool, when many texts should run at once and most of them are far shorter than the model's full length. It isn't the fast one: it has one call out at a time, makes no guesses, and a question never starts from another question's text. It goes when `running_ahead` can share memory too.

It's the first back that meets the [statement for shared memory](../shared_memory/README.md), and shows that it can be met.

`pooled` lets as many questions run as fit in the shared memory with their texts so far, in order of arrival. Many run at once, but when the texts grow too long together, the younger ones stop, may lose what was computed and wait for older ones. It is `pooled_by` with a part that lets everybody in.

`pooled_by part` is `pooled` with a `part` that may hold questions back: the first that it gives 0 waits, with all behind it, and how high any other number is doesn't matter. The oldest always goes, and the others still have to fit now. A strict part such as `whole_replies` spares replies from standing still, but fewer run at once.

* **Who runs:** the questions in order of arrival, as long as all their texts fit after the call and [a part](../letting_in/package.evolve) lets them in. The first that doesn't come in waits, and so do all behind it. The oldest is counted with all that it may still say, and is in every call, whatever the part says.
* **Who gives way:** a question that has begun and no longer comes in waits like the others. Its text stays while there's room. If the room is needed, the text is given back and computed again later.
* **What stays:** the texts of finished questions, while there's room. A later question goes on from one if its text begins with all of it, for example the next turn of a chat.

## Who may come in

The part sees the questions in order, with what each takes now, what of it stands in a sequence already and what it may still say. It can only hold back, so the proof holds for every part. Which one to take is a choice:

* **Everybody who fits now** (`pooled`): many run at once. When their texts grow and the memory is full, the younger ones stop until older ones are done. A reply can then stand still for a long time.
* **Only those whose whole reply fits** (`pooled_by` with [`whole_replies`](../whole_replies/package.evolve)): whoever has begun doesn't stop for want of memory. `whole_replies_keeps_going` proves it of the part. It holds because questions keep their order of arrival here, so those who have begun stand in front of the new ones. An engine with another order has to see to that itself. New questions wait longer instead, and few run at once if clients ask for far more tokens than they use.
* **Something between:** [`room_kept`](../room_kept/package.evolve) with a number below 100, the share of the reply that's kept free. **Don't take it at 100:** there `whole_replies` does the same without the fault below.

`Example` runs through it: three questions run where one would fit at full length, the youngest gives way and is computed again, and all three finish.

The program is `pooled_by_open`. It takes what every port tells, the `Memory` of the first port and the part, and is proved to do exactly what `pooled_by` defines. `pooled_open` is the same with a part that lets everybody in. `pooled_by_does` and `pooled_does` say that every question gets its answer. They ask for a first port that shares, with room for one text of full length, and for no other port that's trusted.

`Case` applies this to the small case of the statement, with one port and with a second one that has told nothing.

`pooled_answers_any_model` says a little more than the statement asks: the back also answers for a model whose answers lie outside the vocabulary.

## What `never_stops` doesn't cover

It starts from questions that all fit with their whole replies, and from new ones whose text isn't in a sequence yet. There are three ways around that. The [guard](../guard_play) shows the first one. The other two were found by reading:

* **The same prompt twice.** `room_kept` takes a question for begun if at most one token of its text is missing in a sequence. A second question with the same prompt looks like that if it is already waiting when the first one's has just been computed. It comes in without room for its reply being checked, and later a reply that has begun can stand still for a long time. `whole_replies` doesn't look at what is stored, so it has no such exception.
* **An oldest question that comes in whatever the part says.** Here it finds nobody begun behind it, because questions keep their order of arrival. In an engine with another order it can take the room that others count on.
* **A question read in pieces.** After its first piece it doesn't count as begun, though its text takes memory already. This back sends no pieces. In one that does, such a question may stop halfway with a number below 100, or if the order changes.

Nobody loses a reply by this. It only waits longer.

## Its places

`pooled_by.part` may hold questions back: the first, counted by arrival, that it gives 0 waits, with all behind it, also replies that have begun; any other number lets it in. It is asked before each call about at most as many questions as there are sequences. The oldest goes anyway, the others must also fit in memory now. `cached` counts only a sequence whose whole text the question begins with; `left` is the limit.
