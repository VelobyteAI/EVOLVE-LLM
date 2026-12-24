# What the two floors promise together

`floors_case` is no part of an engine. It holds what follows if a row of [passes](../passes) stands over [`owners_stay`](../owners_stay) and [`oldest_goes`](../oldest_goes), whatever the passes are:

* **Both hold at once** (`owners_stay_here`, `oldest_goes_here`), in either order (`oldest_first_too`).
* **The oldest question always finds a place** (`house_always`). If one sequence is free at the start, this stays so through any run of plans, arrivals and departures. Without the floors it doesn't: [an example](specs/Examples.antt) loses the last free place in one step.
* **The message fits** (`message_fits`), if [`shared_out`](../shared_out) is the last pass and `Fits_message` holds for the sequences, the piece, `room` and `more`.

All of it is about the plan. An engine that does something else than its plan says isn't covered.
