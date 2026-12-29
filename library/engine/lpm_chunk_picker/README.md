# The same, sparing prompts that are mostly stored

`lpm_chunk_picker bud chk blk res hit cut dup` is `adaptive_chunk_picker` that holds back less where most is computed already: a question with `hit`% of its text in a sequence gets the whole `bud` and full pieces of `chk`, however many replies run. A lower `hit` lets more of them through and makes calls longer. The order stays the one given; stored texts don't go first.
