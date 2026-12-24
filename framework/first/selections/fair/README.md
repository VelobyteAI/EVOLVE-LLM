# fair

**A few people send long documents to a busy server where most questions are short, and the documents wait and wait.** There are more open questions than sequences.

## What it does differently

One word in the engine of [`welcoming-log`](../../welcoming-log), beside which this page compares it: the rule for who gets a sequence next.

That engine lets the question with the fewest tokens to compute go first. That serves the most questions soonest, but a long one waits until it is the oldest, however many short ones come after it. In `fair` the wait counts too: a question's rank is its tokens to compute divided by how long it has waited, so a long one moves up until its turn comes. Everything else is the same.

## What to look at

| `measure` prints | Expect |
| --- | --- |
| `slowest_first`, the longest wait for a first piece of text | shorter, since that's usually a long question |
| `first`, the wait in the middle | possibly longer, because short questions wait for long ones |

With as many sequences as open questions, both engines do the same.

## What it doesn't do

* It doesn't put a long question first. It only lets it move up.
* It doesn't shorten the pauses within a reply. [`smooth`](../smooth) is for that, and it lets questions in by order of arrival.
* If short questions matter most, keep the engine it is compared with.
