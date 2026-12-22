# The contract of an engine

An engine is a component. It has a state that nobody else sees, and at each step it takes one event from a port and answers with acts on ports. Clients, model callables and other machines are all ports. The contract speaks of the messages and never of the inside, so how an engine is divided, what it stores and how it schedules are for whoever builds it.

The present worker is proved against [the older law](specs/Service.antt), not against this contract. The first engine for this contract is being written.

## Read these first

| File | Says |
| --- | --- |
| [Component](specs/Component.antt) | What a component is, and what it means to meet a promise under an assumption |
| [Work](specs/Work.antt), [Truth](specs/Truth.antt), [Conversation](specs/Conversation.antt) | What may be asked of a model, with many calls in flight, and what counts as a true answer |
| [Serving](specs/Serving.antt) | `Serves`: what a whole engine owes |
| [Private](specs/Private.antt) | What the client half and the model half of a divided engine owe each other |
| [Locally](specs/Locally.antt) | The same obligations as invariants over a component's own state, which is how to prove one |
| [Stores](specs/Stores.antt) | A draft contract for a prefix store as a part of its own |
| [OPEN.md](OPEN.md) | What the contract doesn't say yet |

## What a client is promised

* Every token of a reply was answered by a trusted model, before it was sent, for exactly this request's text up to that token and under its settings. Another client's request can have caused the call, but can't change the text.
* What is sent always begins a legal reply. Stopping, limits and rendering follow the talker.
* A complete request gets an end, as long as time passes and the models answer or are reported lost.
* An error is excused only by a full engine, a call that failed on the request's own text, or the loss of every trusted model.

## What is proved about dividing an engine

| Theorem | Says |
| --- | --- |
| `compose` in [Compose](specs/Compose.antt) | Parts that meet fitting contracts, joined, meet the outer one. Any part can be exchanged for another that meets the same contract. |
| `split_serves` in [Split](specs/Split.antt) | Any client half and any model half serve together |
| `nested_meets` in [Nest](specs/Nest.antt) | A model half can hold models and consult another half |
| `cluster_serves` in [Clustered](specs/Clustered.antt) | Two models with any routing preference, one of which may be lost |
| `streaming_serves` in [Streaming](specs/Streaming.antt) | Replies of many tokens, sent as they come, over a half that resumes the longest prefix it knows from any client |

[Forgetful](specs/Forgetful.antt) and [Inventing](specs/Inventing.antt) hold engines that break the contract, with proofs that they do.

## What it doesn't promise

It bounds no time. It says nothing about speed, fairness or how often a sampled reply comes. It doesn't hide that another client sent the same text, which response times can reveal. A token that a model answered isn't thereby likely or good.

## What to criticize

The definitions, since a proof can't tell whether they are the right ones. Above all: an optimization of vLLM or SGLang that keeps replies legal and that these contracts would forbid, or an obligation that real code couldn't meet.
