# Which sequence a question stays in, and which one it's copied from

The last token of a question is always computed again. So two sequences are equally good for it if both hold everything before that token. When a prompt is asked a second time, the text of the first reply holds the newest token too, and looks better than the question's own sequence, but isn't. A back that compares without leaving out the last token copies from the old text at nearly every step.

* **`source_for`** takes the chosen sequence itself as the source if it already holds everything that is kept.
* **`home_seat`** finds a free sequence whose whole text the question shares, and that holds everything that is kept. The one that lacks only the newest token comes first.

`asked_again` computes what that means: the same prompt twice, and only the first step of the second reply copies.

## Who follows the rule

* **The source, with any adviser:** `guessing`, `advised`, `two_calls`, `portioned`.
* **The seat, as an adviser:** `ranking`. `ranked` and `ranked_pieces` are built from the same ranking.
* **Both, in one rule for the pair:** `batched`, and `batched_cap` with it.

## Who can still copy when a prompt is asked again

This list comes from reading their code. No example was computed for them. The backs among them are earlier forms, and [the table](../MECHANISMS.md#earlier-forms-of-a-back) says what to take instead.

* **They choose source and seat themselves:** `back`, `coalesced`, `coalesce_skip`, `decode_first`, `draw_scaled`, `phase_draw`, `piggyback_decode`, `prefill_iso`, `prefix_grouped`, `prefix_lru`, `prefix_resume`, `priority_skip`, `full_policy`, `mega_policy`, `skip_mega`, `slot_pinned`, `chunked_picker`, `dual_flight`.
* **They choose the seat, as advisers:** `apex_adviser`, `smart_apex_adviser`, `hrrn_adviser`, `preempt_adviser`, `wave_adviser`.
