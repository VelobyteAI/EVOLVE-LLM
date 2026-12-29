# Two lengths and two shares

`ratio_tiered_write min_through min_back min_gain through_denom back_denom` is `tiered_write` that also asks for a share: the store must lack one part in `through_denom` of a computed text, one in `back_denom` of a leaving one. A higher denominator saves smaller additions; with 1 only texts of which nothing is stored. The longer a text, the more tokens must be new, whatever `min_gain` says.

## Its numbers

`ratio_tiered_write.min_through` is how many tokens a text must have to be saved while it is still being computed. A higher value copies less, but a text that isn't saved by then is only saved when it leaves.

`ratio_tiered_write.min_back` is how many tokens a text must have to be saved when it leaves its sequence. A higher value copies less and loses more short texts.
