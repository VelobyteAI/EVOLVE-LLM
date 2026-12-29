# Away from ports that hold many tokens

`kv_pressure_router store_cost kv_weight queue_weight fail_weight` weighs unread prompt tokens against tokens per sequence: those of open questions (`kv_weight`), and those waiting or still to be written (`queue_weight`). `fail_weight` counts per percent of failed replies. Below 4, `store_cost` favours ports that keep many tokens of any text. It doesn't know a port's memory; `roomiest` does.
