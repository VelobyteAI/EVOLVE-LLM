# `by_wish`

Chooses between two ways of treating a reply by what the request asks for: a [`reasoning.Wanted`](../reasoning) says yes or no to it.

| Name | What it chooses between |
| --- | --- |
| `veils_by_wish` | Two veils, that is what the client is meant to see |
| `cover_by_wish` | The two covers that carry them out |
| `voices_by_wish` | Two ways to tell the reply, as [`voiced`](../voiced) has them |
| `frank` | No choice: the reply is told with its thinking tags, for a reader such as [`thinking_tags`](../thinking_tags) that looks for them |

**What's proved:** a cover chosen this way keeps the veil that is chosen the same way, if each of the two keeps its own (`by_wish_keeps`). And a request that doesn't ask is told as it was before (`as_the_other`).

Give the same `Wanted` to all three. If the voices are frank for a request whose veil doesn't look for tags, the client sees the tags.
