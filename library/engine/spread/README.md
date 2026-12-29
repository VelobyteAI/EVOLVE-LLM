# One engine over several ports

`spreading make router worth` takes three parts: `make` gives an engine for each trusted port, and the `router` picks a port for each new question, which stays there unless the port is lost. `worth` only says which texts to forget in the list of what each port may have stored, so it matters only to a router that looks at stored texts. If a port is lost, its questions go on elsewhere with what they have said.

## Its places

`spreading.make` makes the engine that serves one port. It is asked once for each trusted port, at the start, with a ground in which that port is the first and only one; what it takes from the ground, such as the number of sequences, is that port's own. All ports get the same kind. Untrusted ports get none and aren't in the ground, so an engine that needs a second port for guesses or prompts finds none.

`spreading.router` picks the port for each new question as it arrives, and again if its port is lost; only then can `given` be above 0. The question stays there. Ports are the trusted ones, from 0; a lost or unknown one is replaced by the last that works. `cached` and `remembered` are what the engine thinks is stored, nobody reports it. `idle` counts questions sent elsewhere since. `now` is the last time told.

`spreading.worth` gives up nothing in the ports: it only says which text to strike, lowest first, from the engine's list of what a port may hold, as many as it has sequences. It is asked if the list is full and the text goes on from none in it. Only a router that reads `cached` or `remembered` notices. Time counts in questions sent to that port, `uses` in later ones that shared most with the text, from 0.
