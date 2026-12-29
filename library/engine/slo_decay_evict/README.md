# Rate of use times length, over time unused

`slo_decay_evict div floor half want` keeps texts by uses per age times length over `div`, over time unused plus `half`; those a question waits for stay longest, by `want` per shared token. Raising `floor` damps young texts, `half` makes time count less. Texts long unused are all 0. In a store a use is a text found again; elsewhere it is each call of a reply, and in `rests_in_order` the rate is mostly time.
