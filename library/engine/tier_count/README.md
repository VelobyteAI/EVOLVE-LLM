# Two lengths of guess, the longer one only among few

`tier_count base high hi_pct lo_pct lo_batch probe` gives `high` guesses from `hi_pct`% right while at most `lo_batch` questions run or wait (in `rests_in_order` without those that get no place), otherwise `base`. Below `lo_pct`% a question gets `base` only at every `probe`th count, a try that a reply going ahead loses unless `probe` is 1. There is no budget for the whole call, so many replies can make it long.
