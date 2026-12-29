# Waiting, unread and unwritten tokens

`session_cache_router rem_pct owed_weight pressure_pct` adds waiting tokens, unread prompt tokens and `owed_weight` times the tokens left to write. It knows no sessions. `rem_pct` counts a share of all texts kept there as stored, whatever they say. `pressure_pct` compares tokens held with the number of sequences, so nearly every port with an open question counts as pressed; it does little but put idle ports first.
