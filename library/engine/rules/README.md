# What an engine owes a client

An engine is right if everything it tells a client follows from answers that something in its history justifies. This package says that once, for any kind of question. Today's chat is one instance.

| Name | Meaning |
| --- | --- |
| [`Kind`](specs/Tree.antt) | A kind of question: its answers, which of them may still come, what in the history justifies one, and which other clients that rests on |
| [`Rule`](specs/Tree.antt) | What a client is owed: `ends bytes`, or `asks question (answer → rule)` |
| [`Side`](specs/Right.antt) | The client's side: a kind, when a request is whole, and the rule for a request |
| [`Right`](specs/Right.antt) | Every client has a story of justified answers that leads down its rule. What it was told starts every ending still possible. It is closed with exactly one ending, unless it left or never finished its request. |
| [`Serves_right`](specs/Right.antt) | An engine that is always `Right`, behaves towards its ports, and closes every whole request in the end |

**Who checks what.** A new `Side` is a new promise to clients, so a person reviews it. A new front or back under a `Side` that is already there makes no new promise, and merges by machine.

## A rule

This one streams ten tokens after whatever the client sent ([`Example`](specs/Example.antt)):

```
plain zero _ = ends []
plain (suc n) text = asks (record { settings = []; text = text }) (λ a. elim a [
    | none ↦ ends []
    | some y ↦ says (following p) (write y) (plain n (text ++ [ y ])) ])
```

`none` means that the ports failed. `says w r` is the rule `r` with `w` before all its endings, so an engine may send `w` at once (`sent_at_once`). [`several`](specs/Saying.antt) interleaves any number of replies in one stream: it asks the engine which reply comes next, then asks for its token.

## A kind

Kinds are values. A package can bring its own, and `beside` joins two into one. [`Kinds`](specs/Kinds.antt) has these:

| Kind | Asks | Justified by |
| --- | --- | --- |
| `following` | which token follows a text under some settings | a trusted port's answer; for `none`, a failed call or the loss of every trusted port |
| `room` | whether the request is let in | nothing for yes; for no, a full house when the request arrived |
| `choosing` | what the engine chooses, such as which reply comes next | nothing |
| `excerpt` | what was shown before a break | any start of an allowed reply. It is there for today's chat only. A new rule should break off with what its own path has collected. |

`sent_so_far` in [`Example`](specs/Example.antt) is a small kind of another package's making: what has this client sent? Its witness is a start of the history. So input that arrives while a reply is running needs no place of its own: the rule asks for it.

A kind proves one law, `lasting`. Take two histories that are alike once the items of some clients are removed, where the second may also go on longer. An answer justified in the first is justified in the second, as long as its own client and those it `leans` on were not removed.

## Late refusals and readers

* The answer to "is there room?" belongs to the story, which is chosen for each history anew. So a front needn't decide on arrival. A gate that gives up a client must not choose one that another refusal leans on. Those were all present when the refused request arrived (`present`).
* For a new front, reading a request belongs in the `Side`: `whole` and `rule` read the bytes as they came. For a front that exists, a kind could be pulled back along a reader that translates each client's messages separately. That isn't proved here.

## Today's engines

`right_before`: every engine that meets [`contract.Always_serves`](../contract) is right for [`today`](specs/Chat.antt), today's chat as a rule. So nothing that is merged has to change.

## What it doesn't say

* How often an answer comes. A rule says which replies are justified, not how they are distributed.
* That an engine waits for its ports. If a model has only one right answer, an engine may send it before a port has said it. It can't finish a reply that way: every token of a finished reply is justified.
