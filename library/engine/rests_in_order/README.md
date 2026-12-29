# The back with a rule for everything

`rests_in_order` is `rests_chats` with a thinker of parts: `rule` (who fits in memory), `order` and `adviser` (who is next), `first` (pieces of the oldest), `gather` (a second call), `guesser` and `count`, `worth`, and for the store `plan` and `stays`. More `tokens` reads more prompt a call and delays replies. More `every` or `limit` lets the oldest wait longer, 0 is no bound; `every` 1 turns off `order` and `limit`.

## Its places

`rests_in_order.rule` says how many new questions may come into the shared memory, counted in the line that `order` lays; the rest wait. It is asked whenever a call may start. It sees the begun ones, with the tokens they hold, and the new ones, whose `cached` is always 0, stored or not; `left` is the limit. It can't hold back the oldest or a begun one, but one that lost its text for want of room counts as new again.

`rests_in_order.worth` says which text nobody owns is given up when the shared memory is short: lowest first, those a waiting question goes on from last. It never touches a reply's text and doesn't seat new questions. Time counts in calls. `age` and `idle` are 0 again at each change of the text; `uses` counts the changes at that place and never starts again. `wanted` is what a question in line shares.

`rests_in_order.order` sorts the new questions behind the oldest, lowest first; the first of them get place and memory. Who has a place keeps it, whatever the score. It is asked twice at each arrival and each answer, not once a call. `waited` is the calls since arrival and never starts again, `given` is always 0, `cached` counts texts thought stored and is renewed only now and then. `every` 1 turns it off.

`rests_in_order.over` lets a new question go to the free sequence that alone holds most of its text, if at most `over` tokens at the end of that text differ; these are overwritten. Higher finds more such homes, also in texts that others could still use. 0 turns this and `least` off. It changes where a question goes, not who goes.

`rests_in_order.least` is the percentage of a stored text that a new question must share to be sent to its sequence, beside the bound `over` on the tokens that differ. Higher asks for more in common, so fewer questions go to such a home and fewer texts are overwritten; 0 leaves only `over` to decide. With `over` 0 it does nothing. Up to 100.

`rests_in_order.grow` is how many further tokens each question is counted with when the engine checks whether all texts fit in the shared memory, at most up to its own end. Higher makes room earlier: unused texts go sooner, fewer new questions come in, and the youngest begun ones may lose their text and be read again. 0 counts texts as they are now, a very high number whole replies.

`rests_in_order.long` is the most guessed tokens a question may send in one call; what `count` allows beyond it is cut off, and `count` doesn't learn of it. 0 turns guessing off. The engine also keeps room in the shared memory for that many when it checks whether the oldest question still fits, so higher asks for a little more room.

`rests_in_order.tokens` bounds the prompt tokens read in a call. The oldest question and all that lack one token go anyway and are taken off first; what is left goes to the other prompts in the line of the call, by arrival and not by `order`. Who gets less than its rest goes in a piece, who gets nothing waits. Text thought to be in the store costs nothing, up to `loads`. Higher makes calls longer.

`rests_in_order.share` is the percentage of `tokens` that counts when unused texts are given up for new questions: room is made only for as many as could start reading within it. Higher gives up more texts at once, lower keeps them longer. With 0 nothing is given up for new questions except for the oldest; others come in only where there is room already. It has nothing to do with `share` of `ranking`. Up to 100.

`rests_in_order.loads` is how many tokens a call may take from the store without counting them in `tokens`, if the engine thinks they are there. Higher lets more returning chats go in a call. It also trusts a beginning shared with a stored text that goes on differently. If the store lost the text, or over `longest` of its end would go unused, they are read and the call exceeds `tokens`. With 0 or no store all counts.

`rests_in_order.every` helps the oldest new question against `order`: after `every` less one calls that let in new questions, only the oldest new one may come next, beside the oldest of all. Lower helps it more often. 0 turns this off. 1 turns off `order` and `limit` too: all come by arrival. It counts calls that let somebody in, not all calls.

`rests_in_order.limit` ends long waits: once new questions have waited `limit` calls since they arrived, only they and the oldest of all may come in, by arrival, and `order` has no say. Lower helps sooner; if the line is usually longer than that, all come by arrival. 0 turns it off, and so does `every` at 1. It counts calls and not time, and a question may still have to wait for a place.

`rests_in_order.adviser` is asked before each call, but only about questions that `order`, `rule` and the free places have let in. The oldest and whoever has a place go anyway; it decides whether other new ones go now and in which free sequence, but `over` may send them elsewhere. A reply still in a call that it refuses misses one call. A budget in it counts prompts whole, as they are cut later.

`rests_in_order.first` says how many tokens of the prompt at the head of a call are read, nearly always the oldest question's; 0 is the whole. It is asked once a call about this one alone, and not if the head is a reply under way. `fresh` is what no sequence holds. Times and room are never reported, so a rule that learns stays at its start. Stored text comes on top. `reach` 0 turns it off.

`rests_in_order.gather` says whether the next call starts beside the one that is out; no means it waits until that one lands. It isn't asked when none is out, so it can't stop the engine. `ahead` are the replies that can go on, `out` the entries out, `waiting` all who wait, also without a place. A start that only those without a place bring about is taken back, but a rule that holds back for them still does.

`rests_in_order.guesser` gives the guesses for each call and is asked about every question in the line of it, also replies whose last answer is still out: a guess for one of these isn't sent, it only keeps the reply out of this call. It is also told the guesses that the callable reports with its answers; one that doesn't listen loses them. `count` and `long` bound each guess. New ones without a place aren't shown.

`rests_in_order.count` says before each call, and before the guesser is asked, how many tokens each question may guess; `long` cuts it, unseen. `running` is the length of the list, with waiting questions that have a place and replies still in a call, without those being checked. `fresh` is what must be read, 1 for a reply; `left` goes by the limit; `tried` and `right` are the question's own guesses and start at 0.

`rests_in_order.reach` is how many tokens a question may take over from a sequence that is still being computed. Pieces need that, as each goes on from the last. 4294967295 is no bound. 0 turns pieces off, so prompts go whole, `first`, `whole`, `far` and `more` do nothing, and only sequences at rest are copied from. If the call it started from fails, the question is asked once more.

`rests_in_order.news` keeps replies that are still in a call out of the next one if at least `news` questions that aren't under way are in line for it, new ones or replies just answered. If such a reply is first in line, it goes all the same. The others go on when their own call has landed, with the guesses it brings, and lose the token they would have got. 1 does it most often, higher less, 0 turns it off.

`rests_in_order.plan` says yes or no to saving a text in store `number`. It is asked when a text leaves its sequence (`leaving` true) and when a call reads a new prompt to its end (false), but then only if that call neither draws more for it nor checks a guess. `known` is what the closest kept text of the same kind already has. Without such a store it isn't asked. If it is full, `stays` picks what goes.

`rests_in_order.stays` says which saved text is given up when store `number` is full: the lowest. It isn't asked if there is room, or if the new text goes on from a kept one of its kind, which it replaces. `uses` is how often the text was loaded, from 0. `idle` and `age` count calls since it was last used and first saved; going on keeps `age` and `uses`. `wanted` is what a prompt not yet read shares with it.

`rests_in_order.number` says which store in the list of the first port texts are saved to and loaded from, counted from 0. If the port has no such store, nothing is saved or loaded, and `plan` and `stays` aren't asked. What the engine thinks stored, for `tokens`, `loads` and `texts`, goes by the places of the first store whatever this says, so 0 fits best.

`rests_in_order.texts` is how many of the last texts that left a sequence the engine recalls to make pieces longer where the store may hold the prompt. Higher recognises chats that come back later, but may trust texts the store has given up, and then the call reads them. 0 turns this off, and `whole`, `far` and `more` with it. Without a store it does nothing. `loads` has a memory of its own.

`rests_in_order.whole` is the least number of stored tokens that must be saved before a piece of a prompt is made longer for them. Higher leaves more pieces as `first` and `tokens` cut them, lower stretches them for small gains too. It works only on prompts that are cut: with `texts` 0, `reach` 0 or no store it does nothing. At least 1.

`rests_in_order.far` is over how many stored tokens a piece may be stretched beyond what its sequence holds, if the store seems to have them. It only lengthens: a piece that `loads` lets reach further stays so. A text is loaded only by a piece that reaches all but `longest` of it, so set it above the longest chat; if the store lost it, all is read in one call. With `texts` 0, `reach` 0 or no store it does nothing.

`rests_in_order.more` is the most new tokens that a piece stretched over stored text may read behind it; it isn't more than the piece had anyway. If the rest of the prompt fits, it goes to its end. Higher saves calls, lower keeps the call short, 0 stops where the stored text ends. Only stretched pieces go by it: with `texts` 0, `reach` 0 or no store it does nothing.

`rests_in_order.longest` is how many tokens at the end of a stored text may go unused when a question starts from it, and how much of its end a text may lose before it counts as another one. Higher finds more, such as chats whose last turn is written differently, but loads tokens for nothing and lets a newer text replace an older one that ends differently. From 64 to 4096.

`rests_in_order.gain` is the least number of tokens that a load must spare: a text is fetched from store `number` only if it has at least that many more than the question starts with anyway. Higher skips small loads and reads those tokens again; 0 loads whenever it spares any. It bounds loading only: what is saved is up to `plan`, and what `tokens` counts doesn't change with it.
