# Long queues cost more and more

`quad_load_router sc qw tw fw` weighs unread prompt tokens against the square of the waiting questions (`qw`), tokens waiting or to be written per sequence (`tw`) and the share of failed replies. A high `qw` leaves the stored text as soon as a few wait. Below 4, `sc` favours ports that keep much text of any kind.

## Its numbers

`quad_load_router.fw` is how much each percent of failed replies at a port weighs, against 4 for each unread token of the prompt. A higher value leaves a port sooner after failures, and one failure among few replies is a high percentage. With 0 failures don't count.
