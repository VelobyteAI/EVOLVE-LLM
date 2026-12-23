# Notes of a question

A question from a front to a back can carry [notes](../contract/README.md), which are words that claim nothing. This package says how they are written.

Each note is its kind, the number of its words, and the words. So a reader can pass over kinds it doesn't know. That differs from the [notes to a port](../notes), which have no such number: there a reader stops at the first kind it doesn't know.

| Kind | Words | It says |
| --- | --- | --- |
| 1 | a number | the rank of the question. Higher goes first. |

`find kind notes` has three results: `Missing`, `Here` with the words, and `Broken` if the notes break off before that can be told. What `Broken` means is up to whoever reads it. For a rank it counts as missing.

Nothing that a client relies on for safety belongs here, because every receiver may ignore a note.
