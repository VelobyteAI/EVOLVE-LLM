# Used once out by age, the rest by value

`s3fifo_evict most div half want` gives up first texts used at most once, about the oldest first; the rest stay by uses, up to `most`, times length over `div`, over time unused plus `half`. Texts a question waits for stay longest, by `want` per shared token. Raising `most` makes frequent use count more, `div` length less, and `half` time less. With `want` 0 all wanted texts still stay before the others.
