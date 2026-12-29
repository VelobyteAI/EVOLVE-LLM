# Steps up, shares down, within free memory

`mem_aimd_first target step_up drop_pct min_budget reserve` is `aimd_first` that also keeps the piece within the free tokens last reported, less `reserve`. Raising `reserve` leaves replies more memory and cuts smaller when it is short. The piece never falls below `min_budget`, even with nothing free. It goes by the times and the memory that are reported; without any it stays at twice `min_budget`.

`mem_aimd_rest target step_up drop_pct min_budget reserve` is `aimd_rest` whose shared budget also stays within the free tokens last reported, less `reserve`. Unlike in `mem_aimd_first` this can fall to nothing: then only replies and the first request get tokens. Raising `reserve` makes that happen sooner. It goes by the times and the memory that are reported; without any it stays at four times `min_budget`.
