# What the contract leaves open

## The distribution of replies

`Rule` says that a reply is explained by some choices, each allowed after its history. It does not say how often each reply comes, and no law about one run can. Rejection sampling, for example, keeps the distribution but gives another token for the same seed.

A law about it would range over the randomness that a site supplies:

* The site gives an engine a source `w` drawn from a known distribution, as messages or as `Place.seed`.
* The model gives a distribution `p settings history` instead of the relation `may`, and `may` is its support.
* For every environment that does not depend on `w`, the replies, as a function of `w`, are distributed as if each token were drawn from `p` after its own history. Replies to different requests are jointly independent, unless they are given the same seed.

That compares whole families of runs, so it would be a second promise beside `Serves` and not a clause of it. For this, `may` has to stay a relation on settings and history alone, `seed` has to stay the site's to choose, and `Component` has to stay a function of its events, so that all randomness enters through them.

## What a part may say about time

`split_serves` and `nested_meets` give the full `Serves`, because `Front`, `Back` and `Middle` each promise an end: every client is closed once its questions are, and every question is closed once the part's models settle and its helpers answer. `Private.closes` says what closes a question. The contracts bound nothing: they say that an end comes, not when.

## What a part may say about a failure

A letter can claim that a token follows (`follows`), that every trusted model is lost (`silent`), or that one question failed (`broke`). A back that says `broke` must show a call that was unanswered after the question came and that failed later, on the text the claim names. The client is then excused only at the position the claim names. `Told_broken` is that excuse.

## What a planner may do

`typing_serves` holds for every `Planner`: at each call it may resume any answered operation whose text begins the text wanted, and may ask for any number of tokens up to those still owed. `longest` with `drafts` is one choice, there to show that the type has members that share. The front cannot see which planner runs. Four things are not in the example: calling for more tokens than are owed, several calls at once for one question, forgetting operations, and sampling settings other than the empty ones.

## The prefix store

The back of the first engine meets `Stores`, but it never measures: it answers questions and honours releases. A scheduler gives the store whole texts and tickets, never an operation or a model. The store may say how much of a text it holds, but that is a measure and not a claim: nothing true follows from it, and it may be wrong a moment later. Its tokens and failures carry the claims of `Streams`.

Open questions:

* A scheduler cannot choose between two copies on two models, since the contract hides that there are two.
* A scheduler cannot ask for a text to be kept. A request to keep would bind the store to a policy, or promise nothing.
* A measure is bounded by the length of the text and by nothing else, so a store that always answers 0 meets the contract.

## Clients that never finish a request

An engine may close a client whose request is still incomplete, once the clock has been read after the client's first bytes (`Served.expire`, `Overdue`). How long to wait is the engine's choice, and nothing obliges it to close such a client at all. The client gets no reply, only the close. A component never hears of a client that has sent nothing, so the connector must time those out.

The first engine in `framework/first` doesn't use this permission yet: a client that stops halfway holds its place until it leaves.

## Refusing for lack of room

`Served` lets an engine refuse a request when `Hall.capacity` others are being served. The first engine never refuses: it queues every question that it can read.

## From answered messages to prompt models

`Prompt` speaks of operations and a connector of messages. `Ticketed` closes the gap: a place says which ticket a message and its operations have, and that an answer settles every operation with its ticket. Then `prompt_when_answered` gives `Prompt` from `Replied`:

```text
Replied t: for every n and every message m said to a model k in t n, some later t l continues from that message
           and holds, after it, an answer from k with m's ticket or the end of k.
```

It also needs that the trace is `Orderly` and `Honest`, which `Serves` and the site already give, and that no two runs explain one trace differently (`Plain`). The first engine's place has all of this in `prompt_here`, so for that engine a connector has only `Replied` left. That still rests on the callable: nothing makes it answer.

## One call at a time

The first engine's `Place` reads an answer as the answer to the only operation that waits. An engine with several calls in flight needs a place that finds the operation by its ticket. `Asks` already names sequences by the desk, so only `Answers` would change.
