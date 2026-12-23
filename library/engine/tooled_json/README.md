# tooled_json

Reads the JSON of `messages` and `tools` in a chat request. It gives the messages of [`tooled`](../tooled) and one text per tool, or says what is wrong. No engine uses it yet.

**Broken arguments of a call become `{}`.** That is what vLLM 0.34.0 does. A reply that runs out of tokens inside a call has such arguments, and the client sends it back with every later turn. Refusing it would end the conversation. So the model sees the call, but not what was cut off. The same happens to arguments that are missing, null, empty or JSON but no object. An [example](specs/Examples.antt) sends back such a reply of [`fields`](../fields): `our_own_cut_reply`.

Arguments that are nested too deeply or have too many members are refused instead. They may be whole and valid, so `{}` would lose them without a word.

**Arguments with the same name twice are refused, too**, as in `{"x":1,"x":2}`. vLLM keeps the last value, but neither is surely the one that was meant. If a model writes such a call, every later turn of that conversation is refused, because the client sends the call back each time. The reader says `Fault::Arguments` for all three cases. An operator would see a conversation that worked until a call and then gets the same refusal every time.

[`meaning`](specs/Meaning.antt) says what a request means, as a plain function of the two JSON values, and [`Reading`](specs/Reading.antt) has its rules. The program is proved to follow it.

## Where the prompt can differ from vLLM's

* **Text parts** of a message are joined with nothing between, as in [`ordinary`](../ordinary). vLLM puts a line break. The two packages each have this rule, so a change has to be made in both.
* **Arguments** stay as the client wrote them. vLLM reads them and prints them again.
* **A tool** keeps its fields in the client's order, and only the fields the client sent. vLLM puts them in an order of its own and adds missing ones as null.
