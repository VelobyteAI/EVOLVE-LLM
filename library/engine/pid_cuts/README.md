# Pieces by the time of a token, wary of rising times

`pid_first t kd al mn mx rv` is `slope_first t al mn mx rv` that also looks at the call before: if a call took longer than the last, `kd`% of the difference is added to its time. Raising `kd` cuts smaller as soon as times rise, also after a harmless jump; 0 makes it `slope_first`. It doesn't add up past errors. Only `hearing_cuts` reports times; in `running_ahead` and `rests_in_order` it always gives twice `mn`.

`pid_rest t kd al mn mx rv` is `slope_rest t al mn mx rv` with the same look back as `pid_first`: `kd` percent of the rise since the last call is added to a call's time before the budget is learned. Raising `kd` shrinks the shared budget sooner when times rise. With `kd` 0 it is `slope_rest`, except that times count only up to 16.8 seconds.
