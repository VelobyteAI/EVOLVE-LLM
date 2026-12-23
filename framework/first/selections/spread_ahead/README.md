# spread_ahead

**You have several cards with the same model, and more people ask at once than one card can serve.**

## What it does differently

It serves several callables, one for each card, and shares the requests out among them. The default serves one.

Each callable gets an engine of its own, with the same settings as [`running_ahead`](../running_ahead): it sends the next call while the last one is still being computed, guesses where the text repeats itself, and cuts long prompts. A request goes to the callable with the least to do. A request that still waits there counts more than one that runs. If another callable than the first is lost, the others take over its open requests.

What each callable needs is the same as for `running_ahead`: names for tokens to come (`later`), and calls that overlap. It also needs a sequence for every client. [More than one callable](../../README.md#more-than-one-callable) says how to list them in the run configuration.

It is built for the problem [`spreading`](../../README.md#more-than-one-callable), which promises the same as [`conversing`](../../README.md#an-engine-for-chat-behind-veils).

**Known fault:** with more open requests than sequences, a reply can stand still for a noticeable time while others go on, as in [`running_ahead`](../running_ahead/README.md#what-it-does-differently). This is being mended.

## What to look at

| `measure` prints | Expect |
| --- | --- |
| `wall`, the time for the whole load | shorter than with one card, if the load fills more than one |
| `slowest_first`, the longest wait for a first piece of text | shorter, for the same reason |

With a small load it is no faster than `running_ahead` on one card.

## What it doesn't do

* It doesn't use several cards for one reply. Each reply is computed on one card.
* It doesn't move a text from one card to another.
* It goes by load alone: a request may go to a card that hasn't computed the beginning of its text, though another one has.
* If the first callable is lost for good, the replies under way are still finished, then the server stops. New requests wait meanwhile, and their connections break when it does. [The table under "More than one callable"](../../README.md#more-than-one-callable) says what clients see in each case.
* It has not served a model yet.
