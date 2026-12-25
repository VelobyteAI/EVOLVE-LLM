# Guesses whose words come from the question's own text

**This package says where the words of a guess come from. It says nothing about how long a guess is or when it's made: both may depend on other questions.** Whoever watches lengths or times can still learn something about them, as [`apart`](../apart) explains.

`Own_words guesser` promises that there is one rule, which takes a text and a number and is fixed before the run. Every guess is either empty or what the rule says about that question's own text for some number. For a smaller number the rule gives the beginning of the same words. So a guess can be cut short because others are waiting, but no word in it is theirs.

## Which statement to take

| Statement | Words from the question's own text | Length free of the other questions |
| --- | --- | --- |
| [`Own_text`](../own_guesses) | yes | yes, once the most it may have is given; a guess may still be left out |
| `Own_words` | yes | no |

`Own_text` doesn't suit a guesser that shares a total between questions. [The examples](specs/Examples.antt) prove for a small one that it fails: the same question gets two words alone and one beside another.

## Who meets it

* `self_suffix`, `last_match` and `sure_match`, for all their numbers
* `evenly_cut`, `second_chance` and `worthwhile` around any guesser that meets it

Guessers that look through the texts of other questions, such as `corpus_lookup`, don't belong here.

**No back asks for this statement yet.** [`labelled`](../labelled) still asks for `Own_text`.

## Add a guesser

If it treats every question by itself, show that its rule gives the beginning for a smaller number (`Shorter` in [`evenly_cut`](../evenly_cut)) and use `each_words`. If it goes around another guesser and only cuts or drops guesses, take `evenly_cut_words` or `worthwhile_words` in [`Around`](specs/Around.antt) as a pattern. Put the line into a package of your own.
