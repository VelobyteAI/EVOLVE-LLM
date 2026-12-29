# Longer matches for questions that guess badly

`fallback_order_corpus` is `cont_first_corpus` with a shortest match that depends on the question: `low_order` at first, but `high_order` once it has guessed `gate_tried` tokens and while under `gate_pct` percent were right. Raising `gate_pct` makes it stricter, `gate_tried` more patient. `trust_order` stays fixed, unlike in `adaptive_order_corpus`; above it `stretch` does nothing.
