# `goes_next`

**What it doesn't say:** nothing after a failed call, nothing about how long a call takes, nothing for a question that hasn't begun, and nothing if [not everybody fits into a call](../everybody_fits). That calls come back in order is taken from the callable on trust. [`pauses`](../pauses) says more about each.

**What it is:** a proof, and no part of an engine. For [`running_ahead`](../running_ahead) as it is, a running reply gets a token from at least every second call that lands: `running_ahead_keeps_answering`. It holds for any adviser, any guesser, any count, any gathering and any two rules for pieces.

## Why it's so

If everybody fits, a reply that waits goes into the very next call that starts. So a running reply is always in one of two places:

1. It rides in the call that lands next. That landing brings a token, unless its own entry fails.
2. It rides only in the later one, or it waits while at most one call is out. Then one landing may pass, and it leads to the first case.

It never waits while two calls are out.

## Can the premises hold together?

* **`all_hold`** proves all premises of the statement together, for any dialect in order whose context isn't too long, with two sequences and a model that always gives the same token. Then it applies the statement.
* **`Witness`** does the same for the inner step, "who waits goes next", in one small case. Its state was built by hand, and it isn't proved that the engine reaches just that state.
* **`Silence`** computes two short plays of the engine's own steps. In one, a reply gets nothing from one call and a token from the next. In the other, somebody else's entry fails in just that call. So a silent call does happen. These plays give the engine finished answers and no messages of a callable, so they aren't lawful runs in the sense of the statement.

## Copies

Some lemmas are copied from `running_ahead`, because it keeps them to itself. If they become public there, the copies here can go.
