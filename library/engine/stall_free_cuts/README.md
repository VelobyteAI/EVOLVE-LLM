# A budget that counts replies more than once

`stall_free_cuts sb dm sc mn mx al` shares `sb` tokens, less `dm` for each token of a reply, among prompts in order. A higher `dm` leaves prompts less when many replies run. A piece has at most `mx` tokens, rounded down to a multiple of `al`; with less than `mn` left only prompts that fit whole go. Keep `mx` above `mn`. Up to `sc` unread tokens count as a reply. A long first request goes whole, not off `sb`.
