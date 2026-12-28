# spread_by_text

**You have two or more equal cards with the same model, and people come back with a second and a third question, or all your requests begin with the same long system prompt.**

## What it does differently

Like [`spread_ahead`](../spread_ahead) it serves one callable for each card and shares the requests out among them. `spread_ahead` looks only at how many requests are open. This one also looks at who holds the beginning of the text, because a card that doesn't hold it has to read it anew.

Each card has a price: the tokens it would have to read, and 512 more for every request that is open there. The cheapest card gets the request ([`home_or_free`](../../../../library/engine/home_or_free)). So a talk goes back to its card, unless that one has more requests open than reading the text elsewhere would cost.

**When a shared beginning spills over.** All who begin with the same long system prompt go to one card first. A second one gets its first request once about as many requests more are open on the first as the prompt has tokens, divided by 512. With 1,500 tokens that's three, with 3,500 seven. From then on both hold it, and the requests are shared out evenly. If your system prompt is far longer, take a larger number, or one card has to work alone for long.

Each card runs [the default's back](../../../../library/engine/live_back).

## What it was tried with

**With a real model:** two copies of a small one, Qwen3-0.6B, on one card, in two plays. Every reply was the same as with one talk at a time.

* **Talks with pauses and a shared beginning:** it read clearly fewer tokens than `spread_ahead`'s rule, in one play with each.
* **Talks that ask on at once:** it read hardly fewer. The card such a talk came from is usually the emptier one then, so `spread_ahead`'s rule brings it home too.

So it helps people, who pause between their questions, and not a program that asks on at once.

**With made-up models:** two of them in processes of their own, and twenty talks of six turns with pauses.

* Later turns went back to their card far more often than with the default's rule for several cards, [`least_loaded`](../../../../library/engine/least_loaded), and fewer tokens were read. This showed most with a long beginning that everybody shares.
* With one card half as fast as the other it did no worse. **With cards of very different speed, take `spread_ahead`:** this rule counts requests and doesn't see that a card is slow, so talks stay on the slow one.
* When a card was lost, the other one took over its talks, and every reply was the same.

**Whether it saves time, nobody has measured.** Nobody has compared the 512 with other numbers on a real model either. The larger the model, the more it should bring, since reading takes longer.

## What to look at

| `measure` prints | Expect |
| --- | --- |
| `wall`, the time for the whole load | shorter than with `spread_ahead`, if texts share long beginnings |
| `slowest_first`, the longest wait for a first piece of text | shorter, for the same reason |

[`measure`](../../../../measure) sends no talks of several turns. Send your own to see what they gain.

## Another number

The 512 in the [back](back) goes from 0 to 1,048,576. A smaller one keeps talks at home more firmly, and a shared beginning longer on one card. A larger one spreads sooner, until only the number of requests counts. An engine for several cards can't take its numbers at the start yet, so every value is a build of its own.

**Why not [`prefix_first`](../../../../library/engine/prefix_first)?** That is the rule one would think of first. It lets a talk go only when requests wait at its card for a sequence. Here every card has a sequence for every client, so none ever waits, and a talk would never leave, however busy its card is.

## What it doesn't do

* It doesn't move a text from one card to another.
* It knows what it has sent to a card, and not what the card still keeps. If a card has given a text away since, it is read anew there.
* If a callable is lost for good, the others take over its replies. When none is left, the server ends. [The table under "More than one callable"](../../README.md#more-than-one-callable) says what clients see.
* It hasn't been tried with a model on two cards yet.
