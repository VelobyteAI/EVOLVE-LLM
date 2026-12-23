# Scores for questions and for stored texts

A rule gives each question, or each stored text, a number. The engine part that asks for it, such as [`ranked`](../ranked) or [`ranking`](../ranking), goes by these numbers. A rule can't make a reply wrong, whatever it says, so it has nothing to prove. That also means that no proof notices a rule that says the opposite of what it was meant to.

**The lowest number always goes first.** What that means depends on what is scored:

| Score of | The lowest number |
| --- | --- |
| waiting questions, `Score Asked` | goes into the call first |
| stored texts, `Score Stored` | is given up first |

So a rule for questions gives **few points to whoever should go soon**, as [`shortest_prefill`](../shortest_prefill) does with the number of tokens still to compute. To let waiting count, divide by it or subtract it, as [`response_ratio`](../response_ratio) does. A rule for stored texts gives many points to what is worth keeping.

## What to look at in a rule for questions

* **A reply that is being written** has one token to compute. Let it score below every new question, or it stands still while others start. [`begun_first`](../begun_first) does that around any order.
* **`waited`** counts how often the rule was asked without the question getting a place. It starts again at 0 when the question gets one, even if the engine then has no room to send it.

A short computed example shows whether a rule is the right way round: one reply in the middle of writing beside one new long prompt.
