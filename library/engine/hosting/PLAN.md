# The play for chat: where it stands and what comes next

Remove this page when the work is done.

## Proved

| What | Where |
| --- | --- |
| A front that performs any realized play is right | `playing`: `plays_right`, program `perform` |
| A play behind a veil keeps the veiled rule; veils stack; veils with state | `playing`: `veils`, `alike`, `stacked_keeps`, programs `Behind` and `Stacked` |
| `conversation` is realized by one play that tells finished HTTP | `hosting`: `chatting`, `hosts` |
| That front joined with any back of `Always_backs_within` gives `Always_converses` | `hosting`: `halves_converse` |
| What a reply has said starts every way it can end | `hosting`: `every_end` in `Prefix` |
| A back can be moved to any hall with the same model | `hosting`: `back_moves` |
| Marks that no UTF-8 text contains | `channels`: `unmarked` |
| Pieces for the program: `pieces`, `fields`, the refusals; `prompted`, `Speaker::start` | `ordinary`, `talk`, on the branch `opened` |

No program reads a request for `conversing` yet.

## The design

The play for chat tells plain text, and HTTP is the outermost veil. Other veils stand between them. **To be proved:** the rule of the text play behind the HTTP veil is exactly the rule of `conversation`, so the approved `Side` stays.

What the text play tells, as bytes:

* With the first token, a header: whether the client wants a stream, the time (`created`) and the length of the prompt. The veil can't get these from the request without counting its tokens again. `Realized` wants nothing told before the first token.
* Then the text, as far as it is settled: `take (settled (shown ys) (length stop)) (shown ys)`, as in `said`. It tells the text without a stream too; the veil holds it back.
* At the end the rest of the text, 255, whether it stopped or ran out, and the number of tokens.
* As last words only 255 and a sign for "lost", with no text. So nobody mistakes them for text, and `stops` looks only before 255.
* An answer without a reply (400, 404, 429, `/health`) is finished HTTP behind a mark of its own, 254. The veil takes the mark off. `channels` doesn't name 254 yet.

The HTTP veil, in terms of `response/specs/Render`:

* `show`: nothing without a header or without a stream, otherwise `content` of the text.
* `hide`: `completion` at the end; if lost, `breakdown` of what was shown, or `failure 500` if nothing was.
* `stops`: always `none`.

## The difficulty: `Clear` holds for any bytes

`Clear` quantifies over all bytes, not only over good text. `frames` closes a chunk after each character, and a chunk begins at a byte below 128 or above 191. If a stray continuation byte follows, `content (a ++ b)` doesn't start with `content a`. So the veil has to tidy its text first: hold back a character until it is whole, and drop stray continuation bytes. Three facts are needed:

1. `tidy (a ++ b)` is `tidy a` followed by something that is empty or begins a character.
2. `tidy text` is `text` if `IsUtf8 text`. By induction over `encode_all`, as in `unmarked`.
3. `content` of the longer text starts with `content` of the shorter. The lemma is `join` in `response/specs/Growing.antt`. It is private and asks only that the next byte begins a character. `content_more` asks for UTF-8, which is too much. Making `join` public changes no statement, but nearly every package rests on `response`.

For the equality of the rules: induction on the tokens left, with `fun_ext` for the continuation. `Quiet` along the way comes from `goes_on` in `Prefix`, and the UTF-8 of each text from `settles`. A token outside the vocabulary leads to `failed`, also in the inner rule.

## Steps

1. The text play, its rule and the HTTP veil in specification; the equality above; `Realized` and `Firm` for the text play. `Firm` asks about every answer, also a lost one, where `every_end` uses that it can't happen: use `before_failing` there.
2. The programs. The reader belongs in `conversing`, beside `hear`:
   `pub fn heard<P: Prompting>(dialect, book, menu, how: &mut P, id, now, raw) -> Opening<...>`, with `holds` required for the old `how`, and `Opens` and `holds` ensured for the new. Then `next` and `lost`, a play over any `Prompting` whose `fits` is `holds` and `WellFormed`, and the HTTP veil as a `Cover`.
   * `http::body` gives a `need` of 0 while the headers are open, which is always allowed. For `GET`, and while fewer than 4 bytes have come, use one byte more than there is.
   * The seed is `(menu.seed + client) % 4294967296`, and the sum can overflow in 64 bits: reduce `client` first.
3. The second join: backs of `halves.Always_backs` under this front. With an empty menu, `written` is already the plain text. State the front once more for the letters of `packing` (`Post` with `bare` as its body). `welcome_old` shows how such a back gets to the ground's ports (`one_port`, `back_widens`), and `back_moves` takes it to the hall of `conversing`. `back_then` in `mixed` goes the other way, from the wider letters to today's.
4. One problem file for `Always_converses` in place of `problem`, `single`, `welcoming` and `several`. The old ones stay until it stands. The workflow asks `problem`, `single` and `welcoming` by name.

## Decided, to be written with it

* **Veils in the top statement.** `Always_converses` gets the veils between the text play and HTTP as an argument. A clear one gives today's statement. In the problem file they are a parameter like the engine, with `Clears` as a premise, so that a person picks hiding, stops and limits by selection, and the promise names what was picked. Contributors: `Keeps cover veil` is what a cover has to show.
* **The error names the field in its text.** `conversing` gets its own `refused`; the one in `ordinary` is part of what `welcome` promises.
* **`model` as a setting** for LoRA adapters. Today a declared `model` would drop out of the check in `ordinary.fields`, and any name would pass. So `Form` gets a fourth kind, `Named names`: only the names in the list pass, and for `model` another name gets the 404 that an unknown model gets now. The operator lists the names in the menu, with the base model's own among them, each as it stands in JSON, quotes included. The callable gets the name as the setting. `/v1/models` still shows only the book's model.
* **Several replies** come after this. They need a front with more than one letter for a line.
