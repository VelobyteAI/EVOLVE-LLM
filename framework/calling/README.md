# Callables behind the connector

`Callables` supplies `connect::Models` for any number of [callables](../vendor/CALLABLE.md). Each is a port, numbered from 0 in the order of the configuration, and the connector polls one descriptor for all of them.

The configuration has three lines for each callable: the path of its library, the text it is given, and `trusted` or `untrusted`. An empty path ends the list. When all are open, the host writes a line for each to standard error with what the engine is told of it. `open_all` returns an `Offer` for each port: its modes, draws, whether tokens may name answers to come, its sequences, the longest settings, its menu, its stores, and how many tokens fit into the memory that its sequences share and in what steps, both zero if it tells none. An engine for [the wider contract](../../library/engine/contract/README.md) is told these facts in its `Ground`.

A message to a port is a list of 32-bit words: a ticket, a mode, how many answers the batch wants, and the batch. The answer is the same ticket, a status, and the answers if the status is zero, followed by a report if the callable gave one. The ticket is the component's to choose. It has to differ from those still unanswered on that port. Several messages may be in flight, and answers may come in any order.

A message that is too long, or wants too many answers, never reaches the callable. The host answers it as failed and says so on standard error, so only its requests fail. The sequences it would have written are unknown from then on: until one is written afresh, a message that builds on it is answered as failed too.

The host also times each step. `serve` hands it `longest_step_ms` [of the contract](../../contract/README.md#the-three-maximums) as the variable `LONGEST_STEP_MS`. A step that takes longer is reported on standard error, and so is the longest of all at the end. Without the variable, nothing is timed. No proof rests on these times.

The worker never loads a callable. [host.c](host/host.c) forks a process for each, where [runner.c](host/runner.c) loads the library and drives it, by the functions for work in flight if it has them and one step at a time if not. We chose a process over a thread because it keeps more out of the worker: a library that crashes or writes where it should not cannot reach the memory of the proved code, and its end shows as `ended` on its port.

| Function | What it does |
| --- | --- |
| `llm_open` | Starts the processes and waits until the callables are open |
| `llm_submit` | Sends a message, or keeps it to send later. Never waits. |
| `llm_collect` | Gives one answer, or says that a callable is gone. Never waits. |
| `llm_close` | Ends the processes, by force after ten seconds |

If the first port is lost, nothing more can be computed. The connector then takes no new clients, lets the engine tell those it has, and returns, and [the worker](../first/worker) exits with 8. Whatever supervises it can start it again.

Each is an axiom that says only that it returns and makes no call of the program's own. [The provider](src/lib.rt) keeps the questions itself. An answer without a waiting question, or a port that `llm_collect` calls gone, ends the port. So whatever these functions return, no answer is invented and none is given twice.
