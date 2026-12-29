# Away from ports that hold many tokens

`kv_pressure_router sc kw qw fw` weighs unread prompt tokens against tokens per sequence: those of open questions (`kw`), and those waiting or still to be written (`qw`). `fw` counts per percent of failed replies. Below 4, `sc` favours ports that keep many tokens of any text. It doesn't know a port's memory; `roomiest` does.
