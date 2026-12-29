# Away from ports that fail

`circuit_router trip_rate fail_weight` takes the port with the fewest waiting tokens plus prompt tokens not stored there. Each failed reply adds `fail_weight` tokens, and a port where more than `trip_rate` percent of the replies failed comes last. A higher `trip_rate` tolerates more, and 100 never trips. It goes by the failures that are reported; without any both numbers do nothing. Open questions only break ties.
