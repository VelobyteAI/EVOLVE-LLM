# A back for sequences that share memory

It's for a card whose memory is one pool, when many texts should run at once and most of them are far shorter than the model's full length. It isn't the fast one: it has one call out at a time, makes no guesses, and a question never starts from another question's text. It goes when `running_ahead` can share memory too.

It's the first back that meets the [statement for shared memory](../shared_memory/README.md), and shows that it can be met.

* **Who runs:** the questions in order of arrival, as long as all their texts fit after the call. The first that doesn't fit waits, and so do all behind it. The oldest is counted with all that it may still say, and is in every call.
* **Who gives way:** a question that has begun and no longer fits waits like the others. Its text stays while there's room. If the room is needed, the text is given back and computed again later.
* **What stays:** the texts of finished questions, while there's room. A later question goes on from one if its text begins with all of it, for example the next turn of a chat.

`Example` runs through it: three questions run where one would fit at full length, the youngest gives way and is computed again, and all three finish.

The program is `pooled_open`. It takes what every port tells and the `Memory` of the first port, and is proved to do exactly what `pooled` defines. `pooled_does` says that every question gets its answer. It asks for a first port that shares, with room for one text of full length, and for no other port that's trusted.

`Case` applies this to the small case of the statement, with one port and with a second one that has told nothing.

`pooled_answers_any_model` says a little more than the statement asks: the back also answers for a model whose answers lie outside the vocabulary.
