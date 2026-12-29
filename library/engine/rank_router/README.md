# Ranked questions to the emptier ports

`rank_router usual fast_lanes tier_penalty util_weight fail_weight` lets load and failures weigh more for a question ranked above `usual`, so it leaves its stored text sooner. Others pay `tier_penalty` on the first `fast_lanes` ports, which keeps those emptier but not closed. A question without a rank counts as `usual`; if none has one, those ports are only used less. `fast_lanes` 0 switches the penalty off.
