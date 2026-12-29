# Those turns, with a band for ranks

`priority_drr_wait_order u rw sl hq bc asc qd ow fw rv` is `hyst_drr_wait_order` with a band of its own for ranks above `u`: after who has waited `sl` seconds, before quick work. Within a band `rw` times what the rank has above `u` counts too, so a higher `rw` lets rank outweigh length and waiting. Without ranks it is `hyst_drr_wait_order`.
