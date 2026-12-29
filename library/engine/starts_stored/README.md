# Stored texts cost no budget

`starts_stored` is `starts_within` with the same parts, but text it believes to be in a store costs nothing of `tokens`, up to `loads` tokens a call. It remembers `texts` texts that left a sequence, `kept` tokens in all; with either or `loads` at 0 it believes nothing, and more `behind` also trusts texts that go on differently. If the store has lost one, the call reads more than `tokens`.
