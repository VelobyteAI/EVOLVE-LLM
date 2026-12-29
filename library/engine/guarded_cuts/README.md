# Pieces by time and free memory

`guarded_first target start base_reserve pred_cap` is `timed_first` held within the free tokens last reported, less `base_reserve` and what this request may still write, up to `pred_cap`. Reported tokens of a held text cancel `base_reserve`. While the callable reports no free place it reads 16 tokens a call. Only `hearing_cuts` reports; in `running_ahead` and `rests_in_order` it stays at `start`.

`guarded_rest target start base_reserve pred_cap` is `timed_rest` held within the free tokens last reported, less `base_reserve` and up to `pred_cap` tokens for each open question. A higher reserve slows prompts; reported tokens of a held text cancel `base_reserve`. With no free place it shares at most 16 tokens, replies first, so later prompts may get nothing. Without reports of memory it is `timed_rest`.
