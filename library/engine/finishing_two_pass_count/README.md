# First those who are nearly done or guess well

`finishing_two_pass_count al gc pc mn mx nd hp mr pb` is `waterfill_two_pass_count` with a second way to the front: a reply that may write at most `nd` more tokens by its limit gets up to `mx` guesses with the good ones, however bad its guesses were. A reply that ends by itself before its limit gains nothing, and with small limits all are in front. Raising `nd` leaves less of `gc` for the rest.
