# Scores for questions and for stored texts

A rule gives each question, or each stored text, a number. The engine part that asks for it, such as [`ranked`](../ranked) or [`ranking`](../ranking), goes by these numbers. A rule can't make a reply wrong, whatever it says, so it has nothing to prove. That also means that no proof notices a rule that says the opposite of what it was meant to.

**The lowest number always goes first.** What that means depends on what is scored:

| Score of | The lowest number |
| --- | --- |
| waiting questions, `Score Asked` | goes into the call first |
| stored texts, `Score Stored` | is given up first |

So a rule for questions gives **few points to whoever should go soon**, as [`shortest_prefill`](../shortest_prefill) does with the number of tokens still to compute. To let waiting count, divide by it or subtract it, as [`response_ratio`](../response_ratio) does. A rule for stored texts gives many points to what is worth keeping.

## What to look at in a rule for questions

* **A reply that is being written** has one token to compute. Let it score below every new question, or it stands still while others start. [`begun_first`](../begun_first) does that around any order. [`running_ahead`](../running_ahead#who-keeps-a-sequence) and rows of passes with [`owners_stay`](../owners_stay/specs) keep a sequence for its question whatever the order says. The other engines don't. In one of those, such as [`cut_guessing`](../cut_guessing), an order without `begun_first` can make a running reply stand still.
* **`waited`** counts how often the rule was asked without the question getting a place. It starts again at 0 when the question gets one, even if the engine then has no room to send it.

A short computed example shows whether a rule is the right way round. [`goes_first`](../goes_first) has some ready for questions, and a line in the package of the rule proves each.

## Orders that are no longer here

Seven orders gave the highest number to the question they meant to favour. Take a question A with a short prompt and a question Z with a long one: `srpt_cache_order` was to put A first and put Z first. For each there is one that points the right way:

| Taken out | Take | What is different |
| --- | --- | --- |
| `srpt_cache_order` | [`min_srpt_cache_order`](../min_srpt_cache_order/specs/Lib.antt) | Replies always go first, so there is no bonus to set. The share that is stored can count too, or not with 0. |
| `quad_age_order` | [`writers_cache_age_order`](../writers_cache_age_order/specs/Lib.antt) | Waiting still counts squared, but stops growing after 512 calls. Stored text counts by its share, not by its tokens. |
| `hit_ratio_order` | [`min_srpt_cache_order`](../min_srpt_cache_order/specs/Lib.antt) with 0 for `ow` | Stored text counts by its share alone, and not by its tokens as well. |
| `deadline_cache_order` | [`min_deadline_order`](../min_deadline_order/specs/Lib.antt) | How far a late question jumps forward is fixed. |
| `phase_rank_order` | [`min_phase_order`](../min_phase_order/specs/Lib.antt) | In the calls for replies, these go before everything else and not only by a bonus. |
| `cache_ratio_order` | [`min_srpt_cache_order`](../min_srpt_cache_order/specs/Lib.antt) with 0 for `ow` and a large `hw` | The tokens still to compute count as well, so of two prompts with the same share the shorter goes first. |
| `decode_priority` | [`writers_mlfq_order`](../writers_mlfq_order/specs/Lib.antt) | Replies go before all new questions. Short prompts come next, in steps, and waiting moves a question up a step. |

In the first six the weights reach less far in some places, so look at the bounds in the package.
