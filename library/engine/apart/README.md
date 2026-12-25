# Clients whose texts stay apart

An engine keeps the texts it has computed, and a new question that begins like one of them continues from there. That is fast, and it lets one client find out what another has written: whoever sends the right beginning gets an answer sooner. This package says what an engine has to do so that this can't happen between clients with different **labels**.

**What stays visible, whatever the engine does:** that others are there at all. Their load makes everybody wait. How long their texts are, how much those share among themselves and how long the guesses for them are, decides how much room is left in a call and whose sequence is given up. **So a length can itself carry news of others:** a guess cut short to make room for theirs tells that they are there. For people who mustn't know of each other at all, labels aren't enough. And if [the callable](../../../framework/vendor/CALLABLE.md) shares computed texts between sequences by itself, nothing here helps: this package speaks of what the engine asks for, not of what the callable does.

This is a statement about a back, with its lemmas. The first engine part that meets it is [`labelled`](../labelled). [`converses_apart`](../converses_apart) makes the same promise for a whole chat engine, and shows with two messages of Ann and Bob what goes wrong without it.

## What a label is

A client sends `"cache_salt": "some text"` with a request, if the callable's [menu](../../../framework/menu) lists the setting.

**The menu has to give `cache_salt` the state `"apart"`.** Otherwise the worker doesn't start. It also doesn't start if the problem's engines don't promise to keep such texts apart, and none does yet.

| The request | Its label | Shares computed texts with |
| --- | --- | --- |
| has a `cache_salt` | that text, exactly as it was written | the same text |
| has none | the common one | every other request without one |
| has settings that can't be read | none | nobody, not even itself |

Because a question whose settings can't be read doesn't share even with itself, it can't go ahead of its own answer or be computed in pieces: it's sent whole each time.

The front refuses a `cache_salt` that isn't a text. Two ways to write the same text, one of them with an escape, are two labels.

## What is promised

`Always_backs_apart dialect ground label back` holds for every model and over the whole course of a run. If a port takes names for tokens to come (`later`), it assumes that the model's answers lie in the vocabulary, as [`Always_backs_within`](../contract) does. `label` is the place of the setting in the menu.

1. **The back answers every question**, as [`contract`](../contract) asks of any back.
2. **A query continues only from work with its own label.**
3. **A message has no notes.** So labels and stores exclude each other for now: the engine can't see what a store still holds from whom.
4. **A query's settings and its text come from the same request**, and the reply in it is one that the model may give. Without this a back could send one client's text under another's label.
5. **The words of a guess come from the question's own text.** There is one rule, fixed before the run and for every model. A guess is that rule's answer to the question's text so far, for some number of tokens up to the context, or there is none. How long a guess is depends on the room, and so on others.

Every back that meets this is also a back in the sense of `Always_backs_within` (`apart_backs`). And every such back meets the statement as long as nobody has a label (`every_back`).

## The place of the label

The theorem holds for any number as `label`, but it only means what it should if the number is right. With the place of another setting, clients would be kept apart by their temperature, and with a place the menu doesn't have, nobody would be kept apart. So a problem that promises separate clients has to take the place from the menu and assume that the entry is there. [`label_place`](../label_place) has both: the premise `Has_label`, with a program that checks it, and the place itself.

**Today no problem file asks for labels.** So nobody can select a back for this promise yet.

## For whoever writes a back

[`Fitting`](specs/Fitting.antt) has the theorem that carries the second promise: note for each sequence the label of the question that went in last, and keep something from it only for the same label. It holds for any message, so also for a back with several calls in flight.

[The examples](specs/Examples.antt) compute what the front writes for a `cache_salt`, what label that gives, and who may continue from whom.
