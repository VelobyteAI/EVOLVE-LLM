# Used once out by age, the rest by value

`s3fifo_evict mf ld hl dw` gives up first texts used at most once, about the oldest first; the rest stay by uses, up to `mf`, times length over `ld`, over time unused plus `hl`. Texts a question waits for stay longest, by `dw` per shared token. Raising `mf` makes frequent use count more, `ld` length less, and `hl` time less. With `dw` 0 all wanted texts still stay before the others.
