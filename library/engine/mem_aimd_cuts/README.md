# Steps up, shares down, within free memory

`mem_aimd_first target step_up drop_pct min_budget reserve` is `aimd_first` that also keeps the piece within the free tokens last reported, less `reserve`. Raising `reserve` leaves replies more memory and cuts smaller when it is short. The piece never falls below `min_budget`, even with nothing free. It goes by the times and the memory that are reported; without any it stays at twice `min_budget`.

`mem_aimd_rest target step_up drop_pct min_budget reserve` is `aimd_rest` whose shared budget also stays within the free tokens last reported, less `reserve`. Unlike in `mem_aimd_first` this can fall to nothing: then only replies and the first request get tokens. Raising `reserve` makes that happen sooner. It goes by the times and the memory that are reported; without any it stays at four times `min_budget`.

## Its numbers

`mem_aimd_first.target` is the time in ms that a call may take. After a slower one the budget falls, after a quicker one that used at least half of it the budget rises. A higher value reads prompts in larger pieces, and replies pause longer.

`mem_aimd_first.step_up` is by how many tokens the budget grows after a call within `target` ms that used at least half of it. A higher value finds a large budget sooner and more often goes too far.

`mem_aimd_first.drop_pct` is what stays of the budget, in percent, after a call over `target` ms, though never more than that call carried, nor less than `min_budget`. A lower value shortens the next calls more.

`mem_aimd_rest.target` is the time in ms that a call may take. After a slower one the budget falls, after a quicker one that used at least half of it the budget rises. A higher value reads prompts in larger pieces, and replies pause longer.

`mem_aimd_rest.step_up` is by how many tokens the budget grows after a call within `target` ms that used at least half of it. A higher value finds a large budget sooner and more often goes too far.

`mem_aimd_rest.drop_pct` is what stays of the budget, in percent, after a call over `target` ms, though never more than that call carried, nor less than `min_budget`. A lower value shortens the next calls more.
