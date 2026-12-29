# Cutting by what the callable reports

`hearing_cuts adviser first feed guesser count` is `cut_guessing` that asks for a report with every call and passes it to `first` and `feed`, which size the pieces of prompts: how long the call took, how much room is left. It helps only with rules that read reports, such as `timed_cuts` or `aimd_cuts`; with `fixed_chunk` it cuts like `cut_guessing`. It takes an adviser, two size rules, a guesser and a count.
