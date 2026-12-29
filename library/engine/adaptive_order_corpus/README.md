# Trust that follows a question's own record

`adaptive_order_corpus` guesses like `fallback_order_corpus`: short matches of `low_order` tokens do until `gate_tried` guessed tokens, then a question with under `gate_pct` percent right needs `high_order`. Here one that passes the gate also has `trust_order` lowered to `low_order`, so each of its matches may fill the whole allowance. That gives longer guesses, and more wrong ones if the record was luck.
