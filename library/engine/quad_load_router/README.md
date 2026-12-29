# Long queues cost more and more

`quad_load_router store_cost quad_weight token_weight fail_weight` weighs unread prompt tokens against the square of the waiting questions (`quad_weight`), tokens waiting or to be written per sequence (`token_weight`) and the share of failed replies. A high `quad_weight` leaves the stored text as soon as a few wait. Below 4, `store_cost` favours ports that keep much text of any kind.
