# `countable_memory`

**What it is:** a memory that an engine can count with, made out of the one that the callable told.

Some engines add up what all texts take, in numbers that end somewhere. `countable ground memory` never holds more than such numbers can carry. For any real callable it's the memory itself.

* **Too large to count:** the engine is told of less. It's only more careful then.
* **Pieces longer than the longest text:** every text takes one piece, whatever its length. The engine is told of room for a single text, and works one at a time. No callable we know hands its memory out like that.

**Why that's allowed:** whatever fits into the smaller memory fits into the real one. `counts_for_real` says it for whole engines: one that keeps the rules of shared memory in `countable ground memory` keeps them in `memory`. So a problem needn't assume anything about the size.

**With [`running_ahead`](../running_ahead):** `sharing_counts_for_real` says it for `sharing_by`. Give the thinker `countable ground memory`, and the engine keeps its promise for `memory`.

**What it doesn't say:** nothing about how fast such an engine is.
