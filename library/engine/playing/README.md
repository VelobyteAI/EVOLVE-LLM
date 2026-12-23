# playing

A front that serves any kind of request. What a kind of request has to supply is a [`Play`](specs/Play.antt):

* `hear` reads what a client has sent so far. It waits for more, ends with an answer, or asks the back a question and keeps a line for the reply.
* `next` gives the line one token. The reply goes on or ends, and either way there may be bytes for the client.
* `lost` gives the last words if the back can't go on.

[`Realized`](specs/Realized.antt) says when a play keeps a [`Side`](../rules). It speaks only of one reply and its rule, not of histories, other clients or letters. [`plays_right`](specs/Performing.antt) then proves the whole front right: what each client is told, and that each one is answered.

[`Post`](specs/Post.antt) says how a question is written to the back. The front is proved for every `Post`.

## A play around a play

[`Veil`](specs/Veil.antt) changes what a play tells its client, without knowing the play. It has three functions on the bytes that the inner play has told:

* `show` says what the client may see of them so far.
* `hide` says what becomes of a finished reply.
* `stops` ends the reply early. It sees how the reply would end if the back were lost now, and may give another ending instead.

`veiled` makes the same change to the rule, and `behind` to the play. [`veils`](specs/Veiling.antt) proves that they agree: if the play keeps its rule, the play behind the veil keeps the veiled rule. The veil has to be `Clear`: whatever was shown stays the start of all that may follow. The inner play has to be `Firm`, which is the same demand for every ending of its own rule. The play behind the veil is `Firm` again, so veils can stand behind each other. A veil may depend on the request.

[`shortened`](specs/Shortened.antt) is a small one: at most so many bytes, and the reply ends when they are told.

### With state

A veil that read the whole text again at every token would take time that grows with the square of the reply. A [`Cover`](specs/Covering.antt) does the same work step by step: `enter` for a new request, `pass` for more bytes, `close` for the last ones. `Keeps cover veil` says that it does what the veil says in every state it can reach. To prove it, give an invariant ([`Tracks`](specs/Covering.antt)) and use `tracks_keeps`. [`alike`](specs/Alike.antt) carries the promise from the plain play to the one with state: two plays that always answer the same keep the same rule.

[`stack`](specs/Stack.antt) puts one veil behind another, and `stacked` does so for covers. Both keep what their parts keep.

## The program

A program for a play implements the trait [`Plays`](src/lib.rt). `L` is what the program keeps for a reply. `view` says which line of the play that stands for, so a decoder or a cache can live in it unseen. `fits` says what must hold of the play itself. `hear` gives a question's settings, notes, text and budget apart; the front writes them as the letters want them.

A program for a veil implements the trait [`Cover`](src/cover.rt), and `Behind { cover, play }` is again a play. `pass` gets the last words of the inner play as well, since a veil may end the reply on seeing them.

```
pub fn perform<level l, L: Drop, P: Plays<l, L>>(play: &mut P, hall: &mut Hall<L>, event: Event<Port>) -> Vec<Act<Port>>
```

It does what the component `performs` does, for every play. `hear` may change the play itself, for example to remember a prompt, but not what the play means (`steady`), and lines that are already kept stay sound (`kept`).

A play that also names the type of its lines ([`Staged`](src/running.rt)) becomes a component with

```
pub fn playing_open<level l, P: Staged<l> + Drop<l>>(play: P) -> impl Component<l, Port> + Drop<l>
```

It asks for `fits` once and means `performed (script play)`. `Behind` is `Staged` if the play in it is.
