# Long prompts go alone

`prefill_iso prefill_cut max_legs` sends a question with more than `prefill_cut` uncomputed tokens in a call of its own, and the others up to `max_legs` together. The order is strict, so a long prompt holds up few running replies, but waits until all before it have ended, and everybody behind it waits too, even with sequences free. With `prefill_cut` at 0 or `max_legs` at 1 every call has one question.
