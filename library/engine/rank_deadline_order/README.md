# Two steps up for waiting, then the shortest

`rank_deadline_order u sw ow rv` adds 500 to a question's rank once it has waited `sw` seconds and 2,000 instead from twice that, names the highest, and among equals the least work: length plus `ow` times the tokens it may write. No rank counts as `u`. A lower `sw` helps long questions sooner. The last `rv` places are only for ranks above `u`, so without ranks for those who have waited `sw` seconds.
