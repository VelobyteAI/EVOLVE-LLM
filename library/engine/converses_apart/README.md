# A chat whose clients stay apart

[`apart`](../apart) says what a back has to do so that a client with one label can't continue from the texts of another. This package says it for a whole chat engine, and shows how to get such an engine from a front and a back. Read [there](../apart) first what a label is and **what stays visible to others whatever the engine does**.

**No problem file asks for this yet**, and a worker whose menu has an `"apart"` setting still doesn't start.

## What is promised

`Keeps_labels dialect reader veils ground menu engine` holds for every model and over the whole course of a run.

**If the menu has no `"apart"` setting**, it is [`Always_converses`](../conversing), word for word.

**If it has one**, it is `Always_converses` and something about each message that the engine sends to a port. Read as a call, the message meets three things:

1. **A query continues only from work with its own label.**
2. **It has no notes to stores.**
3. **Each query comes from one request** that has arrived whole. It has that request's settings and its text, any reply in it is one the model may give, and the words of a guess come from that text and reply by one rule, fixed before the run.

`keeps_labels_converses` gives `Always_converses` back, so whoever has this promise loses nothing of the other.

The promise speaks of requests and calls, not of a front or a back. An engine built in one piece can meet it, too.

## What goes wrong without it

Two messages, computed in [`Counter`](specs/Counter.antt). `cache_salt` is the setting at place 1 of the menu.

| | Goes into sequence | Keeps | Then reads | Label |
| --- | --- | --- | --- | --- |
| Ann's | 0 | nothing | token 11 | Ann's |
| Bob's | 1 | one token of sequence 0 | token 12 | Bob's |

Bob's text begins like Ann's, so the engine takes that beginning from her sequence. Both messages are calls that a port takes today, and Bob's answer is right. But it comes sooner because Ann has sent the same beginning before, and so Bob learns something about her text. `going_on_from_anothers_breaks_it` proves that a run with these two messages doesn't keep the promise.

## An engine from two halves

`halves_keep_labels` needs

* **a front that hosts**, as [`Always_hosts`](../hosting) says, and that **writes only for requests**: each question that it hands to the back comes from a request that has arrived whole, with its settings and its text (`Always_writes_for_requests`). `hosting_writes_for_requests` proves this for [`hosting`](../hosting), with any veils that `hosting` itself is proved for.
* **a back that meets `Always_backs_apart`**
* **the right place of the label**: `Label_at menu label`, which [`label_place`](../label_place) gets from the menu

The back alone isn't enough. It knows the settings only from what the front hands it, so a front could give it Bob's text under Ann's label.

[`Witness`](specs/Witness.antt) puts `hosting` and [`labelled`](../labelled) together for a menu with the one entry `cache_salt`, so all the premises can hold at once.

## What it leaves out

* **Stores.** An engine can't see whose text a store still holds.
* **It has no program of its own, and nothing has run with it.**
* **A menu with two `"apart"` settings.** The promise then speaks only of the first. `Has_label` in [`label_place`](../label_place) rules such a menu out.
