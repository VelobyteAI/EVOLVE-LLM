# Two lengths of guess, the longer one only among few

`tier_count base high hi_pct lo_pct lo_batch probe` gives `high` guesses from `hi_pct`% right while at most `lo_batch` questions are in the list, otherwise `base`, also until 4 tokens were tried. Below `lo_pct`% a question gets `base` only at every `probe`th count; `lo_pct` 0 turns that off. A higher `probe` tries less often. There is no budget for all together, so the sum grows with the list.
