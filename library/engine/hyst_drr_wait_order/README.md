# The same turns, faster when many wait

`hyst_drr_wait_order u sl hq bc asc qd ow fw rv` is `drr_wait_order` for long texts and long queues. Length counts as itself plus its square divided by `qd`, so a lower `qd` puts long texts further back. While `hq` or more wait, `sl` is halved and every quick question is followed by one of the others. It looks only at who waits now; nothing is remembered of a long queue.
