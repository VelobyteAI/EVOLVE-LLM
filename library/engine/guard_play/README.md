# A game that shows standing replies

The promise of an engine says that every reply is the right one and that it comes. It doesn't say how soon. So a part can be proved and still make a reply stand still for hundreds of calls. `guard_play` plays a back against a made-up model and says in words whether that happened.

[`framework/first/guard`](../../../framework/first/guard) asks for a back and plays it:

```sh
evolve/evolve realize -p framework/first/guard/problem -l framework/first/guard/log guard OUT
printf 1 | OUT/guard.run
```

The input is a number in decimal digits. It draws the questions. The same number gives the same game and the same answer every time.

## The game

The program holds everything itself: the clients, the callable and the model, whose next token follows from the last two by a rule. There's no card, no network, no tokenizer and no clock on the wall.

* **Time is counted in rounds.** In each round the back gets the oldest answer that is due, then the questions that arrive.
* **The callable computes one call after the other.** A call takes one round, and one more for every 256 tokens it reads. Otherwise cutting a long prompt into pieces would only look dearer. The answer is there one round later, so a back can send the next call while one is out.
* **Two things are counted in calls and not in rounds:** how long a writing reply sits out, and how many calls a reply takes. A slow call isn't the fault of the reply that waits for it.

## The loads

Each load is here because of a fault that had been proved, merged and not noticed.

### The same question from three clients

More questions than sequences, each asked three times a few rounds apart. After its reply each client asks a second question in the same way.

* **The fault:** with [`shortest_prefill`](../shortest_prefill) alone, a new question whose text was already stored could take the sequence of a reply that was being written. The reply stood still for as long as the question kept coming. [`begun_first`](../begun_first) cured that. The load then showed a second one: [`ranked`](../ranked) let a writing reply of a certain length wait for its twin.
* **The bound:** a reply that has begun may sit out at most 20 calls in a row. All prompts of this load are short. A reply that makes room for a guess, for a prompt, or for having its own text read again is back after a few calls. Twenty leaves room above that. It is a chosen limit and not a derived one, set before the game was written.

### One client alone

One sequence and one long reply with many repetitions, each broken off after a while. A back that guesses from the text can write it in far fewer calls than it has tokens.

* **The fault:** an earlier [`running_ahead`](../running_ahead) let no guess through when a single question had the engine to itself. Nothing stood still, so the first load couldn't show it.
* **The bound:** at most twice the calls of a yardstick. The game knows the whole reply, so it can go through it once and copy up to 16 tokens wherever the last 4 stood earlier in the text. That gives the yardstick. An answer comes two rounds after its call, so a back may send one more call beside each that it needs, and that one may turn out useless. Twice the yardstick allows for it. What goes beyond is waste that the overlap doesn't explain.
* **The yardstick isn't the least possible.** A guesser that is content with a shorter match can do better.
* **A back that doesn't guess is flagged here.** The sentence is true for it, too. So compare a selection with the same selection before a change, and look only at what is newly flagged.

## The output

The first line is one number, lower is better. It adds up the rounds of both loads, the tokens read again, a charge for each call beyond the bound that the longest wait took, a large one for each reply that broke off, and a very large one if the game wasn't over in time. Then comes one sentence for each load.

The number only serves to compare two backs on the same input. It says nothing about seconds.

## What is proved, and what is not

* **Proved:** the program ends and doesn't panic, whatever back is bound and whatever the input is, as long as memory lasts. It reads its input, writes its output and does nothing else. The back in it keeps the promise that the problem asks for.
* **Not proved:** the number and the sentences. They are the claim of whoever wrote this package. `played` has the meaning `untold`, which says nothing about the bytes, and `realize` answers `(output untold)`.

## What it doesn't see

* **Speed.** The rounds follow a simple rule and not a card. A call for many questions takes as long as one for few that reads the same number of tokens.
* **The front, the connector and threads.** Only the back is played.
* **More than one callable,** and settings such as a temperature.
* **Faults that these loads don't provoke.** That nothing is flagged means only that.
