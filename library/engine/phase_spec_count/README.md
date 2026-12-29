# Three grades of guesser, and none beside a long prompt

`phase_spec_count pc sb hd bd hp mp tr` gives `hd` guesses from `hp`% right and `bd` from `mp`% or until `tr` tokens were tried; below `mp`% a question gets none, and its rate can't recover. With more than `sb` replies running, only good and new ones guess, and only `bd`. Nobody guesses while a single question has more than `pc` tokens to compute, so a low `pc` keeps guesses away from prompts.
