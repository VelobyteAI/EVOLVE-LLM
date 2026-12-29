# A lower rank for whoever offers to wait

`steps_back ground low others asked reader` is `reader` that gives each question a rank: `low` if `asked` says that the client offers to wait, as `flex_asked` reads it from the service tier `flex`, and `others` for the rest. It changes nothing by itself. Only a rule that goes by the rank does anything with it.

## Its numbers

`steps_back.low` is the rank of a question whose client offers to wait. Higher ranks go first, so it belongs below `others`; if both are the same, nobody steps back. Only the parts that go by rank look at it, with the number `usual` as the rank of a question without one.

`steps_back.others` is the rank of a question whose client doesn't offer to wait. Higher ranks go first, so it belongs above `low`. Only the parts that go by rank look at it.
