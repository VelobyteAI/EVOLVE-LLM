# A back that guesses and cuts long prompts

`cut_guessing adviser first feed guesser count` sends one call at a time. A long prompt goes in pieces, one a call, so running replies get tokens in between: `first` sizes them for the question that stands first, 0 for whole, `feed` for the others, 0 for not now. `guesser` and `count` add guesses to replies. Nobody keeps a sequence between calls, so a half-read prompt can be read again; `running_ahead` prevents that.

Take it for a callable that doesn't take names for tokens to come (`later`). For one that does, [`running_ahead`](../running_ahead) guesses and cuts as well, and also sends the next call while the last one is still being computed.

## A running reply can stand still

**This engine doesn't keep a sequence for its question.** The order decides anew before every call. If there are more questions than sequences, a new question can take the sequence of a running reply, which then waits and is read again. On a made-up model that happened with `shortest_prefill` and `response_ratio` when several clients asked the same question.

**Put [`begun_first`](../begun_first) around the order.** On the same model no reply stood still then, with any of the orders tried. That isn't proved for every load: the oldest question always goes, and if it's a new one, a reply can still lose its sequence to it.

## A half-read prompt can lose its sequence

**Between two pieces nothing protects the sequence of a prompt.** Another question may take it in the very next call. Then the prompt is read again from its beginning, and that can happen to it many times.

It happens with an order that lets waiting count, such as [`response_ratio`](../response_ratio), [`writers_piece_order`](../writers_piece_order) or [`writers_band_order`](../writers_band_order):

* **A question's waiting starts again at 0 whenever it gets a place,** so also after every piece. The others have gone on waiting meanwhile and pass it.
* **[`begun_first`](../begun_first) doesn't help.** It goes by `given`, and that counts the tokens of the reply only. A half-read prompt has none yet, so to an order it's a new question.

No reply is wrong because of this. The engine only reads the same prompts over and over.

**What to do:**

* **Take [`running_ahead`](../running_ahead#who-keeps-a-sequence) for such an order.** There a sequence belongs to the question that went into it, also between two pieces.
* **Or stay with an order by the tokens still to compute,** such as [`shortest_prefill`](../shortest_prefill) with `begun_first` around it. Each piece leaves fewer of them, so a half-read prompt moves forward. A shorter question can still pass it and take its sequence, but that happens much less.
* **See for yourself with any order:** [`framework/first/guard/play LOG`](../../../framework/first/guard/play) plays the engine of a log and says in words whether prompts were read again and again.

This was seen with a made-up model and not on a card.

## Its places

`cut_guessing.adviser` is asked before each call, one at a time, about all open questions by arrival: who goes and in which sequence. The first goes anyway. Nobody keeps a sequence, so a running reply or a prompt read in part that it refuses can lose its own and be read again. It sees the first question cut to its piece and the others whole, so a budget in it counts them whole. `feed` may still hold others back.

`cut_guessing.first` says how many tokens the oldest question may read in a call; 0 is all it lacks. It is asked once a call about this one alone, also when it is a running reply with 1 to read. `fresh` is what no sequence holds, so it may grow again if the text was overwritten. Times and room are never reported here, so a rule that learns stays at its start. After a failed call the question goes whole.

`cut_guessing.feed` says before each call how many tokens each question behind the first may read: fewer than `fresh` is a piece, 0 sits out, and that goes for running replies too, so give them their 1. The answer for the first doesn't count. `goes` is false for those the adviser refuses. Times and room are never reported here, so a rule that learns stays at its start; `hearing_cuts` reports them.

`cut_guessing.guesser` gives the guesses for each call and is asked about all open questions, also those that sit the call out. A guess goes with the question's next token and is checked in the same call; as calls don't overlap, it keeps nobody waiting beyond the longer call. A prompt that goes in a piece may not guess, nor a question whose answer wasn't ready. `count` bounds each guess.

`cut_guessing.count` says before each call, and before the guesser is asked, how many tokens each question may guess; 0 is none. `running` is the number of all open questions, also those that wait or sit out. `fresh` is what must be read: 1 for a reply, the piece for a prompt that is cut. `left` goes by the limit. `tried` and `right` are the question's own guesses so far and start at 0.
