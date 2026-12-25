# A part that decides who comes in and whose text goes

**For an engine whose texts share one memory.** `gives_way` takes any other part for [`running_ahead`](../running_ahead) and decides two things before it is asked: which new questions stay out for now, and which texts at rest are given back to make room. Everything else stays the inner part's: the order among those let in, the pieces, the guesses.

Use it with `sharing_by`:

`running_ahead.sharing_by ground (gives_way memory rule grow long thinker)`

| | |
| --- | --- |
| `memory` | The memory the callable tells. The part counts with exactly this one. |
| `rule` | Who may come in, a part of its own: [`coming_in`](../coming_in). Today there is [`whole_beside`](../whole_beside). |
| `grow` | For how many more tokens room is kept beside each text, up to its reply's end. |
| `long` | The longest guess the inner part may send for the first question of a call. `counted_within` keeps any count within it. |

## What is proved

* With a part whose guesses stay within `long`, the engine keeps the promise for shared memory, `Always_backs_sharing` (`gives_way_shares`, `sharing_by_does`): right answers, and never more in memory than fits.
* Nobody gives way if everything fits, and the oldest never does (`begun_stay_if_they_fit`, `oldest_never_yields`).

## What isn't proved

* **That whoever has begun never has to stop.** The rule is made for it, and its pieces are proved, but not that they join up to this in the engine. [The guard](../guard_play) has played it. If it ever fails, a reply loses its text and the text is computed again. The answer is still right, and the memory never gets too full.
* **How long a reply may stand still, or how often its text is computed again.** `sharing_by_does` says nothing about either, and [`Keeps_answering`](../pauses) is proved for `running_ahead` only.

## What to know

* **With little memory, the order of arrival decides who comes in.** The inner part's order only chooses among those let in. It counts when memory is plentiful.
* **Don't put it into `ahead_by`.** That engine shares nothing. The answers are right, but nothing is given back to the callable. The engine only forgets the texts that this part wants gone, and reads them again.
* With hundreds of questions waiting, each start takes noticeably longer.
