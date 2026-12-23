# Sequences that share memory

This is a statement and its theorems. Its only code is `Memory`, the type of what a port tells. It widens the [contract](../contract/README.md) to ports whose sequences share one pool of memory, and today's fixed ranges are one case of it.

## What a back may ask

A message is lawful if, after it, the texts of all sequences fit in the pool. Every text a sequence holds counts, the finished ones too, each rounded up to the port's step. Tokens still to be drawn and guesses count as well. A sequence counts once, with its latest text.

**Giving a text back** is an entry with no tokens, whose `keep`, `draw` and `want` are zero. It gets no answer. The port frees that sequence's text before it computes the other entries. Four rules hold:

* These entries stand before all real ones, and a message gives a sequence back at most once.
* Only a port that's told to share ever gets such an entry.
* A text can be given back once its own call has been answered.
* A message has at least one real entry, and at most 65,536 of these beside it. They have a limit of their own, so that a long question can always give back as many texts as it needs. A port that shares makes room for them in what it reads.

Who gives way is a policy of the back, and the port never learns of it. A back can also keep room free for a question that mustn't give way. What that question can still need is its text and all that it may still say, not the full length of the model.

## What a port promises

`Keeps_room` says it for the proofs, for each port that has told its memory (`Memories`, in the order of the ports). A port that hasn't told promises nothing, and a back that shares sends it nothing. The promise:

* it has at least the size it tells;
* it never counts more than the plain sum of the rounded texts, so it may count a common beginning once;
* it has a count wherever the plain sum has one;
* one text of full length fits.

## What a port has to see to itself

The count is taken after a message. A back can't see what happens in between, so this is the port's duty:

* **While a message is carried out.** One entry may start from a text that another entry of the same message replaces. A port that copies needs room for both for a moment. A port that hands its blocks over doesn't.
* **While the call before is still out.** That call may still read blocks that a new message frees. The port keeps them until that call has landed, or the new one waits for it. If the calls run in order on one card, the new message may fill that memory without waiting, as long as nothing on the host reads it. Such a port needs no spare memory for this.
* **When a text gets shorter.** A sequence counts with its latest text. After a rejected guess, or an entry that keeps less, what lies beyond is free for other entries of the same message. A port whose list of blocks only grows, as vLLM's does for a running sequence, needs a spare. For guesses, one step per sequence is enough as long as a question never guesses more than a step. For a larger cut, it opens the sequence anew.

A port that needs memory for any of these takes it off the size it tells. The size told is what the texts may fill, not all the memory there is.

## What a port tells

Once, at the start, beside what every port tells. `Memory` holds it as `shares`, `whole` and `step`:

| It tells | Meaning |
| --- | --- |
| that it shares | without this it never gets a text back |
| the size of its pool, in tokens | what the texts may fill, after everything it needs for itself |
| its step, in tokens, at least 1 | a text takes whole steps. For a port with blocks it's the length of a block |

The number of sequences is told as before. It's a number of names now, up to 65,536, so a port shouldn't take memory for a name before it holds a text.

**An example, not tried yet:** for vLLM, the step is the size of a block, and the size of the pool is the number of blocks less one, times the size of a block. vLLM keeps block 0 for itself. What it needs as a spare comes off too.

## What a port has to accept

**How a text takes room.** An entry's text counts with `keep` + `count` + `draw` tokens, rounded up to a step. It counts from that entry on, also when its answer has failed, until the sequence is given back or an entry replaces its text. Any set of texts whose sum is at most the size told has to fit, wherever they came from.

**A text given back** is an entry with `keep`, `count`, `draw` and `want` zero. These entries stand at the front, and no sequence is named twice among them. So a port reads them until the first entry with tokens, frees them, and counts its answers from there. It has to expect that

* their `source` and their settings mean nothing, whatever they are;
* a real entry of the same message uses such a sequence anew, with `keep` zero.

A sequence that is given back holds nothing afterwards. No entry starts from it until a real entry has filled it.

**How long a message is.** It's made of words of four bytes. At most it has:

| Part | Words |
| --- | --- |
| its head: ticket, mode, answers wanted | 3 |
| the real entries, at most 65,536 with six words each, and their tokens | 1,048,576 |
| the texts given back, at most 65,536 with six words each | 393,216 |
| the mark before the settings | 1 |
| the settings of all entries, one word each and what they say, and the notes | 1,048,576 |

That's 2,490,372 words, a little under 10 MB. Only the part for texts given back is new. At most 1,048,576 answers are wanted, as today.

A message that isn't lawful is promised nothing. Its entries fail.

## That it can be met

`Witness` proves all premises together for a small case: a dialect, a model that always says the same token, and a port that shares. It does so once with that port alone, and once with a second port that has told nothing. A back proved for this statement answers in both cases (`backs_on_real_ports`).

## How many sequences to open

With a pool, the number of sequences isn't the memory divided by the context any more. It only bounds how many texts can be held at once, up to 65,536.

* **Where to start:** the size of the pool divided by the usual length of a finished text, prompt and reply together, rounded up to a step. That many run without often standing in each other's way.
* **More than that** helps if most texts are still short, or to keep finished texts for questions that go on from them. Too many running at once means that texts grow until they no longer all fit. Then the youngest gives way, and its text is computed again.
* **What to watch:** how often a question that had begun gives way, compared with how many finish. If it happens often, open fewer. If it never happens and questions wait, open more. A back that shares should count it.

A back can see to it that the oldest question always goes on, however many there are: everything else can be given back once its answer is there.

## Engines of today

A back proved for the contract keeps its proof if the port is opened with full ranges: the number of sequences offered, times the rounded full length, is at most the size told (`todays_backs_with_full_ranges`). That holds also for a back that is proved only for models that answer within the vocabulary (`Always_backs_within`). Every back for this statement may assume that, if a port takes names for tokens to come.
