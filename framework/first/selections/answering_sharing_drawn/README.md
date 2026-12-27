# answering_sharing_drawn

**[`answering_sharing_ahead`](../answering_sharing_ahead) for a callable that has a drafter of its own.** Such a callable guesses and checks by itself and hands out the tokens as `draw`. Then a guess of the engine's only gets in the way: a reply with one sits out the next call until it is checked.

So the engine guesses nothing here (`fixed_count` at 0). Every reply goes ahead in every call, by as many tokens as the callable offers to draw. All else is as on the other page.

With a callable that draws nothing, a reply gets one token a call. Take `answering_sharing_ahead` there.

It has not served a real model yet.

**With open numbers** four stay as they are, named in the file `closed`. The engine never guesses, so `fixed_count` stays at 0. And `gives_way.long` has to equal `counted_within.most`: a text gives way only as far as guesses reach.
