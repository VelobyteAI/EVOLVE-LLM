# Pieces by time and free memory

`guarded_first target start base_reserve pred_cap` is `timed_first` held within the free tokens last reported, less `base_reserve` and what this request may still write, up to `pred_cap`. Raising either cuts smaller when memory is short. Reported tokens of a held text cancel `base_reserve`. With no free place reported it gives 16 tokens, its least. It goes by what is reported; without that it stays at `start`.

`guarded_rest target start base_reserve pred_cap` is `timed_rest` held within the free tokens last reported, less `base_reserve` and up to `pred_cap` tokens for each request, by what it may still write. A higher reserve slows prompts; reported tokens of a held text cancel `base_reserve`. With no free place it shares at most 16 tokens, replies first, prompts last. Without reports it stays at twice `start`.

## Its numbers

`guarded_first.target` is the time in ms that a call may take. The budget is looked for between what was quick enough and what was too slow. A higher value reads prompts in larger pieces, and replies pause longer.

`guarded_rest.target` is the time in ms that a call may take. The budget is looked for between what was quick enough and what was too slow. A higher value reads prompts in larger pieces, and replies pause longer.
