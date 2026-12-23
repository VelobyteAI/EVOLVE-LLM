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

`typing_serves` holds for every `Planner`: at each call it may resume any answered operation whose text begins the text wanted, and may ask for any number of tokens up to those still owed. `longest` with `drafts` is one choice, there to show that the type has members that share. The front cannot see which planner runs. Four things are not in the example: calling for more tokens than are owed, several calls at once for one question, forgetting operations, and sampling settings.

## The prefix store

The back of the first engine meets `Stores`, but it never gives advice: it answers questions and honours releases. A scheduler gives the store whole texts and tickets, never an operation or a model. A question for no tokens asks for advice. The answer is any list of numbers, such as how much of the text is held or how busy the store is. The two sides agree on what they mean. It claims nothing (`advice_claims_nothing`), and it may be wrong a moment later. The store's tokens and failures carry the claims of `Streams`.

Open questions:

* A scheduler cannot choose between two copies on two models, since the contract hides that there are two.
* A scheduler cannot ask for a text to be kept. A request to keep would bind the store to a policy, or promise nothing.
* A store that always gives the same advice meets the contract. How good advice is can only be measured.

## Clients that never finish a request

An engine may close a client whose request is still incomplete, once the clock has been read after the client's first bytes (`Served.expire`, `Overdue`). How long to wait is the engine's choice, and nothing obliges it to close such a client at all. The client gets no reply, only the close. A component never hears of a client that has sent nothing, so the connector must time those out.

The first engine doesn't use this permission yet: a client that stops halfway holds its place until it leaves.

## Refusing for lack of room

A site says when it is full: `Hall.full` relates the requests being served to the one that arrives. It can count clients (`at_most`), or add up their texts and budgets. A refusal is still checked against the trace, because it must name distinct clients who are being served, with the requests they sent. A site that serves nobody may not refuse (`Hall.alone`). The first engine never refuses: it queues every question that it can read.

## A failure that passes

A model can say of a call that it failed, that it answered, or that it let the call go (`passing`). A call that was let go excuses nothing, and nothing may be built on it, so an engine has to ask again. That needs an assumption, or a model that always lets go would leave the engine owing an answer for ever. `Patience` says that no text is let go for ever: there is no endless chain of calls, each the first try at the same text and settings since the last was let go. Failures now and then, for ever, are allowed. `Prompt` includes it. `back_by_tries` is the rule for a back that asks again.

The interface of the callables has no word for it yet. The first engine's site reads an answer as `passing` if it has the wrong shape or a token outside the vocabulary. A callable that is out of memory for a moment can only say that it failed, which a trusted model must explain by a fault.

## Settings

`streams_in` and `stores_in` take a `Body`: how the settings and the text are read from a question. `framed` puts the settings before the text, and `bare` has none. The first engine uses `bare`, because its callable takes no settings and its talker refuses a request that has any.

## From answered messages to prompt models

`Prompt` speaks of operations and a connector of messages. `Ticketed` closes the gap: a place says which ticket a message and its operations have, and that an answer settles every operation with its ticket. Then `prompt_when_answered` gives `Prompt` from `Patience`, which stays an assumption about the models, and `Replied`:

```text
Replied t: for every n and every message m said to a model k in t n, some later t l continues from that message
           and holds, after it, an answer from k with m's ticket or the end of k.
```

It also needs that the trace is `Orderly` and `Honest`, which `Serves` and the site already give, and that no two runs explain one trace differently (`Plain`). The first engine's place has all of this in `prompt_here`, so for that engine a connector has only `Replied` to prove. That still rests on the callable: nothing makes it answer.

## Several calls at a time

A place may read several orders from one message, and nothing stops an engine from having several messages in flight. The first engine's [site](../site) offers both: a message is a ticket and any number of entries, and an answer gives a verdict for each entry of its ticket. A token may name an answer that is still to come, if the callable offers it.

[`pairs`](../pairs) shows that a back can use this. It sends the questions of two clients in one message, takes the two verdicts apart, asks again for what was let go, and meets `Back` (`pairs_meet`). It keeps to one message in flight, and its private port has one-token questions, not `Stores`.

## What EVOLVE cannot say yet

The contract that EVOLVE selects by speaks of models whose `legal` and `fault` are functions to `Bool` ([`Model`](../serving/specs/Lib.antt)). The law allows any predicate, but a statement about all of those is in `Type 1`, and a `Prop` of EVOLVE is in `Type 0`.

A front and a back are joined by the one letter format of `packing`. `split_serves` holds for any `Private`, but EVOLVE does not find a value that only the premises mention, so another format needs a joining package of its own.

## What Rattle cannot say yet

The invariant of a struct can't name what a trait states of its values. `ghost sound: { P-Prompting.holds how … }` in a `struct Front<P: Prompting>` is refused: "no module, record or data type `P-Prompting` is in scope" ([run 51261732604](https://github.com/VelobyteAI/EVOLVE-LLM/actions/runs/51261732604)). A function can name it. So [`front`](../front) offers its step as a function, `turn`, and each front with another tokenizer needs a struct of its own around it. Without the limit, one front could hold any tokenizer, as an argument that EVOLVE chooses.
