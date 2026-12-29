# A waiting room in front of a back

`waiting back order ahead every ground` stands around any back and lets in as many questions as the trusted ports have sequences, plus `ahead`. `order` says who goes in next, or that a place stays free. Once `every` have passed the oldest, the oldest goes in; 0 is strict order of arrival. A higher `ahead` gives the back more to choose from and `order` less say. Whoever is in stays in.

## What it keeps

* As many questions are open in the back as the trusted ports have seats, plus `ahead`. If a port is lost, its seats are lost too. At least one question may always be open.
* Everyone who waits gets a turn. That is proved for every rule, if the back answers what it is asked.
* After `every` questions have gone in ahead of the oldest, the oldest goes in next.

## What the rule sees

The rule gets a list of those who wait, the oldest first, and how many may still go in. For each question it sees

* its [notes](../question_notes),
* how many seconds it has waited. The host's clock counts whole seconds, and the count begins with the first tick after the question came.
* the length of its text and how many tokens it may still get.

It names a place in the list, or nobody. Nobody means that a place stays free for now. The room overrules it in two cases: if nothing is open, or if the oldest is due.

| Rule | Who goes in |
| --- | --- |
| [`by_arrival`](../by_arrival) | the oldest |
| [`by_rank usual reserved`](../by_rank) | the highest rank, and among equals the oldest. The last `reserved` places are only for ranks above `usual`. |

## Ranks

* A higher number goes first. A question without a rank has the rank `usual`. The values on offer have 1000 there, so background work can go below it and urgent work above.
* vLLM serves the lower number first, and SGLang by default the higher. Whatever reads a client's field has to translate.
* No front writes notes yet. Until one does, all have the same rank, and `by_rank` goes by arrival. Then set `reserved` to 0, or those places stay empty.

## What to choose

* **`every`** is the protection against misuse. A client that always claims the highest rank gets ahead of the oldest question at most `every` times in a row. `0` is strict order of arrival, whatever the rule says.
* **`reserved`** is no hard guarantee: once the oldest question is due, it takes a reserved place too.
* **`ahead`** is how many more questions the back may see than it has seats for. A back that orders its own questions, for example by what is stored, needs some to choose from. With `0` the rule here decides alone.

## What it doesn't do

* It takes nothing back. A question that is open stays open, so an urgent one waits for the next free place.
* It doesn't know what the back has stored.
* It doesn't know whether the back works on a question or puts it off. One that is put off, for example for a prompt longer than the back's budget for a call, holds its place all the same. So a back with such a budget needs some `ahead`. A back that cuts long prompts, such as `cut_guessing`, works on them at once if it has a sequence for every question it is given.
* It doesn't refuse anyone. [`waiting_limit`](../waiting_limit) does that in the front.

It has answered requests from more clients than there were seats, with clients leaving while they waited and while they were served, but without a real model. No question had a rank in that.
