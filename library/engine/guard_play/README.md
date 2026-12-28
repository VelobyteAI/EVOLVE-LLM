# A game that shows standing replies

The promise of an engine says that every reply is the right one and that it comes. It doesn't say how soon. So a part can be proved and still make a reply stand still for a very long time. `guard_play` plays a back against a made-up model and says in words whether that happened.

[`framework/first/guard`](../../../framework/first/guard) asks for a back and plays it:

```sh
evolve/evolve realize -p framework/first/guard/problem -l framework/first/guard/log guard OUT
printf 1 | OUT/guard.run
```

The input is a number in decimal digits. It draws the questions. The same number gives the same game and the same answer every time.

## The game

The program holds everything itself: the clients, the callable and the model, whose next token follows from the text before it by a rule. There's no card, no network, no tokenizer and no clock on the wall.

* **Time is counted in rounds.** In each round the back gets the oldest answer that is due, then the questions that arrive.
* **The callable computes one call after the other.** A call takes one round, and one more for every 256 tokens it reads. Otherwise cutting a long prompt into pieces would only look dearer. The answer is there one round later, so a back can send the next call while one is out.
* **Two things are counted in calls and not in rounds:** how long a writing reply sits out, and how many calls a reply takes. A slow call isn't the fault of the reply that waits for it.

## The loads

Each load is here because of a fault that had been proved, merged and not noticed.

A load that finds nothing says nothing by itself. When you change a load or a bound, play a back with the fault beside the sound one. Only if that one is flagged in the same run does the silence about the other mean something.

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

A second sentence says what became of the guesses:

* **"Guesses got through":** at least one guessed token was right.
* **"guesses went out and not one was right."**
* **"no guess went out":** the game can't tell whether the engine let none go or its guesser found nothing in this text.

The limit is zero and nothing else. How many guesses are enough depends on the count that a selection chose, and a small one is a choice. But in a long reply that repeats itself, not one is no choice. If the engine before the change got guesses through and the new one doesn't, the part that was changed keeps them back. **If that part is a guesser,** it's only a remark: the text may not suit it.

### Calls that fail

More questions than sequences, all with the same opening, as chats share a system prompt. The load is played twice. Once a single entry of a call fails now and then, and once a whole call does. What a sequence holds after its entry failed is unknown until it is written anew, so an entry that goes on from it fails, too.

* **The fault:** before a sequence belonged to its question, a failure left the sequence of a reply in [`running_ahead`](../running_ahead) empty, and anyone could take it. `running_ahead` asks a question again after a failure if it was allowed to start from a running sequence. Such a reply had lost its place and could then stand still for a very long time. That happened to replies whose own entry had failed, by itself or because it went on from a failed sequence. Replies that no failure touched went on.
* **What is counted:** how long a writing reply sits out, as in the first load. When its own entry fails, its count starts anew, so a long wait after that shows as well. Such a reply may break off. One that breaks off without a failure of its own is an error.
* **The bound:** 20 calls in a row again, but here it is the price of one failure. A failed call can hit at most 15 others. If each of them has its text read again in a call of its own, that is 15 calls. One more was out when the failure arrived, and a reply may wait two for its own guess. The failures are so far apart that two of them don't add up.
* **What is said besides:** whether the replies that a failure hit were saved: all, some or none. That is no flag. An engine may ask again or pass the failure on. In `running_ahead` it depends on when the failure comes. A reply hit while it goes ahead isn't asked again, because its entry named a token still to come. One hit at the beginning of a stretch, at its start or after a guess, is.

### Long prompts beside short ones

More questions than sequences. Every third client sends long prompts, the others short ones. Each asks a new question as soon as its reply has ended. The replies end before their budget is used up, as most replies do.

* **The fault:** a long prompt goes in pieces, and between two pieces its sequence is free. With some orders, even inside `begun_first`, another question then takes it, and the prompt starts over. No reply stands still, so the other loads don't show it. The engine only computes the same prompts again and again.
* **What is counted:** the tokens that a question has computed again although they had been stored for it. A guess that was wrong doesn't count, and neither does a text that another question had stored.
* **The bound:** at most 5 for every 100 prompt tokens. A question computes again only if it has begun and then loses its sequence. In a sound engine that is a rare exception, and 5 of 100 allows for some three of the long prompts to be read twice. An engine that takes sequences from half-read prompts does it to most of them.

### Questions with a common beginning

Six groups of eight questions, one group after the other. The eight arrive in the same round and begin with the same 200 tokens. There is room for all of them.

* **The fault:** a back that sends them all at once computes the common beginning several times, though the first of them would have stored it for the others. [`ranked`](../ranked) and [`repeats_wait`](../repeats_wait) let the others wait one call.
* **What is counted:** the prompt tokens computed, against the least possible: each common beginning once and each question's own tokens.
* **The bound:** a quarter more than that least. An engine that reads each beginning twice computes about four tenths more or worse, and one that never does stays within a few in a hundred.
* **The same setting needn't show in another back:** `running_ahead` is flagged when its questions don't wait for each other, and [`cut_guessing`](../cut_guessing) isn't.
* **An engine that sends the next call before it has the last answer** may be flagged here, as `overlapped` is: it starts the others before the first has stored anything. That's the price of its overlap, so compare it with the same engine before a change.

### The same long prompt from three clients

Only for backs whose sequences share memory, and only `guard_pool` plays it. Three clients send the same long prompt almost at once, and the memory holds two whole replies. A second load beside it has three different prompts of one length.

* **The fault:** [`room_kept`](../room_kept) took a question for begun if its text was stored already, and let it in without checking for room. The third client's reply began and then stood still until the first one was done. [`whole_replies`](../whole_replies) lets it wait before it begins. No percentage helps: `room_kept` was stopped here in every draw with 25, 50, 75, 90 and 100.
* **The bound:** 20 calls in a row, as in the first load.
* **What the second load is for:** if the first one is flagged and it isn't, the fault lies in the prompts being the same.

### A crowd with room for two

Only for backs whose sequences share memory, and only `guard_pool` plays it. 48 clients come, one every two rounds, and the memory holds about two whole replies. A third send the same prompt of 1,200 tokens, a third one of 20 to 2,400, a third a short one. They may all write far more than they do.

* **The fault:** an engine that takes texts back when memory runs out can take them from replies that are being written, again and again. One counted the text of the oldest question twice and stood still here for up to 51 calls. In the load with long prompts beside short ones that shows less often.
* **The bound:** 20 calls in a row, as in the first load. A number beside it says the longest wait, so you also see one below the bound.
* **What it doesn't show:** the fault of the load above, [`room_kept`](../room_kept) with the same prompt from three clients. It needs a load of its own.

### A long question that waits for memory

Only for backs whose sequences share memory, and only `guard_pool` plays it. Three long replies fill the memory but for a small rest. A fourth long question waits. After it, short ones keep coming, one every two rounds.

* **The number:** how many younger questions came in before the fourth, counted from the moment one of the long replies was done. A question has come in when its prompt is first read. It also tells after how many rounds the fourth came in.
* **It stops nothing.** An order that prefers short prompts lets many of them pass, and that can be what you want.
* **How to read it:** with [`whole_replies`](../whole_replies) and [`room_kept`](../room_kept) nobody passes, since they take the questions in turn. If many pass with your back, play it once more with [`first_come`](../first_come) as its order. If nobody passes then, it's the order and not the memory.

### A long wait for the first token

This is looked at in every load but the one with a single client, the crowd, the one with guesses of the callable's own, the one with more chats than the memory holds, the crowd whose callable has guesses of its own, the one with more clients than places, the chats that come back alone, and the two that only give a number. It is a remark and never a stop: with more questions than sequences somebody has to wait, and an order that prefers short ones lets long ones wait longer.

* **The fault:** with a budget of 8 tokens a call, [`shared_budget`](../shared_budget) lets no reply stand still, so nothing else showed it. But questions wait and wait, and everything takes several times the calls.
* **The bound:** twice the rounds that the whole load needs if every sequence is busy and each call writes one token for each reply. All selections stay below that in every load. The one that comes nearest is [`welcoming-log`](../../../framework/first/welcoming-log), whose order prefers short questions.
* **A question that never got its first token** has waited until the end of the game.

### Short replies beside long ones

One question every four rounds. Every third may write 200 to 300 tokens, the others 8 to 40, and all their prompts are short. The game says how many rounds the short ones waited on average for their first token.

* **What it shows:** what an order of the questions does to those who want little. With [`longest_output`](../longest_output), short questions wait far longer than with [`shortest_prefill`](../shortest_prefill) in the same back, and with [`least_owed`](../least_owed) far less.
* **It is a number and no judgement.** Nothing is flagged, whatever it is. No bound can tell a fault here: the whole back matters more than the order. [`welcoming-log`](../../../framework/first/welcoming-log), which is sound, lets them wait longer than `conversing-log` does with `longest_output`. So compare it only with the same engine before a change.
* **Don't go by the first number of the output here.** An order that puts long replies first keeps the sequences busy to the end and takes fewer rounds, so rounds make `longest_output` look best. This load isn't part of that number.
* **It says nothing about standing replies.** The loads above do that. If the game was over before all replies were, the line says so, and the number is too small.

### Chats that come back

24 chats on 16 sequences, three turns each. Every turn goes on from the reply before it. This is the only load whose callable offers a store: 64 places for whole texts. So it is the only one that shows what a [keeper](../storing) does.

The made-up callable follows the notes as [the page on callables](../../../framework/vendor/CALLABLE.md#settings-stores-and-reports) says: it saves first, then looks for the longest text that agrees, and keeps an entry's text when the entry is done. It never gives back a wrong text by itself. A call with notes overlaps no other, and copying 2048 tokens takes a round.

Two things are remarks. Neither makes a reply wrong, since the callable computes whatever it doesn't find:

* **The engine looks for a text where none was ever saved.** Its picture of the store is wrong.
* **A call saves a text to a place in which it looks for another.** All saves come before the entries, so the other text is gone by then.

[`guard_faulty`](../guard_faulty) has a keeper with each of the two faults, and the guard plays both.

The rest are numbers and no judgement. Compare them with the same engine before a change:

* **How many texts were saved.** An engine without a keeper saved nothing.
* **How many tokens were computed though the store had them.**
* **The longest pause within a reply, in rounds.** The other loads count calls, so a call that takes long because it saves much doesn't show there. No bound is set.

### A callable with guesses of its own

The load with long prompts beside short ones once more. This time the callable ends its report with [guesses of its own](../../../framework/vendor/CALLABLE.md#settings-stores-and-reports), as one with a trained guesser does. For each entry with an answer it names the 16 tokens that will follow. They are always right.

* **The fault:** an engine can hear such guesses and give them to the wrong reply, for example because it leaves out the texts given back when it counts the entries. Every reply stays right and none stands still. It's only slow, so no other load shows it.
* **What it counts:** how many guesses went out, how many were right, and how many tokens and calls the replies took. The text doesn't repeat itself, so hardly any other guesser is right here.
* **How to read it:** an engine that hears these guesses gets most of its tokens from them. Next to none means that it doesn't hear them or drops them. Both are allowed, so this is a number and no judgement.
* **It is a remark if most guesses that went out were wrong.** The callable reports no wrong one, so they went to the wrong reply or came from another guesser.

### Questions that aren't ready at first

New questions keep coming to 16 sequences. For every fifth one the callable answers [not ready yet](../../../framework/vendor/CALLABLE.md#schemas) for 60 calls, as one does that still prepares a schema. It keeps what it has read, so asking again in the same sequence costs little. The load is played twice: with a text that nobody can guess, so that many replies run, and with a callable that reports guesses, to a text that repeats itself.

* **The faults:** the question is asked again in another sequence each time and takes one free place after another, so new questions stand still. Or its reply never goes with a guess again once it has begun. All replies stay right.
* **What it counts:** in how many sequences one such question lay at once, how long the other questions waited for their first token, and for those questions and the others apart, how many entries of a running reply went with a guess and how many replies never did.
* **It is a remark** if one question lay in more than two sequences, or if more than a quarter of such replies never went with a guess while nearly all the others did. An engine that never guesses gets no remark for the second.

### Prompts whose failure nobody is told

Twelve groups of six questions share a long beginning. The first two clients of a group leave within five rounds, before they hear a token; the other four come later, most with the very same prompt. In every second draw all groups begin with the same 40 tokens besides, as prompts of one template do, so many texts share equally much with a question. An engine may send a prompt without asking for a token, and then a callable has no word to say that computing it failed. Half of these entries, drawn at random, fail here, silently, a repeat as likely as a first try. From then on every entry that builds on that sequence fails too, until the sequence is written anew.

* **The fault:** a second question starts from the broken text, is asked again, starts from it again, and its client gets an error although its own prompt was never at fault.
* **It is a stop** if any reply breaks off: asking once more, with the whole prompt, always helps.
* **It is a remark** if the prompts are read more than twice over.
* An engine that never sends a prompt without asking for a token passes without having shown anything. The count of such entries says so.

### Chats that all come back at once

Ten chats rest and fill about half of the memory. Then twelve long new questions come, and one round later all ten chats come back. All together they wouldn't fit, but a call can start only one or two of the long ones, and each is done after four tokens. So there is room for the chats all the time, and nothing but new tokens needs to be read.

* **It is a remark** if a text is given back that a waiting question goes on from, while more than a quarter of the memory is free and no other sequence holds as much of it. The question has to read all of it again.
* No reply is wrong because of it, so nothing else shows it.

### Chats that come back reworded

14 chats with four turns each on 16 sequences. What a client sends back as the last reply isn't what the engine wrote, as with a client that cuts out thoughts or rewrites a tool call. So only the prompt before it can be kept. A third of the new questions are longer than a piece.

* **It is a remark** if a question leaves a sequence that holds its text, although nothing is under way in it, and goes on in another one. The other one is often the sequence of a chat that rests, and that chat's text has to be read again.
* No reply is wrong because of it.

### Newcomers beside chats that come back

Only for backs whose sequences share memory, and only `guard_pool` plays it. One long reply runs throughout, and 15 chats with four turns each take the other 15 sequences. Memory is plentiful, so only sequences are short. All chats come back in the same round, and just before them five new clients ask a short question each.

* **What it shows:** who gives way when a new question needs a sequence. If it takes the one of a chat whose question is already waiting, that chat's text is read again. If it has to wait, it waits until a chat stays away or it is the oldest.
* **The numbers:** the newcomers' wait for their first token, the chats' wait, and the tokens read beside the new ones.
* **They are no judgement.** One rule saves reading, the other the newcomer's time.

### Many chats with pauses on few sequences

Only for backs whose sequences share memory, and only `guard_pool` plays it. 48 chats with four turns each on 16 sequences. A reply ends well before the most it may write, then the client is silent for 60 to 140 rounds and comes back with other words in place of the reply. The callable keeps a text, up to the end of its last prompt, when it leaves its sequence. What it keeps and what stands in sequences share one room, and what was kept longest ago goes first. A new text that begins with a kept one is read only from there on.

* **What it shows:** who is let in when more questions wait than there are sequences.
* **It is a stop** if somebody still waits long after all the others are done.
* **The numbers:** how many of those let in while others waited were the oldest waiting, how many returning turns found their text, came too late for it or lost it while they waited, the longest wait, within how many rounds 95 in 100 first tokens came, the tokens read, and the rounds that the middle third of all tokens took. The last one leaves out the start and the end of the game, when places stand empty. Beside it, how many calls went out while another was still under way, of how many in all. Compare the number of all calls too: the tokens to write are the same for every engine, so nearly twice as many calls mean that each carries only about half of the replies.
* **They are no judgement.** Play two orders: if these numbers are the same, the order has no effect here.

### More chats than the memory holds

Only for backs whose sequences share memory, and only `guard_pool` plays it. 16 chats with four turns each on 16 sequences. Every chat has a sequence, but the memory holds only about two thirds of them at their full length. Between two turns a client is silent for a while.

* **What it shows:** whose text is given back when the memory is full. If it's that of a chat that comes back soon, its whole text is read again.
* **The numbers:** how many tokens of prompts were read, and how many would do if every chat found its text again. Then the longest wait for a first token and the rounds that everything took.
* **They are no judgement.** Not all chats fit, so something is read again with every rule. Compare two rules in the same back.

### A crowd whose callable has guesses of its own

Only for backs whose sequences share memory, and only `guard_pool` plays it. It's the crowd with room for two, with a callable that reports the next tokens as in the load above. So long prompts wait for memory while replies go on with ready tokens.

* **The faults:** a part that keeps new prompts and running replies in different calls held the replies back for a prompt that had no room, again and again. It also forgot what it knew whenever a report came in, and then separated nothing. The other loads show only the first, and only without reports.
* **The bound:** 20 calls in a row, as in the first load.
* **The numbers:** how many calls read prompts, and how many of those had running replies in them. An engine that separates them should have hardly any. Then the longest wait in calls and in rounds, and the guesses.

### More clients than places, and guesses of its own

Only for backs whose sequences share memory, and only `guard_pool` plays it. The same question from three clients, as in the first load, with a callable that reports the next tokens. There are far more questions than sequences, and every sequence is taken.

* **The fault:** the oldest question may take a sequence that belongs to a reply if that isn't in use at the moment. A reply that waits for its report has such a moment after every call. If it loses its sequence, it has to be read again and can wait very long.
* **The bound:** 20 calls in a row, as in the first load. Beside it stand the longest wait, the tokens read again, the guesses and the calls.

### Chats that come back alone to a full memory

Only for backs whose sequences share memory, and only `guard_pool` plays it. 15 chats have come to rest and nearly fill the memory. One long question comes and needs room. Then the chats return one at a time, the last one first, each when nothing else is under way.

* **The fault:** the engine counts the text of the chat that returns twice, finds that it doesn't fit, and gives back every text at once. Then each chat has to read everything again. All replies stay right, so no proof reports it.
* **The bound:** one and a half times the tokens that would do if only the long question took room. Above that there's a remark. Beside it stand both numbers.

### Two more loads, only side by side

`beside` plays two loads more. No fault is known that a bound in them would show, so `played` doesn't speak of them.

* **A second turn:** each client goes on from its first question and the reply to it. It shows what [`turns_home`](../turns_home) does. All engines tried computed only what was new.
* **Two clients for one sequence:** replies that repeat in a short circle. It shows what [`first_rides`](../first_rides) does. Sound engines differ widely here in the number of calls, so no bound would tell a fault from a choice.

## The output

The first line is one number, lower is better. It adds up the rounds of all loads but two, the one with short replies beside long ones and the one with chats that come back, the tokens read again, a charge for each call beyond the bound that the longest wait took, a large one for each reply that broke off without a failure of its own, and a very large one if the game wasn't over in time. Then come the lines about the loads.

**The first word of a line says how to take it**, for a person as well as for a program:

* **`Stop.`** Replies broke off without a failure of their own, stood still for longer than the bound, or weren't finished within the game. If several are true of a load, the first of these is said. Whoever sees it leaves the engine out, whatever another engine does. A reply that isn't finished within the game may still end later.
* **`Remark.`** A reply took far more calls than it needs, no guess got through, prompts were read again and again, a common beginning was read more than once, or a question waited very long for its first token. Compare it with the engine before the change.
* **`Fine.`** Nothing was found.
* **`Number.`** A count and no judgement:
  * how long the short questions waited beside long replies
  * how many calls the load took in which one answer fails now and then, and the longest wait there. More questions wait than there are sequences, and all prompts share an opening. Many more calls than with another engine mean that sequences lie idle.
  * there, where many chats pause, and with long prompts beside short ones:
    * how many sequences stood idle while a question waited, summed over 100 rounds, and the longest stretch with one. A question waits until a message takes it up, not until its first token. A sequence that has just come free is idle for a round or two.
    * in how many of 100 rounds no sequence was free, and how many questions waited then on average. Many mean that more sequences would help; few mean that better calls would.
    * how often a text was begun, beside how many replies were finished. Where nothing fails, both are the same. More texts begun mean that replies start anew for no good reason.
  * how many tokens were read again in the load with long prompts beside short ones
  * with shared memory also how many entries went with a message there on average. If that's far lower than with another engine, memory lies idle while questions wait.
  * the two numbers of the loads for shared memory above
  * what the engine did with the store, in the load of chats that come back

The last line begins with `Over.` and says how many loads were played. If it is missing, or fewer loads were spoken of, the answer is worth nothing. A line that begins with anything else counts as a stop. [`judged`](../../../framework/first/guard/judged) reads the lines that way, so ask it and don't look for sentences.

The number only serves to compare two backs on the same input. It says nothing about seconds.

A program of your own can play a back, too: `played_by` takes eight of them, made anew, the last one for a callable with a store, and gives the same answer. [`framework/first/guard/open`](../../../framework/first/guard/open) uses it for a back whose numbers are handed over at the start.

## Two backs side by side

You changed a part, or built a back from parts of your own, and want to know what it does otherwise than another one. One command plays both in the same game:

```sh
framework/first/guard/beside framework/first/guard/log MY_LOG
```

A log is the file that names the parts of an engine and binds them. [`log`](../../../framework/first/guard/log) is the default's back. The command takes an engine's log, such as [`conversing-log`](../../../framework/first/conversing-log), as well as one that only binds a back. Numbers after the two logs choose the draws.

The first back leads: its calls are answered, and both hear those answers. For each load it says one of three things:

* **Equal to the end.** Every call was the same, byte for byte. That holds for this small game and no further.
* **The calls are equal, but the clients hear something else.**
* **Then they part.** It names the first call that isn't equal and lists what each back sends there and the other doesn't: which sequence, what is kept or copied, how much is read, how many guesses go with it.

The last line sorts those entries:

| It says | What to look at |
| --- | --- |
| only in another sequence | The same tokens go, in another place. Look at the part that chooses the place. It matters only if a text that somebody could have shared is overwritten. |
| with another length or other guesses | The same sequence goes on from the same token. Look at the parts that share out the tokens or that guess. |
| only in the first, only in the second | Somebody else goes, or the same question begins at another token. Look at the parts that order the questions and hold them back. This is the kind that makes a reply wait. |
| nothing in any of them | The entries are the same, in another order. |

At the end it plays the load with [short replies beside long ones](#short-replies-beside-long-ones) once more with each back alone, and gives both numbers. It does the same with [chats that come back](#chats-that-come-back).

**What it can't tell you is why.** It sees calls and not what a back knew when it chose. After the first difference the two are in different states, so it stops comparing. A back that differs isn't wrong for that. Play it alone as well, to see whether a reply stands still.

## What is proved, and what is not

* **Proved:** the program ends and doesn't panic, whatever back is bound and whatever the input is, as long as memory lasts. It reads its input, writes its output and does nothing else. The back in it keeps the promise that the problem asks for.
* **Not proved:** the number and the sentences. They are the claim of whoever wrote this package. `played` has the meaning `untold`, which says nothing about the bytes, and `realize` answers `(output untold)`.

## What it doesn't see

* **Speed.** The rounds follow a simple rule and not a card. A call for many questions takes as long as one for few that reads the same number of tokens.
* **The front, the connector and threads.** Only the back is played.
* **More than one store,** and a store together with failures or with sequences that share memory.
* **More than one callable,** and settings such as a temperature.
* **A callable that puts a whole call off,** and one that dies.
* **Faults that these loads don't provoke.** That nothing is flagged means only that.
