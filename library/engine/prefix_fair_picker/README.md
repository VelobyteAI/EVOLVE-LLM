# One new prompt when many replies run

`prefix_fair_picker bud chk blk res hit pm mp dc qd cut dup wm` is `quad_hyst_picker` that lets in one prompt instead of `mp` once `dc` running replies are ahead in the call. It counts them only up to 8, so a `dc` above 8 changes nothing. A lower `dc` protects replies sooner and delays first words. Prompts that are largely computed are still excepted.
