# Ranked questions to the emptier ports

`rank_router usual lanes pen uw fw` lets load and failures weigh more for a question ranked above `usual`, so it leaves its stored text sooner. Others pay `pen` on the first `lanes` ports, which keeps those emptier but not closed. A question without a rank counts as `usual`; if none has one, those ports are only used less. `lanes` 0 switches the penalty off.

## Its numbers

`rank_router.uw` is how much each percent of a port's sequences asked for weighs, against 4 for each unread token of the prompt, and twice that for a rank above `usual`. A higher value leaves the stored text sooner for an emptier port.

`rank_router.fw` is how much each percent of failed replies at a port weighs, against 4 for each unread token of the prompt, and twice that for a rank above `usual`. A higher value leaves a port sooner after failures, and one failure among few replies is a high percentage. With 0 failures don't count.
