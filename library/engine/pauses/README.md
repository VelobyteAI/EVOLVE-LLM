# `pauses`

**What it doesn't say:**

* **Nothing after a failed call.** If a reply's own entry fails, there is no promise until its next token. When a whole call fails, that's everybody in it.
* **Nothing about time.** It counts calls. A call with long prompts takes longer than one with single tokens, and if the server stands still as a whole, there is nothing to count.
* **Nothing about when the client can read it.** It speaks of tokens that the back hands on. The front can hold letters back: while a stop text might be coming, while a character isn't whole, or while the model is thinking. So a token from every second call isn't a letter from every second call. No bound is proved for how many calls or tokens that can last. Only for stop texts there's a rule how many bytes are held back: [`stop_texts`](../stop_texts) compares two.
* **Nothing for a question that hasn't begun.** The count starts with a reply's first token.
* **Calls have to come back in the order in which they were sent, and that is taken from the callable on trust.** No proof says so, and [the page for callables](../../../framework/vendor/CALLABLE.md) doesn't ask for it. With a callable that hands calls back in another order, the statement is silent.

**What it is:** a statement about any back, `Keeps_answering dialect ground most back`: a running reply gets a token from at least every `most`th call that lands. With `2`, at most one call in a row passes it by.

This package only states it. [`goes_next`](../goes_next) proves it for [`running_ahead`](../running_ahead), if [everybody fits into a call](../everybody_fits).

## No excuse with somebody else's failure

A reply's own failure stops the count, so it has to be certain whose failure it was. An engine says beforehand which entry of which call is the reply's. `Names_well` demands that the entry really is: it holds the reply's text up to there and the guess that it carries, it has the reply's settings, and it wants the right number of answers.

* A call in which the engine names no entry for the reply counts.
* A call in which only others fail counts.
* A call that was already out when the reply got its last token counts, too.

Two limits:

* Two questions with the very same text and settings can't be told apart by this. An engine might name the twin's entry.
* If the named entry rests on one that has already failed, no text is right or wrong for it. The demands on settings and answers stay.

## Room for the next of its kind

`Stretch` is a silent stretch of a run. It takes two things as arguments: what it begins with, and what has to hold at every step of it. `Keeps_answering` begins with a token and asks that the reply's own entry is answered.

A bound for the time after a failed call would begin with the failure and ask that no other follows. `Fewer_than` says that such a stretch is shorter than a number. So that statement can stand in a package of its own, and nothing here has to change. It isn't stated or proved yet.

Every step of a stretch has to be one that may happen in the given world. That leaves out nothing: `each_step_may_come` proves it for every stretch of a lawful run.
