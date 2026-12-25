# The same question asked twice

Ten people send the same long prompt within a second. `repeats_wait share` lets the first one read it and holds the others back until a sequence holds `share` tokens of their text. Then they start from there.

Two questions are the same to it if their first `share` tokens are. It compares each question once, when it first sees it, and remembers which kind it is.

* **It doesn't look at settings.** Whether a stored text may be used under other settings is the engine's business.
* **A short text never counts as the same** as another one if it has fewer than `share` tokens.
* **It holds nobody for good by itself, and it doesn't promise that either.** The [floors](../floors_case) see to the oldest question.
