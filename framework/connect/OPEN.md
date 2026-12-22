# What the connector leaves open

## A component cannot say that it has more to do

`join` passes one letter at each idle turn. The connector sees only that nothing was said, so it turns 64 times without a pause before it lets `poll` wait up to 5 ms. A chain of more than 64 letters with nothing said outside is slowed to one letter for each wait. An answer from `step` such as "call me again" would remove both numbers.

## A component does not learn of a connection

It first hears of a client with the client's first bytes. A client that says nothing holds one of the 512 places, and only the connector can let it go, which it does when it is told to stop. An event for a new connection would let the component decide.

Until then the connector ignores what a component says to a client it has not heard from, `finish` included, and that client may still speak. `Closed` proves that nothing comes from a closed client for a component that `Serves`, since such a component finishes only clients it has heard. For any other component it could be false.

## From a run of the program to an endless run

`all_served` in `Endless` gives the live half of `Serves` for an `Endless` run: every whole request is closed in the end, if the answers are honest and the models are `Prompt`. That idle turns recur is proved. Two steps are missing.

* `always io` says of each moment that some transcript explains the calls so far. It does not say that the transcript of a later moment extends that of an earlier one, since answers of foreign functions leave no trace in the log. `Endless` assumes one growing transcript. Rattle would have to give a claim about a whole run, with its values, for the program itself to supply it. It would also have to say that a run goes on: that each `step`, each `poll` and each foreign call returns.
* `Prompt` speaks of operations, and the connector of messages. It has at most one answer for each message, with the ticket of its question, and `ended` at most once for each port. Nothing shows that an answer comes, since the callable may never give one. To get `Prompt` from "every message is answered or its port is lost", a `Place` has to say that the answer to a message settles every operation the message asked for.

## The foreign functions

The callables run in processes of their own, and the worker reaches them over sockets. It could do so with the system calls that Rattle already describes, as it does for clients. Then no foreign function would be left, and a run's log would show every answer. `serve` would have to be given the sockets in place of `Models`, and whatever starts the worker would start the callables.
