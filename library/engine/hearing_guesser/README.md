# Guessers that can be told guesses

`behind learned text` asks two guessers for every request and takes the guess of `learned`; only where that is empty does it take the one of `text`. The two are never joined or compared, so a short guess of `learned` hides a longer one of `text`. What the callable tells reaches `learned` alone. It suits a `learned` that often has nothing to say, such as `learned_guesser`.

`deaf guesser` puts an ordinary guesser where one is expected that can be told guesses by the callable. It guesses exactly as `guesser` does and ignores all that it is told. Take it if the callable tells no guesses; otherwise `behind` can use both.

`as_guesser hearer` is the ordinary guesser inside one that can be told guesses: it guesses in the same way, but has no way to hear. So `learned_guesser` never guesses anything in it. It is a notion for statements and proofs and has no program of its own, so an engine can't be built with it.
