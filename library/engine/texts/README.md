# A text that several can hold

Take `Text` where more than one holder needs the same tokens, for instance two rounds of one reply that's still running. To every statement it's the plain list of its tokens. How it's held is this package's own business and may change, so rely only on what follows.

## What you can ask, and what it costs

| | Answer | Cost |
| --- | --- | --- |
| `text_of(words)` | a text made from a list | next to nothing, the list is moved in |
| `len()` | how many tokens? | next to nothing |
| `at(place)` | which token is there, if any? | reads one token, but looks for its place first. After very many pushes that takes a little longer |
| `share()` | the same text for a second holder | next to nothing, however long the text is: only a short end is copied |
| `push(word)` | the text with one token more. Other holders keep theirs as it was | mostly just the token. Now and then the end is put away. If somebody else holds the text, the list of what was put away is copied then, but never the tokens in it |
| `first(count)` | the first tokens, or all if there are fewer | hands out a copy, so ask for as little as you need |
| `last(count)` | the last tokens, or all if there are fewer | hands out a copy, so ask for as little as you need |
| `cut(count)` | a new text with only the first tokens. This one stays as it is | next to nothing if the cut falls into the short end: only that is copied. Otherwise it shares every part it keeps whole, and copies the one the cut goes through. For a prompt that came in one piece that is all that is kept of it |
| `alike(other)` | how many tokens from the start are the same? | reads only what comes behind the part both hold in common, up to the first difference |

## Where it's no better than a list

Two texts that were built apart have nothing in common to skip, even if their tokens are equal. `alike` reads them token by token. If you can, `share` one text and go on from there.

## What isn't there yet

* **Letting go at once.** While others hold a text, letting go of it costs next to nothing. The last holder visits every part that was put away and frees it. It doesn't read the tokens. This comes from reading the code, it wasn't timed.
